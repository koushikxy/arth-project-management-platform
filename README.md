# Taskboard

Taskboard is a small project management app in the spirit of Jira and Trello. People sign up, create projects, add teammates by email, and move tasks from Todo to In Progress to Completed on a board. Who can see, change or delete what is decided by a central policy-based access control (PBAC) layer, not by roles.

I built it for the ARTH full stack assignment. The backend is FastAPI with PostgreSQL, the client is React, and the whole stack starts with one Docker Compose command.

![Project board](docs/screenshots/board.png)

Live demo: https://taskboard-pm.up.railway.app (log in with the demo accounts below).

## Contents

- [Run it](#run-it)
- [Live deployment](#live-deployment)
- [Screenshots](#screenshots)
- [Features](#features)
- [Assignment checklist](#assignment-checklist)
- [Architecture](#architecture)
- [Technology choices](#technology-choices)
- [Database schema](#database-schema)
- [Authorization (PBAC)](#authorization-pbac)
- [Authentication](#authentication)
- [Background jobs, email, cache and live updates](#background-jobs-email-cache-and-live-updates)
- [API](#api)
- [Environment variables](#environment-variables)
- [Local setup without Docker](#local-setup-without-docker)
- [Tests and checks](#tests-and-checks)
- [Security](#security)
- [Assumptions](#assumptions)
- [Trade-offs](#trade-offs)
- [What I would add next](#what-i-would-add-next)

## Run it

You need Docker with Docker Compose v2.

```bash
git clone https://github.com/koushikxy/arth-project-management-platform.git
cd arth-project-management-platform
docker compose up --build
```

No `.env` file is needed for a local run; every setting has a safe local default. Copy `.env.example` to `.env` if you want to change something.

| What | URL |
|---|---|
| App | http://localhost:3000 |
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| Email inbox (Mailpit) | http://localhost:8025 |
| Health check | http://localhost:8000/api/health |

Ports 8000 and 8025 are bound to `127.0.0.1`, so only your own machine can reach them.

On first start the backend runs the migrations and, because `SEED_DEMO=true` by default, creates two demo accounts with one shared project:

| Name | Email | Password | Role in the demo project |
|---|---|---|---|
| Asha Rao | asha@example.com | demo-password-123 | owner |
| Ravi Kumar | ravi@example.com | demo-password-123 | member |

Logging in as each of them in two browsers is the quickest way to see the access rules and the live board updates. Set `SEED_DEMO=false` to start empty.

The stack has six containers: `frontend` (nginx serving React), `backend` (FastAPI), `worker` (background jobs), `db` (PostgreSQL), `redis` and `mailpit` (catches outgoing email for local testing).

Data lives in the `pgdata` and `uploads` volumes, so `docker compose down` and `up` keep it. `docker compose down -v` wipes it.

Backup and restore of the database:

```bash
docker compose exec db pg_dump -U taskboard taskboard > backup.sql
docker compose exec -T db psql -U taskboard taskboard < backup.sql
```

## Live deployment

The app is deployed on Railway as five services in one project: `frontend` (nginx), `backend`, `worker`, PostgreSQL and Redis. The services talk over Railway's private network, and only the frontend has a public address. The same Dockerfiles are used as in Docker Compose.

What differs from the local setup:

- The frontend image is configured with environment variables: `API_UPSTREAM` (where `/api` is proxied), `TRUSTED_PROXY` and `CLIENT_IP_HEADER` (which proxy is trusted to report the visitor's real IP, used by rate limiting and the audit log).
- The backend runs with `ENVIRONMENT=production`, so it refuses to start with a weak `SECRET_KEY` or without `COOKIE_SECURE=true`.
- There is no Mailpit there, so notification emails are written to the log instead of being sent. Set the `SMTP_*` variables to a real provider to send them.
- The demo accounts are seeded so reviewers can sign in. Set `SEED_DEMO=false` to start empty.
- Uploaded files are stored on the service's own disk and are lost when the service is rebuilt. Use object storage for a real deployment.

## Screenshots

| Dashboard | Task with attachments |
|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Task detail](docs/screenshots/task.png) |

| List with filters | Phone |
|---|---|
| ![Task list](docs/screenshots/list.png) | ![Board on a phone](docs/screenshots/mobile-board.png) |

## Features

Required by the assignment:

- Register, log in, log out. Passwords hashed with Argon2id. Short-lived JWT access tokens.
- Projects: create, list, view, edit, delete. The creator is the owner and the first member.
- Members: the owner adds registered users by email and can remove them.
- Tasks: create, view, edit (PUT or PATCH), delete. Each task has a title, description, status, priority, due date, creator, assignee and timestamps.
- Search, filter by status and priority, sort and paginate tasks, all combinable and kept in the URL.
- All seven access policies through one `authorize(user, action, resource)`, no roles.
- Dashboard with total projects, active projects, total tasks, completed tasks and pending tasks.
- Login, Register, Dashboard, Project list, Project details and Task details screens, with form validation, loading skeletons, empty states, error states with retry and toasts.

Bonus features from the assignment list, all built:

| Bonus | Where |
|---|---|
| Refresh tokens | Rotating refresh tokens in an HttpOnly cookie, with reuse detection |
| Email notifications | Added to a project, assigned a task, task due within a day |
| Activity timeline | Activity tab on every project |
| File attachments | Upload, download and delete files on a task |
| Redis caching | Dashboard numbers per user, rate limit counters |
| Background jobs | RQ worker sends email and runs the hourly due-date reminder |
| WebSockets for live task updates | Boards and task pages refresh by themselves when a teammate changes something |
| Configurable PBAC engine | Rules live in `policies.json`, not in code |
| Audit logging | Sign-ins, failed sign-ins, sign-outs and token reuse, shown on the Account page |
| Drag and drop | Board columns, with keyboard support and a status menu on every card |
| CI/CD | GitHub Actions: lint, tests on PostgreSQL, migration check, audits, Docker smoke test, secret scan |

## Assignment checklist

Every line of the assignment and where to find it.

| Requirement | Where it is |
|---|---|
| FastAPI backend | `backend/app` |
| React client | `frontend/src` |
| PostgreSQL | `docker-compose.yml` (`db`), SQLAlchemy models in `backend/app/models` |
| Docker and Docker Compose | `backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml` |
| JWT registration, login, logout, protected APIs, password hashing, token validation | `backend/app/routers/auth.py`, `core/security.py`, `deps.py`; tests in `tests/api/test_auth.py`, `test_sessions.py`, `test_security_rules.py` |
| Project create, view, update, delete, add and remove members | `routers/projects.py`, `services/project_service.py`, `member_service.py`; `tests/api/test_projects.py` |
| Task create, view, update, delete, search, status and priority filters, pagination | `routers/tasks.py`, `services/task_service.py`; `tests/api/test_tasks.py` |
| Task attributes and statuses | `models/task.py` |
| PBAC, no RBAC, central `authorize()` | `backend/app/authorization`; `tests/unit/test_policies.py` |
| The seven policies | `authorization/policies.json`, see [the table below](#the-seven-required-policies) |
| Configurable policies (bonus) | `authorization/policies.json` |
| Normalised schema with relationships, constraints, indexes | `models/`, `alembic/versions/` |
| Login, Registration, Dashboard, Project listing, Project details, Task details | `frontend/src/pages` |
| Dashboard statistics | `services/dashboard_service.py`, `pages/Dashboard.jsx` |
| Responsive UI, validation, loading, empty and error states, feedback | Every page; checked on 10 browser and device setups |
| Drag and drop or dropdown status changes | `components/Board.jsx`, `components/StatusSelect.jsx` |
| RESTful API, status codes, validation, consistent responses, error handling, pagination, filtering, searching | `routers/`, `core/exceptions.py`, `schemas/common.py`; `tests/api/test_errors.py` |
| Swagger / OpenAPI | `/docs`, `docs/openapi.json` |
| Clean architecture, modular structure, separation of concerns, reusable services | See [Architecture](#architecture) |
| Centralized exception handling | `core/exceptions.py` |
| Logging | `core/logging.py`, request ids on every line |
| Environment-based configuration | `core/config.py`, `.env.example` |
| Unit tests, API tests, integration tests (bonus) | `backend/tests/unit`, `tests/api`, `tests/integration` |
| CI/CD (bonus) | `.github/workflows/ci.yml` |
| README sections: overview, architecture, technology choices, setup, Docker, environment variables, API docs, assumptions, trade-offs | This file |
| Meaningful git history | One commit per feature, in build order |
| Postman collection or OpenAPI | `docs/postman_collection.json`, `docs/openapi.json` |
| `.env.example` | Repository root |
| Database migration files | `backend/alembic/versions` |

I also went through the most starred public pre-deploy checklists (front end, API security and production readiness) and recorded each item and its status in [docs/pre-deploy-checklist.md](docs/pre-deploy-checklist.md).

## Architecture

```mermaid
flowchart LR
  Browser["React app"] -- "HTTP /api/*" --> Nginx["nginx :3000"]
  Browser -- "WebSocket /api/ws" --> Nginx
  Nginx --> API["FastAPI :8000"]
  API --> Services["Services"]
  Services -- "authorize(user, action, resource)" --> PBAC["PBAC engine<br/>policies.json"]
  Services --> DB[("PostgreSQL")]
  Services -- "cache, queue, publish" --> Redis[("Redis")]
  Redis -- "jobs" --> Worker["RQ worker"]
  Worker --> DB
  Worker -- "SMTP" --> Mail["Mailpit / SMTP"]
  Redis -- "project events" --> API
```

The browser only talks to nginx, which serves the built React app and forwards `/api` (including the WebSocket) to the backend. Because the app and the API share one origin, the refresh cookie works without cross-site settings.

Backend layout (`backend/app`):

| Folder | Job |
|---|---|
| `routers/` | HTTP only: read the request, call a service, shape the response |
| `services/` | Business steps: load data, call `authorize()`, change things, record activity, clear caches, queue jobs, publish events |
| `authorization/` | The PBAC engine, its conditions and the JSON policy file |
| `models/` | SQLAlchemy tables |
| `schemas/` | Pydantic request and response models |
| `core/` | Config, security helpers, errors, logging, rate limits, Redis, mail, file storage, live events |
| `jobs.py`, `worker.py` | Background jobs and the worker process |
| `db/` | Engine, session and the declarative base |

Routers never check permissions and services never build HTTP responses. Every error goes through one set of exception handlers, so every failure has the same JSON shape. More detail, including request flows, is in [docs/architecture.md](docs/architecture.md).

Frontend layout (`frontend/src`):

| Folder | Job |
|---|---|
| `api/` | Axios client with the token refresh logic, and one function per endpoint |
| `context/` | Auth state (current user, login, logout, session restore) |
| `pages/` | One file per screen |
| `components/` | Board, task list, forms, dialogs, attachments and small UI pieces |
| `hooks/` | URL-synced filters, task mutations and the live events connection |
| `layouts/` | App shell with sidebar, and the login/register layout |

Server data is handled by TanStack Query, so loading and error states, caching and refetching after a change all come from one place.

## Technology choices

| Area | Choice | Why |
|---|---|---|
| Backend | FastAPI | Typed request validation, dependency injection for auth and DB sessions, Swagger out of the box, native WebSockets |
| ORM and migrations | SQLAlchemy 2.1, Alembic | Explicit queries I can read and tune, and versioned schema changes |
| Database | PostgreSQL 17 | Real foreign keys, CHECK constraints, cascades and JSONB |
| Passwords | pwdlib with Argon2id | What the FastAPI docs recommend now; passlib is no longer maintained |
| Tokens | PyJWT | Small and well maintained; the algorithm is pinned on decode |
| Cache, queue, pub/sub | Redis 7 | One service covers the dashboard cache, rate limit counters, the job queue and live events across backend workers |
| Background jobs | RQ | Plain Python functions as jobs, retries and a built-in scheduler, no extra broker |
| Email in development | Mailpit | Catches every email so it can be read at :8025; any SMTP server works in production |
| Rate limiting | slowapi | Per-IP limits on login, register and refresh, stored in Redis |
| Frontend | React 19, Vite, React Router 7 | The assignment allowed React; Vite builds fast |
| Data fetching | TanStack Query, axios | Caching, retries and one place for loading and error states |
| Forms | react-hook-form, zod | Field-level validation with little code |
| Drag and drop | dnd-kit | Supports keyboard dragging, not only the mouse |
| Styling | Tailwind CSS 4 | Consistent spacing and colour tokens without a component library |
| Serving | nginx (unprivileged image) | Serves the build, proxies `/api` and the WebSocket, adds security headers |
| Tests | pytest, fakeredis, Vitest, Testing Library | Unit, API and integration tests on the backend, component tests on the frontend |
| CI | GitHub Actions | Lint, tests, migration check, dependency audit, Docker smoke test, secret scan |

I used plain JavaScript on the frontend rather than TypeScript to keep it quick to read. Pydantic schemas on the backend are the contract.

## Database schema

```mermaid
erDiagram
  users ||--o{ projects : owns
  users ||--o{ project_members : "is member"
  projects ||--o{ project_members : has
  projects ||--o{ tasks : contains
  users ||--o{ tasks : creates
  users |o--o{ tasks : "is assigned"
  tasks ||--o{ attachments : has
  users ||--o{ refresh_tokens : has
  projects ||--o{ activities : logs
  users ||--o{ audit_events : "security log"
```

| Table | Main columns | Constraints and indexes |
|---|---|---|
| `users` | id, name, email, password_hash, created_at, updated_at | unique email (stored lower-case) |
| `projects` | id, name, description, owner_id, timestamps | FK owner_id → users (RESTRICT), index on owner_id |
| `project_members` | id, project_id, user_id, joined_at | unique (project_id, user_id), FKs CASCADE, index on user_id |
| `tasks` | id, project_id, title, description, status, priority, due_date, created_by, assignee_id, completed_at, reminder_sent_at, timestamps | CHECK on status and priority values, CHECK that a completed task has an assignee, FK project CASCADE, FK assignee SET NULL, indexes on (project_id, status), (project_id, priority), assignee_id, created_by |
| `attachments` | id, task_id, uploaded_by, filename, content_type, size, storage_key, created_at | FK task CASCADE, unique storage_key, index on task_id |
| `refresh_tokens` | id, user_id, family_id, token_hash, expires_at, revoked_at | unique token_hash, indexes on user_id and family_id |
| `activities` | id, project_id, task_id, actor_id, action, details (JSONB), created_at | index on (project_id, created_at) |
| `audit_events` | id, user_id, event, ip, user_agent, details (JSONB), created_at | index on (user_id, created_at) |

`project_members` is the join table for the many-to-many link between users and projects. The owner always has a row in it, created in the same transaction as the project, so "is a member" is one check for everybody.

Status and priority are short strings with CHECK constraints rather than Postgres enum types, because changing a CHECK in a migration is simpler than altering an enum.

The indexes match the queries the app actually runs: login by email, "my projects" through membership, board and filters by project and status or priority, "my tasks" by assignee, and timelines by project or user and time.

Migrations live in `backend/alembic/versions` (six, one per schema change). CI applies them to an empty Postgres, runs `alembic check` to prove they match the models, and downgrades back to empty.

## Authorization (PBAC)

The assignment asks for policy-based access control with one central `authorize(user, action, resource)` and no role-based checks. That is what `backend/app/authorization` does.

### How it works

1. `policies.json` lists every action and the rule it needs:

   ```json
   "task:delete": {
     "rule": { "all": ["is_owner", "status_is_todo"] },
     "message": "Only the project owner can delete a task, and only while it is in Todo"
   }
   ```

2. `conditions.py` holds small named checks, each a plain function of the user and the resource: `is_owner`, `is_member`, `is_creator`, `is_assignee`, `is_uploader`, `status_is_todo`, `has_assignee`, `has_required_fields`.
3. `engine.py` loads the JSON file once at startup, checks that every condition it names exists, and evaluates a rule tree made of conditions, `all` and `any`. It returns allow or deny plus the names of the conditions that failed.
4. Services call `authorize(user, "task:delete", task)`. If the rule fails it raises `PermissionDenied`, which becomes a 403 with the policy's message. An action that is not in the file is always denied.

Changing who can do what means editing `policies.json`, not the services. There is no role column and no admin flag anywhere. "Owner" is not a role; it is the fact `project.owner_id == user.id` for one project.

### The seven required policies

| Policy | Action | Rule | When refused |
|---|---|---|---|
| Project visibility | `project:view` | user has a membership row | 403, and the project never appears in lists |
| Project update | `project:update` | user is the owner | 403 |
| Project delete | `project:delete` | user is the owner | 403 |
| Task creation | `task:create` | user is a member of the project | 403 |
| Task update | `task:update` | user is still a project member and created the task or is its assignee | 403 |
| Task delete | `task:delete` | user is the project owner and the task is in Todo | 403 |
| Task completion | `task:complete` | task has an assignee and all required fields are filled | 422 listing what is missing |

The same engine also covers `project:manage_members` (owner only), `task:view` (members), and the attachment rules: members can upload and download, and only the uploader or the project owner can delete a file.

### Lists, search and live events

Single resources go through `authorize()`. Lists, search and dashboard numbers use a SQL scope built from the same idea (`project_id IN my memberships`), so pagination counts stay correct and nobody can find another project's tasks by searching. A WebSocket connection is checked with `project:view` before it receives anything, and it is closed when its user is removed from the project.

### Completing a task

When an update would leave a task as Completed, the service applies the changes first and then checks `task:complete` on the result. That way "assign to Ravi and mark completed" works in one request, and clearing the description of a completed task is refused. The database CHECK on completed tasks is a second line of defence.

### What the UI does with it

Project, task and attachment responses include permission flags (for example `{"update": true, "delete": false}`) computed by the same engine. The frontend uses them to hide buttons a user can't use, but the backend still checks every request.

## Authentication

- Register with name, email and password. The password needs 12 to 128 characters, must not be a common password, and must not be the email. I chose length over symbol rules, following NIST SP 800-63B.
- Login returns a 15-minute JWT access token in the response body and sets a 7-day refresh token in an HttpOnly, SameSite=Strict cookie limited to `/api/auth`.
- The access token holds `sub`, `iat`, `exp`, `type` and `jti`, never personal data. Decoding pins the algorithm and requires every claim.
- The frontend keeps the access token in memory only, never in localStorage. On reload it asks `/api/auth/refresh` for a new one using the cookie.
- Refresh tokens are stored as SHA-256 hashes and rotated on every use. If an old one is used again, the whole token family is revoked and the event is written to the audit log.
- Logout revokes the refresh token family and clears the cookie. An access token already issued stays valid until it expires, at most 15 minutes.
- `/refresh` and `/logout` also require an `X-Requested-With` header, which a cross-site form can't send.
- Unknown email and wrong password return the same message, and a dummy hash check runs for unknown emails so response time doesn't reveal which accounts exist.
- Rate limits per IP: login 20 a minute, register 10, refresh 120. Going over returns 429. A rate limit or a network error never logs anyone out; only a 401 from the server does.
- Every account event (created, signed in, failed sign-in, signed out, token reuse) goes to the `audit_events` table and to the log. Users see their own events on the Account page.

## Background jobs, email, cache and live updates

- Jobs: services put jobs on a Redis queue after the database commit. The `worker` container runs them with three retries. Without `REDIS_URL` (tests, quick local runs) jobs run inline, and a failing job never breaks the request that queued it.
- Email: "you were added to a project", "you were assigned a task" (not when you assign yourself), and "due soon" for open assigned tasks due within a day. The reminder job runs every hour and marks each task so it is sent once; changing the due date re-arms it. In Docker the mail goes to Mailpit; set the `SMTP_*` variables to use a real server.
- Cache: each user's dashboard is cached in Redis for 60 seconds and cleared for every member of a project whenever that project, its members or its tasks change. If Redis is down the app keeps working without the cache.
- Live updates: after a change, the backend publishes a small event (`task.updated`, `member.added` and so on, with ids only, never titles or descriptions) to a Redis channel for that project. Each WebSocket connection is subscribed to its project's channel, which works across both uvicorn workers. The browser then refetches what it shows. The token is sent in the first message, not the URL, so it never ends up in access logs.
- Attachments: files go to the `uploads` volume under random names. Allowed types are images (PNG, JPEG, GIF, WebP), PDF, text, CSV, Markdown, Word, Excel, PowerPoint and zip, up to 5 MB. The type is decided from the extension, never from what the browser claims, and downloads are always sent as attachments with `nosniff`, so an uploaded file can't run in the app's origin. Deleting a task or project deletes its files.

## API

Full interactive docs are at http://localhost:8000/docs once the stack is up. `docs/openapi.json` is a copy of the schema and `docs/postman_collection.json` can be imported into Postman (run Auth > Login first; it stores the token).

Every successful response looks like:

```json
{ "success": true, "message": "Task created", "data": { } }
```

Lists add paging details:

```json
{ "success": true, "message": "OK", "data": [ ], "meta": { "page": 1, "limit": 10, "total": 42, "total_pages": 5 } }
```

Every error looks like:

```json
{ "success": false, "error": { "code": "PERMISSION_DENIED", "message": "Only the project owner can delete a task, and only while it is in Todo", "details": [] } }
```

| Method | Path | What it does |
|---|---|---|
| POST | /api/auth/register | Create an account (201) |
| POST | /api/auth/login | Log in, get an access token, set the refresh cookie |
| POST | /api/auth/refresh | New access token from the refresh cookie |
| POST | /api/auth/logout | Revoke the session (204) |
| GET | /api/auth/me | Current user |
| GET | /api/auth/activity | My security events, paginated |
| GET | /api/projects | My projects, with `search`, `page`, `limit` |
| POST | /api/projects | Create a project (201) |
| GET | /api/projects/{id} | Project with members, task counts and permissions |
| PUT | /api/projects/{id} | Update name and description (owner) |
| DELETE | /api/projects/{id} | Delete the project, its tasks and files (owner, 204) |
| GET | /api/projects/{id}/members | List members |
| POST | /api/projects/{id}/members | Add a member by email (owner, 201) |
| DELETE | /api/projects/{id}/members/{user_id} | Remove a member (owner, 204) |
| GET | /api/projects/{id}/tasks | Tasks in one project, same filters as below |
| POST | /api/projects/{id}/tasks | Create a task (members, 201) |
| GET | /api/projects/{id}/activity | Activity timeline, paginated |
| GET | /api/tasks | Tasks in all my projects: `search`, `status`, `priority`, `project_id`, `assignee` (`me` or an id), `sort`, `page`, `limit` |
| GET | /api/tasks/{id} | One task |
| PUT | /api/tasks/{id} | Replace a task's editable fields |
| PATCH | /api/tasks/{id} | Change only the fields sent |
| DELETE | /api/tasks/{id} | Delete a Todo task (project owner, 204) |
| GET | /api/tasks/{id}/attachments | Files on a task |
| POST | /api/tasks/{id}/attachments | Upload a file (multipart field `file`, 201) |
| GET | /api/attachments/{id}/download | Download a file |
| DELETE | /api/attachments/{id} | Delete a file (uploader or project owner, 204) |
| GET | /api/dashboard/stats | Dashboard numbers and recent items |
| WS | /api/ws | Live project events; first message `{"token": "...", "project_id": 1}` |
| GET | /api/health | Database check for health probes |

Status codes used: 200, 201, 204, 401 (not logged in or bad token), 403 (policy refused), 404, 405, 409 (duplicate email, already a member, owner removal), 422 (validation or business rule), 429 (rate limit), 500 (logged, details hidden). WebSocket refusals close with 4401 (bad token) or 4403 (not a member).

Allowed values: `status` is `todo`, `in_progress` or `completed`. `priority` is `low`, `medium` or `high`. `sort` is one of `created_at`, `updated_at`, `due_date`, `priority`, `title`, with a leading `-` for descending. `limit` is 1 to 100.

## Environment variables

All of them have defaults in `docker-compose.yml`. `.env.example` lists them.

| Variable | Default | Meaning |
|---|---|---|
| `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` | taskboard / taskboard / taskboard-local-only | Database created by the `db` container |
| `DATABASE_URL` | built from the three above | SQLAlchemy URL the backend and worker use |
| `ENVIRONMENT` | development | `production` makes the app refuse to start with a weak `SECRET_KEY` or without secure cookies |
| `SECRET_KEY` | a local-only value | Signs JWTs. Use 32+ random characters anywhere real |
| `JWT_ALGORITHM` | HS256 | HS256, HS384 or HS512 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 15 | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | 7 | Refresh cookie lifetime |
| `CORS_ALLOWED_ORIGINS` | http://localhost:3000 | Comma-separated origins allowed to call the API directly |
| `COOKIE_SECURE` | false | Must be true behind HTTPS (and in production) |
| `LOG_LEVEL` | INFO | Python log level |
| `DOCS_ENABLED` | true | Turns /docs, /redoc and /openapi.json on or off |
| `RATE_LIMIT_ENABLED` | true | Turns the auth rate limits on or off |
| `SEED_DEMO` | true | Creates the two demo accounts on first start |
| `REDIS_URL` | redis://redis:6379/0 in Docker | Cache, rate limits, job queue and live events. Empty means in-process fallbacks |
| `APP_URL` | http://localhost:3000 | Used for links in emails |
| `SMTP_HOST` / `SMTP_PORT` | mailpit / 1025 | Mail server. Empty host means emails are only logged |
| `SMTP_USER` / `SMTP_PASSWORD` / `SMTP_TLS` | empty / empty / false | Mail server login and STARTTLS |
| `MAIL_FROM` | Taskboard &lt;noreply@taskboard.local&gt; | Sender address |
| `MAX_UPLOAD_MB` | 5 | Largest attachment |
| `VITE_API_BASE_URL` | /api | Frontend build setting, only needed if the API lives elsewhere |

## Local setup without Docker

Backend (Python 3.13, a running PostgreSQL, Redis optional):

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
export DATABASE_URL=postgresql+psycopg://taskboard:taskboard@localhost:5432/taskboard
alembic upgrade head
python -m scripts.seed           # optional demo data
uvicorn app.main:app --reload
python -m app.worker             # only if REDIS_URL is set
```

Frontend (Node 24):

```bash
cd frontend
npm install
npm run dev                      # http://localhost:5173, proxies /api to :8000
```

## Tests and checks

```bash
cd backend && pytest --cov=app          # 217 tests
cd frontend && npm test                 # 11 tests
```

Backend tests run against SQLite by default so they need nothing installed, and against PostgreSQL when `TEST_DATABASE_URL` is set, which is what CI does. Redis is replaced by fakeredis where a test needs it.

What is covered:

- Unit (44): every PBAC scenario from the assignment guide plus extra ones, unknown actions denied, invalid policy files rejected at load, password and token helpers, and production config checks.
- API (164): registration and login edge cases; expired, tampered, wrong-type and unsigned tokens; refresh rotation and reuse detection; logout; project, member and task rules; completion rules; search, each filter, combined filters, sorting and pagination edges; dashboard numbers per user and their cache; the activity timeline; emails and reminders; WebSocket access and events; attachment types, sizes, permissions and cleanup; the audit log; the error format; and a check that every non-public route returns 401 without a token.
- Integration (1): two users going through the whole flow from the guide, including every forbidden action.
- Frontend (10): login form validation and server errors, route protection, the offline retry screen, and date and name helpers.

Backend line coverage is 94%.

Checks I ran by hand on the Docker build before submitting, with the scripts kept out of the repo because they need browsers installed:

- Playwright over all 12 screens in Chromium, Firefox and WebKit at 10 sizes and devices (320px, Pixel 7, iPhone 14, iPad, 768, 1024, 1366, 1440): no horizontal scrolling, no console errors, no tap targets under 24px. 120 of 120 passed.
- The two-user flow from the guide in real browsers, live board updates between two browsers, and attachment upload, download and delete between two users.
- Keyboard only: log in, open a project, create a task, and move it across the board with Space and the arrow keys.
- axe-core (WCAG 2.2 A/AA) on all nine signed-in pages: no violations. Lighthouse on login and register: accessibility 100, best practices 100.
- OWASP ZAP baseline scan: no failures. The remaining notices are informational, explained under [Security](#security).

## Security

Mapped to the OWASP API Security Top 10 (2023):

| Risk | What the app does |
|---|---|
| Broken object level authorization | Every id route loads the object and calls `authorize()`; lists use SQL scopes; a test calls every route without a token |
| Broken authentication | Argon2id, short access tokens, rotating refresh tokens with reuse detection, pinned JWT algorithm, rate limits, same error for unknown email and wrong password |
| Broken object property level authorization | Separate create, update and read schemas with unknown fields rejected; clients can't set owners, creators, ids or timestamps; responses never include password hashes |
| Unrestricted resource consumption | Page size capped at 100, length limits on every field, 6 MB request limit in nginx, 5 MB upload limit, rate limits, 5 second database statement timeout |
| Broken function level authorization | Member management and project edit and delete are policies, not UI checks |
| Security misconfiguration | Exact CORS origins, security headers on every response, no stack traces, production refuses weak secrets and insecure cookies, API responses sent with `Cache-Control: no-store` |

Headers from nginx: Content-Security-Policy (`script-src 'self'`, no inline scripts), X-Content-Type-Options, X-Frame-Options DENY, Referrer-Policy, Permissions-Policy, Cross-Origin-Opener-Policy, Cross-Origin-Embedder-Policy and Cross-Origin-Resource-Policy.

Other measures: containers run as non-root users; PostgreSQL and Redis are not published to the host; the API and Mailpit ports are bound to localhost; logs never contain passwords, tokens or cookies (checked after a full test run); `gitleaks`, `pip-audit` and `npm audit` run in CI and were clean at submission.

ZAP notices I left as they are: `style-src 'unsafe-inline'` (the toast library and the drag position set styles at runtime; inline scripts stay blocked), cacheable static files (the built JavaScript and CSS are meant to be cached), and comments inside third-party library code.

## Assumptions

- The project owner is also a member, so they can see and add tasks like everyone else.
- Only the owner adds or removes members, and the owner can't be removed.
- An assignee must be a member of the task's project.
- "All required task information" means title, description, due date and priority are filled in. Title alone is not enough.
- A member who is neither the creator nor the assignee can view a task but not edit it. The project owner is treated the same way for editing; owners only get the delete rule.
- Completed tasks can be reopened by their creator or assignee.
- When a member is removed, their Todo and In Progress tasks in that project become unassigned. Completed tasks keep them as assignee for the record.
- Deleting a project deletes its memberships, tasks, attachments and activity.
- Active projects are projects with at least one task that is not completed. Pending tasks are tasks in Todo or In Progress.
- A non-member asking for a project gets 403, as the brief says "deny". Returning 404 would hide that the project exists; it is a one-line change in the error mapping.
- New tasks can't have a due date earlier than yesterday (UTC). The day of slack covers people whose local date is behind UTC.
- Users can't delete their own account. That was not asked for.

## Trade-offs

- Logout and stateless JWTs: logout revokes the refresh token, but an access token already issued works until it expires (15 minutes at most). A deny-list of `jti` values would close that gap at the cost of a lookup on every request.
- Sync SQLAlchemy: FastAPI runs sync endpoints in a thread pool, which is plenty for this load and simpler to read than async sessions. The WebSocket route is async and only touches the database through the thread pool.
- Rate limits per IP: people behind one office IP share the limits. The limits are set high enough for that; per-account limits would be the next step.
- Migrations on container start: fine for one instance. With several instances, migrations should run as a separate release step.
- Files on a local volume: simple and enough for one server. More servers need object storage such as S3.
- Live events carry ids, not content: the browser refetches what changed through the normal, permission-checked API, so the WebSocket can never leak data a user isn't allowed to read. The cost is one extra request per change.
- Board limit: the board loads up to 100 tasks per project and says so if there are more. The List tab pages through everything.
- Activity log in the same transaction: simple and consistent, but every write also inserts an activity row.
- ILIKE search: fine at this size. For large data I would add a `pg_trgm` index or full-text search.
- Mailpit is for local testing only; in production the `SMTP_*` variables point at a real mail service.
- Light theme only, to spend the time on behaviour rather than a second colour scheme.

## What I would add next

- Comments on tasks, with mentions that send an email.
- Per-account login limits and an option to sign out other sessions from the Account page.
- Object storage for attachments, and image previews.
- Saved filters and a calendar view by due date.
