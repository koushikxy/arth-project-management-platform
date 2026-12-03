# Architecture notes

These notes go one level deeper than the README: how a request moves through the code, and why the pieces are split the way they are.

## Layers

```
routers/     HTTP in and out. Parse input with Pydantic, call one service function, wrap the result.
services/    The business steps. Load data, call authorize(), change rows, commit,
             then record activity, clear caches, queue jobs and publish live events.
authorization/  The PBAC engine. Knows nothing about HTTP or the database session.
models/      SQLAlchemy tables and relationships. No logic.
core/        Cross-cutting pieces: config, security, errors, logging, Redis, mail, storage.
```

A router never decides who may do something, and a service never builds an HTTP response. Errors are raised as small exception classes (`NotFound`, `PermissionDenied`, `BusinessRuleError`, `Conflict`, `Unauthorized`) and turned into JSON in one place, `core/exceptions.py`.

## A protected request: delete a task

```mermaid
sequenceDiagram
  participant B as Browser
  participant N as nginx
  participant R as routers/tasks.py
  participant D as deps.get_current_user
  participant S as services/task_service.py
  participant P as authorization/engine.py
  participant DB as PostgreSQL
  B->>N: DELETE /api/tasks/7 (Bearer token)
  N->>R: proxy
  R->>D: resolve dependencies
  D->>DB: load user from token sub
  R->>S: delete(db, user, 7)
  S->>DB: load task 7 with its project and members
  S->>P: authorize(user, "task:delete", task)
  P-->>S: allowed, or PermissionDenied(403)
  S->>DB: insert activity row, delete task, commit
  S->>S: remove files, clear dashboards, publish task.deleted
  R-->>B: 204
```

If the task does not exist the service raises `NotFound` before the policy runs, so the answer is 404. If the policy refuses, the handler returns 403 with the message from `policies.json`.

## Sign-in and session refresh

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as /api/auth
  participant DB as PostgreSQL
  B->>A: POST /login {email, password}
  A->>DB: find user, verify Argon2id hash
  A->>DB: store SHA-256 of a new refresh token (new family)
  A-->>B: access token (body) + refresh cookie (HttpOnly, /api/auth)
  Note over B: access token kept in memory only
  B->>A: POST /refresh (cookie, X-Requested-With)
  A->>DB: find token by hash, check not revoked or expired
  A->>DB: revoke it, store a new one in the same family
  A-->>B: new access token + new cookie
  Note over A,DB: an already revoked token coming back revokes the whole family
```

The axios client retries a request once after a 401 by calling `/refresh`. Only one refresh runs at a time; other requests wait for it. If the refresh itself gets a 401 the user is signed out; a network error or 429 shows a retry screen instead.

## Live updates

```mermaid
sequenceDiagram
  participant A as Browser A (editor)
  participant B as Browser B (viewer)
  participant W1 as uvicorn worker 1
  participant W2 as uvicorn worker 2
  participant R as Redis
  B->>W2: WebSocket /api/ws, first message {token, project_id}
  W2->>W2: decode token, authorize project:view
  W2->>R: SUBSCRIBE project:1
  W2-->>B: ready
  A->>W1: PATCH /api/tasks/7 {status}
  W1->>R: PUBLISH project:1 {type: task.updated, task_id: 7}
  R-->>W2: message
  W2-->>B: {type: task.updated, task_id: 7}
  B->>W2: GET /api/projects/1/tasks (normal checked request)
```

Events carry ids only. The browser refetches through the normal API, so a socket can never hand out data that the permission checks would refuse. When a member is removed, their open sockets for that project are closed with code 4403.

## Background jobs

```mermaid
flowchart LR
  S["Service commits a change"] --> Q["enqueue(job, ids)"]
  Q -->|REDIS_URL set| R[("Redis queue")]
  Q -->|no Redis| I["run inline, log failures"]
  R --> W["worker container (RQ)"]
  W --> M["send email via SMTP"]
  W --> T["run_reminders re-schedules itself every hour"]
```

Jobs receive ids, not objects, and open their own database session, so they always read committed data. Each job is retried up to three times with growing delays.

## Why some things are where they are

- Permissions in a JSON file: the rules are data, so they can be reviewed in one place and changed without touching services. The conditions they refer to are small Python functions, so nothing in the file can run arbitrary code.
- Owner kept as a member row: every "can this user see this project" question becomes one membership check.
- Counts in SQL, not Python: project cards and the dashboard use grouped queries, so the cost does not grow with the number of tasks loaded.
- Activity rows written in the same transaction as the change: the timeline can never show something that was rolled back.
- Dashboard cache cleared on write, with a 60 second limit: the numbers are correct right after a change and the cache can never hold stale data for long.
