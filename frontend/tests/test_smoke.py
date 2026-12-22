from pathlib import Path
import json
import unittest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"


class CreateReactAppSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        cls.app = (SRC / "App.js").read_text(encoding="utf-8")
        cls.styles = (SRC / "styles.css").read_text(encoding="utf-8")
        cls.index = (SRC / "index.js").read_text(encoding="utf-8")
        cls.html = (ROOT / "public" / "index.html").read_text(encoding="utf-8")

    def test_create_react_app_scripts_and_dependencies(self):
        self.assertEqual("react-scripts start", self.package["scripts"]["start"])
        self.assertEqual("react-scripts build", self.package["scripts"]["build"])
        self.assertEqual("react-scripts test", self.package["scripts"]["test"])
        for dependency in ("react", "react-dom", "react-router-dom", "react-scripts", "ajv", "ajv-keywords"):
            self.assertIn(dependency, self.package["dependencies"])

    def test_react_entrypoint_mounts_router_and_application(self):
        self.assertIn('createRoot', self.index)
        self.assertIn('BrowserRouter', self.index)
        self.assertIn("import App from './App.js'", self.index)
        self.assertIn('id="root"', self.html)
        self.assertIn('lang="fa"', self.html)
        self.assertIn('dir="rtl"', self.html)

    def test_core_routes_and_shared_shell_are_present(self):
        for route in ("/home", "/ideas", "/market", "/investment", "/messages", "/profile", "/settings", "/community", "/experts", "/events", "/learning", "/saved", "/trust"):
            self.assertIn(route, self.app)
        self.assertIn("Sidebar", self.app)
        self.assertIn("Header", self.app)
        self.assertIn("app-footer", self.app)
        self.assertIn("tasks:[", self.app)
        self.assertIn("documents:[", self.app)

    def test_workspace_tasks_and_documents_have_dedicated_responsive_screens(self):
        pages = (SRC / "pages" / "TasksDocumentsPage.js").read_text(encoding="utf-8")
        self.assertIn("export function TasksPage()", pages)
        self.assertIn("export function DocumentsPage()", pages)
        self.assertIn('role="status" aria-live="polite"', pages)
        self.assertIn("work-detail-summary", self.styles)
        self.assertIn("@media(max-width:520px)", self.styles)
        self.assertIn("TasksPage", self.app)
        self.assertIn("DocumentsPage", self.app)

    def test_workspace_tasks_and_documents_are_reachable_from_navigation(self):
        navigation = (SRC / "config" / "navigation.js").read_text(encoding="utf-8")
        self.assertIn("['tasks','وظایف پروژه',ClipboardList]", navigation)
        self.assertIn("['documents','اسناد و فایل‌ها',FileText]", navigation)
        self.assertIn('path={"/"+id}', self.app)
        workspace = (SRC / "pages" / "WorkspaceLandingPage.js").read_text(encoding="utf-8")
        self.assertIn('to="/tasks"', workspace)
        self.assertIn('to="/documents"', workspace)

    def test_source_uses_javascript_not_typescript_or_jsx_files(self):
        files = [path for path in SRC.rglob("*") if path.is_file()]
        invalid = [path.relative_to(SRC).as_posix() for path in files if path.suffix.lower() in {".jsx", ".ts", ".tsx"}]
        self.assertEqual([], invalid)
        self.assertTrue((SRC / "App.js").is_file())
        self.assertTrue((SRC / "pages" / "WorkspacePages.js").is_file())

    def test_legacy_next_runtime_files_are_not_required(self):
        self.assertFalse((ROOT / "next.config.js").exists())
        self.assertFalse((ROOT / "tsconfig.json").exists())
        self.assertFalse((ROOT / "app" / "layout.js").exists())
        self.assertFalse((ROOT / "app" / "legacy-app.js").exists())

    def test_styles_are_balanced_rtl_and_responsive(self):
        self.assertEqual(self.styles.count("{"), self.styles.count("}"))
        self.assertIn("@media", self.styles)
        self.assertIn(".mobile-bottom-nav", self.styles)
        self.assertIn(".sidebar", self.styles)
        self.assertIn("focus-visible", self.styles)

    def test_responsive_filter_and_landscape_layouts_are_defined(self):
        self.assertIn("@media(max-width:800px)", self.styles)
        self.assertIn("@media(max-width:560px) and (orientation:landscape)", self.styles)
        self.assertIn(".events-filter-grid,.experts-filter-grid{grid-template-columns:repeat(2,minmax(0,1fr))}", self.styles)
        self.assertIn(".market-showcase-actions{align-items:stretch;flex-direction:column}", self.styles)
        self.assertIn(".messenger-shell{height:max(260px,calc(100dvh - 150px))}", self.styles)

    def test_responsive_safety_rules_cover_tablet_and_narrow_phones(self):
        self.assertIn("@media(max-width:800px)", self.styles)
        self.assertIn("@media(max-width:420px)", self.styles)
        self.assertIn("@media(max-width:340px)", self.styles)
        self.assertIn("overflow-x:hidden", self.styles)
        self.assertIn("max-height:calc(100dvh - 24px)", self.styles)
        self.assertIn("messenger-shell{height:max(320px,calc(100dvh - 184px))}", self.styles)

    def test_mobile_navigation_has_primary_destinations_and_all_sections_sheet(self):
        sidebar = (SRC / "components" / "Sidebar.js").read_text(encoding="utf-8")
        self.assertIn('aria-label="پیمایش صفحات"', sidebar)
        self.assertIn('aria-label="همه بخش‌ها"', sidebar)
        self.assertIn('mobile-more-grid', sidebar)
        self.assertIn('aria-expanded={moreOpen}', sidebar)
        self.assertIn('mobile-bottom-nav', self.styles)
        self.assertIn('grid-template-columns:repeat(6,minmax(0,1fr))', self.styles)
        self.assertIn(".top-actions .search{display:none}", self.styles)

    def test_api_configuration_uses_create_react_app_environment_prefix(self):
        api = (SRC / "services" / "api.js").read_text(encoding="utf-8")
        self.assertIn("REACT_APP_API_BASE_URL", api)
        self.assertNotIn("NEXT_PUBLIC_API_BASE_URL", api)

    def test_idea_and_marketplace_pages_use_truthful_empty_states(self):
        ideas = (SRC / "pages" / "IdeasPage.js").read_text(encoding="utf-8")
        market = (SRC / "pages" / "MarketLandingPage.js").read_text(encoding="utf-8")
        self.assertIn("پیش‌نویس", ideas)
        self.assertIn("const products = [];", market)
        self.assertIn("محصول تأییدشده‌ای برای نمایش ثبت نشده است", market)
        self.assertIn("بازار یکپارچهٔ خلق ایده", market)

    def test_investment_page_explains_small_and_large_investment_risks(self):
        workspace = (SRC / "pages" / "WorkspacePages.js").read_text(encoding="utf-8")
        self.assertIn("سرمایه‌گذاری خرد", workspace)
        self.assertIn("سرمایه‌گذاری کلان", workspace)
        self.assertIn("احتمال زیان", workspace)

    def test_community_composer_is_an_accessible_dialog(self):
        community = (SRC / "pages" / "CommunityPage.js").read_text(encoding="utf-8")
        self.assertIn('role="dialog" aria-modal="true"', community)
        self.assertIn('aria-labelledby="community-composer-title"', community)

    def test_messenger_has_accessible_empty_state_and_no_fake_conversations(self):
        messenger = (SRC / "pages" / "MessengerPage.js").read_text(encoding="utf-8")
        self.assertIn('role="status" aria-live="polite"', messenger)
        self.assertIn("const demoConversations = [];", messenger)
        self.assertNotIn("نمونه گفت‌وگو", messenger)


if __name__ == "__main__":
    unittest.main()
