# Autonomous backend development rules

These instructions apply to AI coding agents and automated contributors working in this repository.

## Scope and architecture
- The backend lives in `server/` and is a Django + Django REST Framework modular monolith.
- Keep changes inside the backend/security scope unless the task explicitly asks otherwise.
- Read the relevant models, serializers, views, permissions, URLs, migrations, tests and settings before changing behavior.
- Follow existing app boundaries and conventions; do not introduce a second architecture or duplicate an existing service.
- Do not reintroduce the removed site-builder feature.

## Required workflow
1. Inspect the current branch, working tree, relevant PR chain and existing implementation before editing.
2. Write a short plan and identify security/privacy implications.
3. Make the smallest coherent change; add regression tests for changed behavior.
4. Run the narrowest relevant tests first, then Django checks, migration checks and the full backend suite when practical.
5. Review the diff for authorization gaps, IDOR, unsafe input/output, secret leakage, race conditions and unintended data exposure.
6. Create a focused pull request with a Persian or clear English summary, test results, limitations and rollback notes.
7. Never claim a test, scan, deployment or security property succeeded unless its result was actually observed.

## High-risk changes: human review required
Do not merge, deploy, or enable automatic approval for changes involving:
- authentication, password reset, OTP, MFA, JWT/session issuance or revocation;
- authorization, founder/admin permissions, account suspension or access-control policy;
- ownership, platform shares, investment ledgers, agreements or financial state;
- schema/data migrations, destructive data operations or production settings;
- file upload, private-document access, cryptography, secrets or security middleware.

Agents may prepare these changes and tests in a draft PR, but a human maintainer must review them before merge or release. Never approve your own PR.

## Security requirements
- Enforce authorization on the server for every protected object and action; do not rely on hidden routes or frontend checks.
- Use Django ORM/parameterized queries; never concatenate untrusted input into SQL.
- Validate and normalize input at boundaries; encode output and avoid unsafe HTML rendering.
- Do not log passwords, tokens, OTPs, secret keys, private document contents or raw sensitive audit payloads.
- Keep private files outside public media/static roots and preserve existing access controls.
- Treat IP addresses, user agents and audit data as sensitive; minimize collection and exposure.
- Do not weaken throttling, password validation, TLS/cookie/HSTS settings or security checks to make CI pass.
- Do not add credentials or real secrets to source, fixtures, logs, tests or workflow files.
- Do not claim application code alone prevents DDoS, zero-days, ransomware or host compromise; document required infrastructure controls.

## Dependency and workflow rules
- Keep dependencies minimal and compatible with the supported Python/Django versions.
- Review Dependabot changes for compatibility and known vulnerabilities; do not blindly merge dependency updates.
- CI must run on pull requests and relevant development branches.
- Workflows use least-privilege permissions, bounded timeouts and no production credentials.
- Do not add automatic merge/deploy for security-sensitive changes.
- If a security scanner reports a finding, triage and document it; do not suppress it without a justified, narrow exception.

## Completion report
Report changed files, branch/PR, checks actually run and their outcomes, outstanding risks, and whether human review is still required. Separate implemented controls from infrastructure controls that still need deployment.
