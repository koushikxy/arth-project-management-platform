# Pre-deploy checklist

Before deploying I went through three public checklists, picked the most starred ones, and checked every item that applies to this project.

| Source | Stars | Used for |
| --- | --- | --- |
| [thedaviddias/Front-End-Checklist](https://github.com/thedaviddias/Front-End-Checklist) | about 75k | Page, accessibility, performance, SEO, security and testing items (Critical and High priority only) |
| [shieldfy/API-Security-Checklist](https://github.com/shieldfy/API-Security-Checklist) | about 23k | Authentication, access, input, output, CI/CD and monitoring items for the API |
| [mercari/production-readiness-checklist](https://github.com/mercari/production-readiness-checklist) | about 1k | Health checks, logging, rollback and testing before going live |

Status: **Done** means it is in place and was checked, **N/A** means it does not apply to this app, **Not done** means I chose to leave it out (reason given).

## Page and frontend

| Item | Status | Where |
| --- | --- | --- |
| HTML5 doctype, UTF-8, responsive viewport, `lang` on the page | Done | `frontend/index.html` |
| Unique, descriptive title for every page | Done | `usePageTitle` hook, one call per page |
| Meta description, favicon, theme colour | Done | `frontend/index.html`, `public/favicon.svg` |
| Custom 404 page and error boundary | Done | `pages/NotFound.jsx`, `components/ErrorBoundary.jsx` |
| Custom page when the server is down (502, 503, 504) | Done | `public/50x.html`, `default.conf.template` |
| Loading, empty and error states on every data page | Done | skeletons, `ErrorState`, empty messages |
| Forms validate with clear messages, labels tied to inputs | Done | react-hook-form and zod, `Field` component |
| Show and hide password button | Done | `Field` component |
| Back links on detail and error pages | Done | `BackLink` component |
| No inline scripts, no `eval`, no external scripts | Done | CSP forbids them, nothing needs them |
| Code splitting, minified bundles, long lists paginated | Done | lazy routes, Vite build, API pagination |
| Skip link, keyboard use, visible focus, reduced motion | Done | `AppLayout`, board keyboard mover, `index.css` |
| Colour contrast, accessible names, landmarks | Done | axe found 0 violations on 9 pages, Lighthouse accessibility 100 |
| Works at phone widths without sideways scrolling | Done | 120 checks across browsers and phone sizes |
| Subresource integrity, image formats and sizes | N/A | no external scripts, only one SVG icon |
| Sitemap, canonical URLs, structured data | N/A | private app behind a login, kept out of search engines |
| Cookie banner and privacy policy link | N/A | one essential login cookie, no tracking or analytics |

## Security

| Item | Status | Where |
| --- | --- | --- |
| HTTPS everywhere and HTTP redirects to HTTPS | Done | Railway edge, checked with `curl` |
| HSTS header | Done | `security-headers.conf` |
| Content Security Policy, `X-Frame-Options`, `nosniff`, referrer and permissions policies | Done | `security-headers.conf` |
| Session cookie is `Secure`, `HttpOnly`, `SameSite=Strict` | Done | `routers/auth.py` |
| Tokens stored safely | Done | access token in memory only, refresh token in the HttpOnly cookie |
| Password hashing with a standard algorithm | Done | Argon2id |
| Short lived tokens with rotation and reuse detection | Done | 15 minute access token, rotating refresh token |
| Login rate limit | Done | slowapi, also holds against spoofed `X-Forwarded-For` |
| Validate input, no SQL injection, safe sort fields | Done | Pydantic limits, allow-listed sort, tried by hand |
| Ids outside the database range rejected | Done | 422 instead of a server error |
| Every endpoint needs a login, access checked per resource | Done | PBAC engine, tested with outsiders and removed members |
| `/auth/me` style endpoint instead of user ids in the path | Done | `GET /api/auth/me` |
| Generic error messages, no stack traces to the client | Done | central exception handler |
| No sensitive data in URLs or logs | Done | tokens only in headers and cookies |
| File uploads limited by type and size, served as downloads | Done | allow-list, 5 MB, `Content-Disposition: attachment`, sandbox CSP |
| Debug and API docs off in production | Done | `docs` is disabled when `ENVIRONMENT=production` |
| No secrets in the repo or the browser bundle | Done | gitleaks in CI, bundle searched by hand |
| Server banner hidden, directory listing off | Done | `server_tokens off` |
| Dependencies audited | Done | `pip-audit` and `npm audit` in CI, both clean |
| Random ids instead of counting ids | Not done | integer ids kept for simplicity, access is checked on every request instead |
| Lock the account after repeated failed logins | Not done | rate limit per address only, a lock would let anyone block a real user |
| CDN for uploaded files | Not done | files live on the server volume, fine at this size |

## Performance

| Item | Status | Where |
| --- | --- | --- |
| Text compression and long cache for built assets | Done | nginx `gzip`, `immutable` cache on `/assets/` |
| No cache on the HTML shell and on API responses | Done | nginx and API middleware |
| Fonts served from the same site | Done | `assetsInlineLimit: 0` so the CSP allows them |
| Page weight and speed | Done | Lighthouse performance 93, 251 KiB transferred, no layout shift |

## Production readiness (Mercari list)

| Item | Status | Where |
| --- | --- | --- |
| Health check endpoint and container health checks | Done | `/api/health` checks the database |
| Migrations run on start | Done | `scripts/start.sh` runs `alembic upgrade head` |
| Config comes from environment variables, sample file included | Done | `.env.example` |
| Structured logs with request ids, no secrets | Done | `core/logging`, `X-Request-ID` |
| Background work off the request path | Done | RQ worker for email and reminders |
| Automated tests, lint and build on every push | Done | GitHub Actions |
| Smoke test of the full Docker stack | Done | compose job in CI, also run by hand |
| Easy rollback | Done | Railway keeps earlier deployments, migrations are versioned |
| Browser end to end tests in the repo | Not done | I ran browser checks by hand with Playwright but did not keep them in the repo |
| Error monitoring service such as Sentry | Not done | logs only, listed under next steps in the README |
