from html.parser import HTMLParser
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "index.html"
CSS = ROOT / "styles.css"
JS = ROOT / "app.js"
ROOT_ENTRY = ROOT.parent / "index.html"


class MarkupAudit(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.pages, self.routes, self.assets = [], [], [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.append(attrs["id"])
        if attrs.get("data-page"):
            self.pages.append(attrs["data-page"])
        for attr in ("data-route", "data-route-link"):
            if attrs.get(attr):
                self.routes.append(attrs[attr])
        if tag in {"script", "link"}:
            asset = attrs.get("src") if tag == "script" else attrs.get("href")
            if asset and not asset.startswith(("http://", "https://", "//", "#")):
                self.assets.append(asset.split("?", 1)[0])


class FrontendSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = HTML.read_text(encoding="utf-8")
        cls.css = CSS.read_text(encoding="utf-8")
        cls.js = JS.read_text(encoding="utf-8")
        cls.parser = MarkupAudit()
        cls.parser.feed(cls.html)
        cls.parser.close()

    def test_no_duplicate_html_ids(self):
        duplicates = sorted({x for x in self.parser.ids if self.parser.ids.count(x) > 1})
        self.assertEqual([], duplicates, f"Duplicate HTML IDs: {duplicates}")

    def test_page_routes_are_unique(self):
        duplicates = sorted({x for x in self.parser.pages if self.parser.pages.count(x) > 1})
        self.assertEqual([], duplicates, f"Duplicate page routes: {duplicates}")
        self.assertGreaterEqual(len(self.parser.pages), 18)

    def test_navigation_targets_exist(self):
        missing = sorted(set(self.parser.routes) - set(self.parser.pages))
        self.assertEqual([], missing, f"Navigation targets without page sections: {missing}")

    def test_all_seventeen_standalone_entry_pages_exist(self):
        entry_pages = [
            "index.html", "ideas.html", "idea-detail.html", "experts.html",
            "investment.html", "workspace.html", "messages.html", "profile.html",
            "learning.html", "events.html", "saved.html", "market.html",
            "community.html", "team.html", "notifications.html", "signup.html",
            "role.html", "extensions.html",
        ]
        self.assertEqual(18, len(entry_pages))
        missing = [name for name in entry_pages if not (ROOT / name).is_file()]
        self.assertEqual([], missing, f"Missing standalone page entry files: {missing}")
        for name in entry_pages[1:]:
            content = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn("./index.html#", content, f"{name} must open its matching application route")

    def test_root_entry_redirects_to_frontend(self):
        entry = ROOT_ENTRY.read_text(encoding="utf-8")
        self.assertIn('url=./frontend/', entry)
        self.assertIn('new URL("./frontend/", window.location.href)', entry)

    def test_navigation_script_and_page_visibility_are_wired(self):
        self.assertIn('function navigate(route, push = false)', self.js)
        self.assertIn('view.dataset.page === route', self.js)
        self.assertIn('.page-view.active{display:block}', self.css)
        self.assertIn('.page-view{display:none', self.css)
        self.assertEqual(18, len(self.parser.pages))

    def test_local_assets_exist(self):
        missing = [x for x in self.parser.assets if not (ROOT / x).is_file()]
        self.assertEqual([], missing, f"Missing local assets: {missing}")

    def test_demo_mode_blocks_api_requests(self):
        self.assertIn("window.IDEAFARIN_DEMO_MODE !== false", self.js)
        guard = re.search(r"async function apiRequest\s*\([^)]*\)\s*\{([\s\S]*?)\n\s*const token", self.js)
        self.assertIsNotNone(guard, "Could not locate API request guard")
        self.assertIn("if (DEMO_MODE) throw new Error", guard.group(1))
        fetch_calls = re.findall(r"(?<![\w.])fetch\s*\(", self.js)
        self.assertEqual(1, len(fetch_calls), "Only the guarded API helper may contain fetch()")
        self.assertLess(self.js.index("if (DEMO_MODE) throw new Error"), self.js.index("fetch(API_BASE"))

    def test_auth_live_does_not_intercept_demo_authentication(self):
        auth = (ROOT / "auth-live.js").read_text(encoding="utf-8")
        self.assertIn("if (window.IDEAFARIN_DEMO_MODE !== false) return;", auth)
        self.assertLess(auth.index("if (window.IDEAFARIN_DEMO_MODE !== false) return;"), auth.index('document.addEventListener("submit"'))
        self.assertIn("const DEMO_MODE = window.IDEAFARIN_DEMO_MODE !== false;", self.js)
    def test_live_messaging_assets_are_loaded(self):
        self.assertIn("./auth-live.js", self.html)
        self.assertIn("./messaging-live.js", self.html)
        self.assertIn("./moderation-live.js", self.html)
        self.assertIn("./notifications-ops-live.js", self.html)
        self.assertIn('id="notificationOpsPanel"', self.html)
        self.assertIn("./extensions-live.js", self.html)
        self.assertIn('id="extensionPublicList"', self.html)
        self.assertIn('data-page="extensions-page"', self.html)
        self.assertIn('id="liveConversationList"', self.html)
        self.assertIn('id="liveChatMessages"', self.html)
        self.assertNotIn("هیچ گفت‌وگوی خصوصی نمونه‌ای", self.html)

    def test_members_can_report_messages_and_whole_conversations(self):
        messaging = (ROOT / "messaging-live.js").read_text(encoding="utf-8")
        self.assertIn('id="liveReportConversation"', self.html)
        self.assertIn('گزارش تخلف', messaging)
        self.assertIn('/api/v1/support/reports/conversations/', messaging)
        self.assertIn('window.IdeafarinMessagingApi = { api }', messaging)

    def test_manager_moderation_queue_and_evidence_review_are_connected(self):
        moderation = (ROOT / "moderation-live.js").read_text(encoding="utf-8")
        self.assertIn('id="moderationManagerPanel"', self.html)
        self.assertIn('id="moderationDecisionForm"', self.html)
        self.assertIn('/api/v1/support/moderation/cases/', moderation)
        self.assertIn('/evidence/?limit=100&offset=', moderation)
        self.assertIn('/manage/', moderation)
        self.assertIn('ideafarin:authenticated', moderation)

    def test_account_sanctions_and_appeals_are_connected(self):
        moderation = (ROOT / "moderation-live.js").read_text(encoding="utf-8")
        self.assertIn('id="accountSanctionManagerPanel"', self.html)
        self.assertIn('id="accountSanctionUserPanel"', self.html)
        self.assertIn('/api/v1/support/moderation/sanctions/', moderation)
        self.assertIn('/api/v1/support/moderation/sanctions/appeals/', moderation)
        self.assertIn('dataset.sanctionAction', moderation)
        self.assertIn('account-sanction-appeal-review-form', moderation)

    def test_moderation_appeals_are_connected_for_users_and_managers(self):
        moderation = (ROOT / "moderation-live.js").read_text(encoding="utf-8")
        self.assertIn('id="moderationAppealUserPanel"', self.html)
        self.assertIn('id="moderationAppealManagerPanel"', self.html)
        self.assertIn('/api/v1/support/moderation/appeals/', moderation)
        self.assertIn('/review/', moderation)
        self.assertIn('eligible_tickets', moderation)
        self.assertIn('moderation-appeal-review-form', moderation)

    def test_live_messaging_uses_protected_backend_endpoints(self):
        messaging = (ROOT / "messaging-live.js").read_text(encoding="utf-8")
        auth = (ROOT / "auth-live.js").read_text(encoding="utf-8")
        self.assertIn("/api/v1/messaging/conversations/", messaging)
        self.assertIn("/api/v1/messaging/community/groups/create/", messaging)
        self.assertIn("/api/v1/messaging/community/invitations/mine/", messaging)
        self.assertIn("/api/v1/auth/token/", auth)
        self.assertIn("/api/v1/accounts/register/", auth)
        self.assertIn("Authorization:", messaging)

    def test_live_user_picker_uses_authenticated_search_without_manual_ids(self):
        messaging = (ROOT / "messaging-live.js").read_text(encoding="utf-8")
        self.assertIn("/api/v1/messaging/users/search/?q=", messaging)
        self.assertIn("privateUserSearchResults", self.html)
        self.assertIn("inviteUserSearchResults", self.html)
        self.assertIn("transferUserSearchResults", self.html)
        self.assertNotIn('placeholder="شناسه عمومی کاربر"', self.html)
        self.assertIn("ابتدا یک کاربر را از نتایج جست‌وجو انتخاب کن", messaging)

    def test_group_management_is_role_aware_and_can_cancel_pending_invitations(self):
        messaging = (ROOT / "messaging-live.js").read_text(encoding="utf-8")
        self.assertIn('activeConversation.group?.is_owner', messaging)
        self.assertIn('/community/groups/"+activeId+"/invitations/', messaging)
        self.assertIn('/community/invitations/"+item.public_id+"/cancel/', messaging)
        self.assertIn('id="liveGroupInvitations"', self.html)
        self.assertIn('id="liveGroupRequestsHeading"', self.html)

    def test_community_directory_loads_groups_and_supports_membership(self):
        messaging = (ROOT / "messaging-live.js").read_text(encoding="utf-8")
        self.assertIn('id="communityGroupDirectory"', self.html)
        self.assertIn('id="refreshCommunityGroups"', self.html)
        self.assertIn('/api/v1/messaging/community/groups/', messaging)
        self.assertIn('group.is_member', messaging)
        self.assertIn('/join/', messaging)
        self.assertIn("درخواست عضویت برای بررسی مالک ارسال شد", messaging)

    def test_professional_profile_fields_are_connected_to_live_account_api(self):
        app = (ROOT / "app.js").read_text(encoding="utf-8")
        self.assertIn('name="headline"', self.html)
        self.assertIn('name="bio"', self.html)
        self.assertIn('name="skills"', self.html)
        self.assertIn('name="profile_visibility"', self.html)
        self.assertIn('form.elements.headline.value=u.headline||""', app)
        self.assertIn('form.elements.profile_visibility.value=u.profile_visibility||"public"', app)
        self.assertIn('/api/v1/accounts/me/', app)

    def test_live_profile_connections_use_authenticated_api(self):
        app = (ROOT / "app.js").read_text(encoding="utf-8")
        self.assertIn('id="profileConnectionSearchForm"', self.html)
        self.assertIn('id="profileConnectionSearchResults"', self.html)
        self.assertIn('/api/v1/accounts/connections/', app)
        self.assertIn('/api/v1/messaging/users/search/?q=', app)
        self.assertIn('/respond/', app)
        self.assertIn('live-connection-remove', app)
        self.assertIn('if(!DEMO_MODE && ((connect && connect.dataset.userId)', app)

    def test_buttons_declare_explicit_types(self):
        untyped = re.findall(r"<button\b(?![^>]*\btype\s*=)[^>]*>", self.html, re.IGNORECASE)
        self.assertEqual([], untyped, f"Buttons without explicit type: {untyped}")

    def test_modular_frontend_registry_is_loaded_before_app(self):
        registry = ROOT / "module-registry.js"
        self.assertTrue(registry.is_file())
        self.assertLess(self.html.index("./module-registry.js"), self.html.index("./app.js"))
        source = registry.read_text(encoding="utf-8")
        for contract in ("register", "getPageTitles", "canAccess", "mountRoute", "setContext", "setFeatureFlag", "syncNavigation"):
            self.assertIn(contract, source)
        self.assertIn('data-module-nav="primary"', self.html)
        self.assertIn('data-module-nav="secondary"', self.html)
        self.assertNotIn('data-route="extensions-page"', self.html)

    def test_extensions_are_registered_as_a_frontend_module(self):
        self.assertLess(self.html.index('data-page="extensions-page"'), self.html.index("</main>"))
        extensions = (ROOT / "extensions-live.js").read_text(encoding="utf-8")
        self.assertIn('id:"extensions"', extensions)
        self.assertIn('nav:{group:"primary",label:"مرکز افزونه‌ها"}', extensions)
        self.assertIn('window.IdeafarinModules?.register', extensions)

    def test_system_event_monitor_is_manager_only_and_live(self):
        events = (ROOT / "notifications-ops-live.js").read_text(encoding="utf-8")
        self.assertIn("/api/v1/events/", events)
        self.assertIn("ideafarin:route-changed", events)
        self.assertIn("sessionStorage.getItem(\"ideafarin_access\")", events)
        self.assertIn("window.IDEAFARIN_DEMO_MODE !== false", events)
        notifications_page = self.html.index('data-page="notifications-page"')
        events_page = self.html.index('data-page="events-page"')
        monitor = self.html.index('id="notificationOpsPanel"')
        saved_page = self.html.index('<section class="page-view" data-page="saved-page"')
        self.assertLess(events_page, notifications_page)
        self.assertLess(notifications_page, monitor)
        self.assertLess(monitor, saved_page)
        self.assertIn("payload محرمانه", self.html)
        self.assertIn('class="notification-ops-stats"', self.html)
        self.assertIn("اعلان‌ها", self.html)

    def test_css_braces_are_balanced(self):
        self.assertEqual(self.css.count("{"), self.css.count("}"))


if __name__ == "__main__":
    unittest.main()
