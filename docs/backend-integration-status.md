# Backend integration status

## Integration branch

- Branch: `integration/backend-consolidated`
- Starting point: PR #38 head `a922174c9195dcc516f5b964483295be10897c2c`
- Current integration commit: `ee44ad706c46fc1362e1ac2bf86dcf8d5cd4f58c`
- Base lineage: PR #38 is directly based on `main`; no unrelated frontend branch was included.

## Included in this integration slice

PR #38: expert directory query validation.

- Adds bounded validation for `skill`, `city` and `q` query parameters.
- Keeps the expert directory public.
- Adds API tests for valid filtering, whitespace-only filters, overlong values and public access.
- Keeps changes within `server/apps/experts/`; no migration and no frontend changes.

Follow-up cleanup in this branch:

- Removes duplicated imports introduced in the PR serializer file.
- Explicitly enables whitespace trimming on all three query fields.
- Preserves the existing serializer and API behavior outside query normalization.

## Second included slice: account data retention regression tests (PR #3)

PR #3 is directly based on `main` and changes only `server/apps/accounts/tests.py`.

- Adds regression coverage that logout blacklists the refresh token but does not deactivate/delete the account or its ideas, conversations, participants and messages.
- Adds a test that OTP login after logout returns the same existing account rather than creating a duplicate.
- No production account behavior was changed by this slice; it adds tests only.
- The source PR branch was behind current `main` and lacked later platform-admin authentication regression tests. Its test additions were therefore ported onto the current `main` version instead of replacing the file wholesale; the existing tests were preserved.

## Not included

No other PR has been merged into this branch. The selected backend-only changes from PR #38 and the test-only change from PR #3 were applied selectively. In particular, the dependent chains for security defaults, messaging, group workflows, platform admin, equity governance, calendar and broad platform foundations remain separate.

## Verification status

- Patch and current files were inspected through GitHub.
- No local Python/Django runtime was available in this workflow, so `manage.py check`, the expert test module, full test suite and migration checks have **not** been run here.
- GitHub Actions status must be checked on the integration commit/PR before treating this slice as verified.
- This branch is isolated; `main` has not been modified.

## Next consolidation order

1. Resolve and review PR #1 production defaults, then PR #2 audit/session controls.
2. Review PR #4 guest access and account data-retention PR #3 as separate security/privacy changes.
3. Rebase/review the broad PR #8 backend-only changes without importing frontend files, then inspect dependent PR #9.
4. Review messaging and notifications PRs in their actual base chain (#15, #17-#23), not by numeric order alone.
5. Review founder administration and equity governance (#24, #29, #33-#35) as high-risk changes requiring human review.
6. Add regression tests, run migrations and full CI before any merge to `main`.
