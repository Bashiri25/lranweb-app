# وضعیت فعلی یکپارچه‌سازی بک‌اند — ۲۲ دسامبر ۲۰۲۶

> این بخش مرجع وضعیت فعلی است. بخش‌های تاریخی پایین‌تر، یادداشت‌های ممیزی مراحل قبلی‌اند و ممکن است نام شاخه/PR آن زمان را نشان دهند؛ آن‌ها را به‌عنوان وضعیت لحظه‌ای شاخه تلقی نکنید.

- شاخهٔ جاری: `integration/backend-unified`
- PR جاری: [#57](https://github.com/Bashiri25/lranweb-app/pull/57) — باز، Draft، ادغام‌نشده
- آخرین head هنگام این به‌روزرسانی: `b519abae7122eb0a2ad34b602ae92451f7483bf6`
- مقایسه با `main`: شاخه ۱۴۰ commit جلو و ۲ commit عقب است؛ تاریخچه diverged است و قبل از هر ادغام باید دو commit جدید main بازرسی و تغییرات به‌صورت کنترل‌شده همگام شوند.
- main در این مرحله تغییر نکرده است.
- آخرین head در GitHub Actions هنوز run قابل انتسابی در پاسخ API نشان نداده و combined status نیز check ثبت‌شده‌ای ندارد؛ بنابراین آخرین head تست‌شده/سبز نیست.
- آخرین CI موفقی که در سوابق قبلی ثبت شده مربوط به commit قدیمی‌تر است و اعتبار آن به head فعلی منتقل نمی‌شود.
- ZIP شاخه: [دریافت سورس کامل شاخه](https://github.com/Bashiri25/lranweb-app/archive/refs/heads/integration/backend-unified.zip)

## تغییرات استقرار موجود در شاخه
- `docker-compose.production.yml`: PostgreSQL، Django/Gunicorn، worker انقضای سفارش و Caddy.
- `Caddyfile`: reverse proxy و HTTPS.
- `server/config/settings.py`: تنظیمات fail-closed پایه، secure cookies، HTTPS redirect، HSTS و WhiteNoise.
- `server/requirements.txt`: وابستگی‌های Django/DRF/PostgreSQL/Gunicorn/WhiteNoise.
- راهنمای اجرا: `docs/backend-production-deployment.md`.

## مانع‌های پیش از تحویل production
1. اجرای CI کامل روی head نهایی و رفع خطاها.
2. همگام‌سازی کنترل‌شده با دو commit عقب‌ماندهٔ main، سپس اجرای دوبارهٔ تست‌ها.
3. اجرای واقعی `docker compose config`، build، migrations و smoke test در محیطی با Docker.
4. بازبینی امنیتی کنترل دسترسی، نشست و ابطال فوری access token، OTP و مدیریت اسناد.
5. پرداخت/تسویه واقعی، KYC، امضای الکترونیکی، اسکن بدافزار، backup/restore، مانیتورینگ و تست بار هنوز تأیید production ندارند.
6. فرانت‌اند در این بسته نیست؛ این تحویل فقط بک‌اند است.

## نکتهٔ مهم درباره Migrationهای messaging
- `0012_message_edit_history.py` مدل MessageEdit را می‌سازد.
- `0013_align_community_group_join_request.py` حالت Migration درخواست عضویت را با مدل فعلی هماهنگ می‌کند.
- این دو فایل جایگزین تست واقعی Migration graph نیستند؛ اجرای `makemigrations --check --dry-run` و `migrate --plan` روی آخرین head ضروری است.

---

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

## Third included slice: production security settings (selective PR #1 review)

A small, isolated subset of PR #1 was applied directly to the current integration settings, without importing its unrelated application, model, or migration changes:

- `DEBUG` now defaults to false; local development must explicitly set `DJANGO_DEBUG=True`.
- `DJANGO_SECRET_KEY` is required; production requires at least 50 characters.
- Empty production `ALLOWED_HOSTS` is rejected.
- HTTPS redirect, secure cookies and HSTS default on when `DEBUG=False`, with environment overrides for a correctly configured deployment.
- HSTS `includeSubDomains` now defaults to false; enable it only after verifying every affected subdomain supports HTTPS. HSTS itself should be enabled only after HTTPS is correctly deployed.
- SameSite=Lax is set for session and CSRF cookies.
- Baseline anonymous/user DRF throttling is enabled.

This change does not configure a reverse-proxy trust header. That must only be added after the actual proxy topology is known and the proxy is configured to overwrite forwarded headers.

## Security review findings: PR #2 is not ready for selective merge

- PR #2 is based on PR #1's branch, not current `main`; its mergeability applies only to that base.
- Its `0002_usersession` migration also adds `city`, `auto_join_city_groups` and `allow_personalized_recommendations` to User. Those fields already exist in the current main User model, so this migration must be reconciled against current main migrations before it can be used.
- The session-bound JWT implementation touches token issuance, OTP login, password reset, logout, logout-all and refresh rotation. It must be ported as one coherent unit with tests, not as isolated files.
- The PR's own description says all existing tokens without a session ID will be rejected after deployment; this is a breaking re-login event and needs a planned deployment window.
- The PR itself states its tests have not been run and malware scanning/quarantine is still a deployment requirement.

## Session security review: additional blockers found in PR #2

The current `main` account migration graph already contains:

- `0001_initial`
- `0002_securityauditevent`
- `0003_user_auto_join_city_groups_user_city`
- `0004_user_allow_personalized_recommendations`

PR #2 adds another migration named `0002_usersession` depending directly on `0001_initial`. This creates a conflicting migration graph (two leaf branches from 0001, with later migrations depending on a different 0002); its migration also re-adds three User fields already introduced by main's 0003/0004. It cannot be copied as-is. A safe port would need a new migration after current `0004` that creates only `UserSession`, followed by a full migration graph check.

Further code-review issues mean the session feature is not ready to port as a unit:

- `config/urls.py` on main still exposes `StandardUserTokenObtainPairView` and the stock `TokenRefreshView`; PR #2's session token views are not wired into those public routes.
- Review correction: in SimpleJWT's standard obtain serializer, `get_token()` is called after successful credential authentication, so the earlier concern that failed password authentication necessarily leaves orphan sessions is not established and is removed from this report.
- The refresh serializer performs `QuerySet.update()` for the rotated JTI and does not update `last_seen_at`; session lifecycle/audit semantics need explicit handling.
- The PR #2 account-view snapshot does not include the current main branch's platform-admin second-factor login flow. Before porting, its successful second-factor token issuance must also be bound to a server-side session; otherwise one authentication route could bypass the session model.
- Per-session revocation and logout paths need race-safe row locking and consistent refresh-token blacklist behavior.
- PR #2 changes OTP and password-reset behavior alongside token issuance; the code requires integration tests for every login/refresh/logout path before activation.

No session model, migration, endpoint, or token behavior has been ported in this iteration. The PR #2 code is a review reference only; its account views cannot replace the current main views wholesale. This is intentional: shipping a partially wired session mechanism could create a false sense of revocation while access tokens remain valid.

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


## تکمیل ممیزی نشست‌ها بر اساس نسخه فعلی main

در بازبینی مستقیم فایل‌های فعلی `main` مشخص شد چهار مسیر صدور/مدیریت توکن باید در طراحی نشست نهایی پوشش داده شوند:

1. ورود عادی با رمز از `/api/v1/auth/token/` که از `StandardUserTokenObtainPairSerializer` استفاده می‌کند.
2. ورود OTP کاربران عادی در `LoginOTPConfirmView`.
3. ورود مدیر پلتفرم پس از رمز و کد پیامکی در `PlatformAdminLoginConfirmView`؛ این مسیر علاوه بر access/refresh باید claim موجود `platform_admin_mfa=True` را حفظ کند.
4. تمدید توکن از `/api/v1/auth/token/refresh/`.

همچنین مسیرهای خروج فعلی عبارت‌اند از `LogoutView`، `LogoutAllView` و `SessionRevokeView`. مسیر ابطال فعلی با JTI کار می‌کند؛ طراحی نشست جدید باید مالکیت نشست را با UUID نشست و کاربر احراز‌شده کنترل کند و از تغییر قرارداد API بدون هماهنگی جلوگیری کند.

### ملاحظات پیاده‌سازی که باید پیش از تغییر کد رعایت شوند

- صدور هر سه نوع ورود باید از یک سرویس تراکنشی مشترک برای ساخت `UserSession` و تولید زوج توکن استفاده کند؛ claimهای اختصاصی مدیر MFA باید حفظ شوند.
- احراز هویت access باید علاوه بر امضای JWT، وجود نشست فعال و متعلق به همان کاربر را بررسی کند؛ blacklist کردن refresh به‌تنهایی access token را فوراً باطل نمی‌کند.
- refresh باید با قفل ردیف نشست، JTI جاری را بررسی کند و rotation/replay را در یک تراکنش انجام دهد.
- logout تک‌دستگاه باید فقط نشست متناظر با access token جاری را باطل کند؛ logout-all باید تمام نشست‌ها را باطل کند.
- reset رمز عبور باید همه نشست‌ها را revoke کند و رفتار `CHECK_REVOKE_TOKEN` یا معادل آن نیز جداگانه تست شود.
- migration جدید باید به آخرین migration واقعی `main` یعنی `0004_user_allow_personalized_recommendations` وابسته باشد و فقط مدل نشست را بسازد؛ migration قدیمی PR #2 که به `0001_initial` وابسته است قابل استفاده مستقیم نیست.
- API مدیریت نشست‌ها باید UUID نشست را بپذیرد، اما برای سازگاری باید مسیر و قرارداد قبلی تا زمان تصمیم صریح درباره نسخه‌بندی بررسی شود.
- تست‌ها باید ورود عادی، OTP، MFA مدیر، refresh rotation/replay، خروج یک دستگاه، خروج همه، reset رمز، مالکیت نشست و رد فوری access token باطل‌شده را پوشش دهند.

این بخش صرفاً ممیزی و معیار پذیرش است؛ هنوز مدل یا endpoint نشست در `main` یا PR #41 اضافه نشده است.


## یکپارچه‌سازی اعتبارسنجی ایده‌ها

از شاخه‌های PR #36 و PR #37، تغییرات انتخابی مربوط به اپ `ideas` به این شاخه منتقل شد:

- نرمال‌سازی برچسب‌ها: حذف فاصله ابتدا/انتها، حذف تکراری‌های بدون حساسیت به حروف، رد برچسب خالی/غیرمتنی/بیش از ۴۰ نویسه و سقف ۲۰ برچسب.
- اعتبارسنجی فیلترهای فهرست ایده: `q` حداکثر ۱۲۰ نویسه، `industry` حداکثر ۱۰۰ نویسه و `stage` فقط از مقادیر `ProjectStage`.
- فیلترهای فهرست فقط پس از اعتبارسنجی serializer به QuerySet اعمال می‌شوند.
- تست‌های واحد مربوط به برچسب‌ها و فیلترها اضافه شدند.

این انتقال فقط فایل‌های serializer، view و tests اپ ایده را شامل می‌شود؛ شاخه‌های پایه PRهای #36 و #37 و تغییرات نامرتبط آن‌ها منتقل نشده‌اند. تست‌های Django و CI برای commit جدید هنوز اجرا/تأیید نشده‌اند؛ بنابراین این تغییرات آماده ادغام نهایی اعلام نمی‌شوند.


## تکمیل ممیزی بک‌اند شاخه‌های جداگانه (۲۲ دسامبر ۲۰۲۶)

### PR #29 — دفتر سهام و انتقال با تأیید دو مدیر
- شاخه مستقیماً از `main` منشعب شده و در مقایسه فعلی ۵۶ commit جلو و صفر commit عقب است؛ تمام ۲۰ فایل تغییرکرده در این PR مربوط به بک‌اند یا CI هستند.
- Migration جدید `marketplace.0025_platform_equity_governance` به `marketplace.0024_one_pending_payment_per_order` وابسته است؛ از نظر ترتیب ظاهری با زنجیره Migration بازارگاه در main سازگار است، اما باید در CI با کل Migration graph بررسی شود.
- سرویس انتقال، ردیف تنظیمات یکتا و موجودی‌ها را با `select_for_update` قفل می‌کند، درخواست‌های در انتظار را از موجودی قابل انتقال کم می‌کند، تأیید مدیر ثبت‌کننده را رد می‌کند و مجموع سهام را پس از انتقال کنترل می‌کند.
- APIهای سهام با `PlatformAdminMFA` محافظت شده‌اند و رخدادهای مقداردهی/ثبت/تصمیم انتقال در audit ثبت می‌شوند.
- قاعده تأیید دو مدیر در این PR محدود به انتقال سهام است؛ نباید به عملیات روزمره مدیریت کاربران تعمیم داده شود.
- نتیجه تست‌ها و CI آخرین head هنوز در این ممیزی مستقلاً تأیید نشده است؛ PR همچنان Draft و ادغام‌نشده است.
- وضعیت: **قابل بررسی برای انتقال انتخابی پس از اجرای تست‌ها و بازبینی نهایی**؛ هنوز وارد شاخه integration نشده است.

### PR #8 — گردش عضویت گروه‌ها، پیام‌رسان و قابلیت‌های گسترده
- شاخه نسبت به main دارای ۱۰۶۹ commit جلو و ۳۰۶ commit عقب است و PR شامل تغییرات بک‌اند و فرانت‌اند است.
- تغییرات بک‌اند قابل توجه‌اند: پروفایل حرفه‌ای و ارتباط دوطرفه، نشست و نسخه توکن، عضویت/دعوت گروه، پیام‌رسان، تیم و وظایف، پشتیبانی و گزارش تخلف، رویدادها و Outbox، سند و اسکن ضدبدافزار، پرداخت/تسویه و ماژول‌های تجاری.
- به علت فاصله زیاد از main، تعداد زیاد Migrationها، تغییرات هم‌زمان در مدل‌ها و احراز هویت، و وجود فایل‌های فرانت‌اند، انتقال مستقیم یا cherry-pick گسترده ممنوع است.
- لازم است هر اپ بک‌اند جداگانه با مدل‌ها و Migrationهای main تطبیق داده شود؛ ابتدا زنجیره Migration و وابستگی‌ها، سپس سرویس‌ها/مجوزها و در پایان تست‌ها.
- وضعیت: **فقط مرجع بررسی؛ غیرقابل ادغام مستقیم**.

### PRهای پنل مدیریت و امنیت
- PR #34 به شاخه `feat/platform-admin-panels` وابسته است؛ endpoint جزئیات فقط‌خواندنی کاربران و تاریخچه امنیتی را اضافه می‌کند. پیش از انتقال باید PR پایه و قرارداد مدل نشست/رویدادهای audit با main تطبیق داده شود.
- PR #35 بر PR #34 بنا شده و CI، اسکن امنیتی و Dependabot را اضافه می‌کند؛ تا زمانی که زنجیره پایه تعیین تکلیف نشده، انتقال مستقل آن انجام نمی‌شود.
- PR #2 نشست‌های سروری را اضافه می‌کند اما Migration آن با زنجیره حساب main تعارض دارد؛ انتقال مستقیم ممنوع است. پیاده‌سازی باید پس از آخرین Migration فعلی accounts ساخته شود و تمام مسیرهای ورود عادی، OTP و MFA مدیر را پوشش دهد.
- PR #6 تاریخچه ویرایش پیام به PR #2 وابسته است؛ تا تعیین تکلیف مدل نشست و شاخه امنیتی، جداگانه منتقل نمی‌شود.

### ترتیب بعدی
1. تکمیل بازبینی و تست PR #29 و در صورت سبزشدن، انتقال انتخابی فقط فایل‌های بک‌اند آن به شاخه integration.
2. استخراج قابلیت‌های بک‌اند PR #8 به بسته‌های مستقل بر اساس اپ و Migration؛ بدون فایل frontend.
3. بازبینی زنجیره مدیریت کاربران (#34 و #35) پس از تعیین تکلیف نشست و audit.
4. بازبینی پیام‌رسان و تاریخچه پیام بعد از تثبیت مجوز عضویت و نشست‌ها.

این گزارش به معنی اجرای تست، تأیید امنیتی یا ادغام هیچ‌یک از PRهای فوق نیست. `main` همچنان دست‌نخورده می‌ماند.


### بازبینی عمیق‌تر PR #29 — مانع انتقال
- بررسی آخرین اجرای GitHub Actions برای head برابر `0b782d56f35eed64f4ddb7acc0437e7ca0303206` نشان داد workflow با نام `Backend checks` در run شماره ۱۳۸۱ و job با نام `django-checks` با نتیجه **failure** پایان یافته است. وضعیت commit نیز check موفقی گزارش نمی‌کند. لاگ کامل job از API در دسترس نبود؛ بنابراین علت شکست هنوز مشخص نیست.
- یک ناسازگاری مهم با تصمیم محصول پیدا شد: تابع `initialize_platform_equity` در PR #29 مستقیماً توسط هر یک از دو مدیر اصلی دفتر را مقداردهی می‌کند و API آن نیز فوراً موجودی‌ها را ایجاد می‌کند. طبق تصمیم قبلی محصول، **پیشنهاد اولیه باید توسط یکی از دو مدیر ثبت و توسط مدیر اصلی دیگر تأیید شود**؛ پس کد فعلی این بخش نباید عیناً منتقل شود.
- تصمیم محصول دیگر: در حال حاضر فقط دو مدیر اصلی وجود دارند؛ اضافه‌شدن مدیران آینده نیازمند انتصاب رسمی است و خرید سهام به‌تنهایی نباید دسترسی مدیریتی ایجاد کند. مدل انتقال PR #29 این جداسازی را حفظ می‌کند، اما باید در تست‌های یکپارچه تثبیت شود.
- به‌دلیل شکست CI، عدم تطابق گردش مقداردهی اولیه و نیاز به بررسی دقیق فایل‌های تغییرکرده خارج از محدوده سهام (مالی فروشنده، مجوز سفارش‌ها، URL اپ AI و audit)، انتقال کل PR #29 متوقف است.
- مسیر اصلاح: نگه‌داشتن منطق انتقال سهام به‌عنوان پایه؛ طراحی مدل/سرویس «پیشنهاد مقداردهی اولیه» با وضعیت pending و تصمیم مدیر دوم؛ قفل و محدودیت یکتای پایگاه داده برای جلوگیری از چند پیشنهاد/مقداردهی هم‌زمان؛ ایجاد موجودی‌ها فقط در تراکنش تأیید؛ تست رد خودتأییدی، رد پیشنهاد، تأیید توسط مدیر دوم، تلاش هم‌زمان، مقداردهی دوباره و عدم اعطای نقش مدیریتی به دارنده سهام.
- تا رفع این موارد، PR #29 فقط مرجع کد است و وارد شاخه integration نمی‌شود.

## Unified staging branch update — 22 December 2026

The dedicated staging branch is now integration/backend-unified, based on integration/backend-consolidated and ultimately on the current main. The staging PR is #57. Main has not been changed.

### Selectively included backend work

- PR #48: configurable private-document upload size limit (25 MiB default) and API tests.
- PR #55: current team membership is required for team-conversation listing, message read/write/delete and read-state; owner-only member removal revokes the conversation participant in the same transaction; legitimate rejoining restores participant activity.
- PR #56: account login uses the canonical platform-admin identity helper; regression tests cover ordinary, active-admin and inactive-admin accounts.
- PR #42: two-primary-admin equity initialization proposal/approval, transfers, immutable ledger and reconciliation. The proposing admin cannot approve their own proposal; equity ownership does not grant admin permissions. Strict integer parsing was added so fractional JSON numbers and booleans cannot be silently truncated into share counts.
- PR #52 was not merged as-is because its branch carried the stale broken platform-admin helper. Its OTP changes were ported selectively onto the canonical helper version: row-locked verification, atomic single-use challenge consumption, and persisted failed-attempt counters. Regression tests now cover OTP reuse and failed-attempt persistence.
- Production settings were tightened selectively: wildcard hosts are rejected, HTTPS redirect requires explicit trusted HTTPS origins, and HSTS preload requires a one-year policy with includeSubDomains. HSTS includeSubDomains remains off by default.

### Explicitly excluded or deferred

- PR #2 server-side session/JWT implementation: its migration conflicts with the current accounts migration graph and it does not cover every current login path; no partial session implementation was imported.
- PR #4 and PR #8: large, stale/diverged branches with overlapping changes and frontend files; they require app-by-app backend extraction and migration reconciliation, not direct merge.
- PR #9 calendar: depends on the broad PR #8 base and reports failed checks; deferred until its backend dependencies are extracted and validated.
- PR #29 equity implementation: superseded by PR #42's proposal/second-admin approval flow, which matches the product rule.
- PR #47 production defaults: only the safe validation portions were ported; its default enabling of HSTS includeSubDomains was deliberately not copied.
- PR #49/#50 admin-helper duplicates and PR #51/#53 team-membership duplicates: superseded by #56 and #55 respectively.
- PR #43 query validation overlaps the selected validation already in this branch.
- Notification, group-moderation, employee-request, and broad admin-panel chains remain deferred until their base dependencies and tests are independently reviewed.

### Verification status

- GitHub Actions run 1539 completed successfully on the current unified head.
- PostgreSQL migration application passed, Django system checks passed, and all 192 backend tests passed.
- The test suite covers the selected account/OTP, platform-admin identity, team membership revocation, private document upload limits, marketplace/cart/discount, and two-admin equity workflows.
- This is a successful CI milestone, not a complete production security certification. Concurrency stress testing, dependency/security scanning, deployment configuration review and the deferred feature chains remain outstanding.
- PR #57 remains Draft while the remaining backend branches and dependency chains are reviewed. Do not merge to main until the complete requested backend scope has been reconciled and the final CI run passes.

 
### Migration repairs made during CI

- Connected the payment-capture migration to the PaymentTransaction creation migration so the model exists before its foreign key is added.
- Resolved overlapping marketplace migration branches by making the commission-allocation migration depend on the seller-payable backfill and removing duplicate AddField operations.
- Added a merge migration for the four marketplace index renames required by the current Django version.
- Disabled the redundant SlugField pattern index while retaining the unique slug index, avoiding a PostgreSQL duplicate-index creation failure.
- Shortened the platform equity transfer index name to stay within Django's 30-character limit.


---

## وضعیت واقعی شاخه یکپارچه‌سازی در ۲۲ دسامبر ۲۰۲۶

این بخش، گزارش وضعیت قبلی همین سند را برای PR #57 به‌روزرسانی می‌کند. بخش‌های تاریخی بالا یادداشت ممیزی مراحل قبلی هستند و نباید به‌عنوان وضعیت فعلی شاخه تلقی شوند.

- شاخه جاری: `integration/backend-unified`
- PR جاری: #57 (باز، Draft، مقصد `main`)
- آخرین head مشاهده‌شده هنگام ثبت این یادداشت: `54605cebd5f5edcba9b82d39a8234fe122db59c2`
- PR شامل ۴۶ فایل تغییرکرده است؛ فایل‌های تغییرکرده در PR فعلی در محدوده بک‌اند، مستندات و CI هستند و فرانت‌اند در این PR قرار ندارد.
- اجرای CI شماره 1540 روی commit قبلی با نتیجه `success` تمام شد؛ نصب وابستگی‌ها، بررسی Migrationهای commit‌شده، اعمال Migrationها، Django system checks و تست‌های خودکار همگی موفق شدند.
- برای head فعلی فوق، اجرای CI شماره 1545 با شناسه `50926717110` در زمان ثبت این یادداشت در وضعیت `queued` است. نتیجه اجرای 1540 را نباید به head جدیدتر تعمیم داد.

### قابلیت‌های حاضر در شاخه فعلی PR #57

- اعتبارسنجی ورودی‌های جست‌وجوی متخصصان و ایده‌ها و تست‌های مرتبط.
- تنظیمات پایه fail-closed برای production و محدودیت‌های اولیه میزبان، کلید محرمانه، HTTPS و cookieها.
- OTP یک‌بارمصرف و کنترل تلاش‌ها در شاخه ادغام؛ باید قبل از انتشار، سناریوهای هم‌زمانی و مسیرهای تمام روش‌های ورود مستقل مرور شوند.
- سقف اندازه بارگذاری اسناد خصوصی؛ این به‌تنهایی storage خصوصی امن، اسکن بدافزار یا کنترل دانلود در production را اثبات نمی‌کند.
- لغو دسترسی گفتگوی تیم با حذف عضویت و تست‌های دسترسی.
- تشخیص متمرکز هویت مدیر پلتفرم و تست‌های رگرسیون.
- دفتر سهام و گردش تأیید حساس دو مدیر، با تاریخچه و تست‌های مربوطه.
- API صندوق اعلان خصوصی: فهرست، شمارنده خوانده‌نشده، خواندن تکی و خواندن همه. این API فعلاً بلادرنگ یا push نیست.

### موارد تکمیل‌نشده و موانع استقرار واقعی

1. نشست‌های سروری و ابطال فوری access token: PR #2 بررسی شده اما migration و مسیرهای ورودش با main ناسازگار است؛ هنوز پیاده‌سازی یکپارچه و فعال نشده است.
2. پرداخت واقعی و تسویه: تنظیمات درگاه به‌تنهایی به معنی فعال بودن پرداخت end-to-end، تطبیق مالی، بازپرداخت و تسویه production نیست.
3. KYC، امضای الکترونیکی معتبر و الزامات حقوقی.
4. storage خصوصی production، مجوز دانلود، اسکن بدافزار و پشتیبان‌گیری امن.
5. مدیریت کامل گروه‌ها و چرخه دعوت/عضویت، اعلان‌های بلادرنگ و push.
6. تنظیمات PostgreSQL production، secrets manager، reverse proxy و TLS، مانیتورینگ، logging امن، rate limiting متناسب با ترافیک و برنامه بازیابی.
7. تست نفوذ، تست بار، بازبینی مستقل مجوزها و تأیید نهایی تمام workflowهای تجاری.

### تصمیم انتشار

این شاخه یک نسخه staging بک‌اند با CI در حال اعتبارسنجی است؛ هنوز نباید به‌عنوان نسخه نهایی production یا backend کاملاً تکمیل‌شده معرفی شود. ادغام در `main` تا وقتی CI روی آخرین head سبز، بازبینی تغییرات حساس کامل و الزامات استقرار محیط مقصد تعیین تکلیف نشده، انجام نشود.
