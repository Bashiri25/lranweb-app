# Backend coding-agent instructions

Follow the repository-wide `AGENTS.md` before making changes.

- Work only in `server/` and backend-related CI/security configuration unless explicitly instructed otherwise.
- Inspect existing code and PR dependencies before editing; preserve the Django modular-monolith architecture.
- Add regression tests for every changed authorization, validation, privacy or security behavior.
- Run the relevant Django tests, `python manage.py check`, and `python manage.py makemigrations --check --dry-run` when applicable. State clearly when a command could not be run.
- Never weaken security controls or hide scanner findings merely to obtain a green check.
- Never expose secrets, credentials, JWTs, OTPs, private file contents or raw sensitive audit details.
- Authentication, permissions, founder administration, shares/investments, migrations, private files and production security settings are high-risk: prepare a draft PR and require human review. Do not merge or deploy them autonomously.
- Use least privilege, focused diffs, bounded changes and explicit rollback notes.
- Do not state that infrastructure-level protections such as WAF/CDN/DDoS mitigation are active unless deployment evidence confirms it.
