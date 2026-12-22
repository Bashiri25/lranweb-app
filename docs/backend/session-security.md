# Account sessions and security audit

All access and refresh tokens are bound to a server-side `UserSession`. An access token is accepted only while its session is active and unexpired. Revoking a session therefore invalidates its access token on the next request, rather than waiting for the JWT expiration.

## Authentication

- Password login uses the session-bound token serializer.
- OTP login and the platform-admin MFA flow use `create_session_tokens`.
- Refresh requests use `SessionTokenRefreshView`; refresh rotation updates the session's current JTI under a row lock.
- Tokens issued before session binding do not contain a session ID and are rejected. Users must sign in again after deployment.

## Session endpoints

All routes require authentication:

- `POST /api/v1/accounts/logout/` — revoke the current session; send its matching refresh token.
- `POST /api/v1/accounts/logout-all/` — revoke all active sessions and blacklist outstanding refresh tokens.
- `GET /api/v1/accounts/sessions/` — list active sessions for the current account.
- `POST /api/v1/accounts/sessions/{session_id}/revoke/` — revoke one of the current account's sessions.
- `GET /api/v1/accounts/security/events/` — list the current account's latest security events.

A session ID is scoped to its owner. A refresh token from another device cannot be used to log out the current device. Session refresh is single-use through JTI rotation.

## Reverse proxies and audit IPs

`TRUSTED_PROXY_IPS` is an optional comma-separated allowlist of exact reverse-proxy IP addresses. Only when the direct peer matches this allowlist is the forwarded client IP trusted. Leave it empty when the application is not behind a known proxy; never put client-controlled IP ranges in this setting.

Audit metadata redacts password, OTP, token, cookie, authorization, API-key, and secret fields before persistence. Security audit events and session records are read-only in Django admin.

## Operational notes

- Use HTTPS in production.
- Keep `SECRET_KEY`, SMS credentials, database credentials, and proxy configuration outside source control.
- Run `python manage.py migrate` before deploying the session-bound authentication change.
- After deployment, require a fresh login on every device because pre-existing tokens are not session-bound.
