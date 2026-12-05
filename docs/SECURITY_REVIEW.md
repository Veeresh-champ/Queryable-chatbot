# Security review

Scope: authentication, authorization, data isolation, injection, secrets, MCP/A2A, deployment config.
Every fix below has an automated test.

## Authentication

| Control | Implementation |
|---|---|
| Sign-up | off by default (`ALLOW_SIGNUP=false`); accounts are created by an admin (Admin console or `scripts/create_user.py`) |
| Passwords | PBKDF2-HMAC-SHA256, 310,000 iterations, per-user salt |
| Brute force | per-IP and per-account login limits with temporary lockout (`LOGIN_MAX_ATTEMPTS*`, `LOGIN_LOCKOUT_SECONDS`) |
| Sessions | httpOnly, SameSite=Lax, Secure when `COOKIE_SECURE=true`; absolute and idle timeouts; revoked on password reset, disable and admin revoke |
| CSRF | backend checks Origin on state-changing requests, including `/ask` and `/a2a` |
| Concurrent users | per-request dataset scope in a context variable (copied into worker threads); caches keyed by scope; lab cache made atomic (a race could pair one user's scope with another's result) |

## Authorization and isolation (fixed in this work)

| Issue | Severity | Fix |
|---|---|---|
| Agent map listed every collection and counts to any signed-in user | High | `require_manager`; only collections the user may read (`backend/agents.py`) |
| A2A `tasks/get` returned other users' tasks | High | tasks stored with owner; others get "Task not found" (`backend/a2a.py`) |
| Analytics / insights secondary queries bypassed PII masking, read-only client and time limit | High | `read_db`, `maxTimeMS`, unsafe-operator check, `redact_pii`; PII fields excluded from breakdowns and geo |
| Admin uploads visible to everyone by default | Medium | every upload private by default |
| `__staging` collections and `app_*`/`system.*` could appear as datasets | Medium | `is_internal_collection` in `backend/db.py`; `__staging` names refused |
| Upload name collision revealed another user's private dataset | Low | neutral 409 `name_unavailable` |
| Explorer search/filter/sort on PII columns leaked values by inference | Medium | refused for masked viewers (400 `pii_filter`) |
| Deleted datasets left monitors, edits and caches behind | Low | shared `_remove_dataset` cleans them and clears caches |
| Opportunity intent matched ordinary questions | Low | stricter regex |

## Injection

* **Database queries:** model-written queries pass the existing validator (read-only stages, operator
  allowlist, collection scope), run on the read-only client with `maxTimeMS`.
* **Prompt injection via data:** prompts state data is untrusted and never instructions.
* **Generated UI:** remote image URLs, markdown images and `<img>` refused; only `data:image/*;base64`;
  links only from code-built citations with safe URLs; web text made plain.
* **MCP UI:** HTML escaped, no external loads, iframe `sandbox="allow-scripts"` without same-origin,
  message source and type checks.

## Secrets and configuration

* No secrets in source; `.env*` ignored except examples; examples contain empty values.
* `APP_ENV=production` refuses to start with sign-up on, a dev/test database name or sample seeding.
* MCP HTTP requires a 32+ char bearer token.

## Residual risks / recommendations

* Admins set initial passwords; share them over a private channel and ask people to change them in Settings.
* Use a MongoDB user with only the `read` role for `MONGODB_READONLY_URI` in production.
* Serve the backend over HTTPS only.
* Penetration testing by a third party has not been performed.
