from pathlib import Path
import json
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
APP = ROOT / "app"


class NextReactSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        cls.next_config = (ROOT / "next.config.js").read_text(encoding="utf-8")
        cls.app_source = (SRC / "App.js").read_text(encoding="utf-8")
        cls.workspace_pages = (SRC / "pages" / "WorkspacePages.js").read_text(encoding="utf-8")
        cls.messenger_page = (SRC / "pages" / "MessengerPage.js").read_text(encoding="utf-8")
        cls.dashboard_page = (SRC / "pages" / "DashboardPage.js").read_text(encoding="utf-8")
        cls.ideas_page = (SRC / "pages" / "IdeasPage.js").read_text(encoding="utf-8")
        cls.api_client = (SRC / "services" / "api.js").read_text(encoding="utf-8")
        cls.styles = (SRC / "styles.css").read_text(encoding="utf-8")
        cls.layout = (APP / "layout.js").read_text(encoding="utf-8")
        cls.bridge = (APP / "legacy-app.js").read_text(encoding="utf-8")
        cls.header = (SRC / "components" / "Header.js").read_text(encoding="utf-8")
        cls.page = (APP / "[[...slug]]" / "page.js").read_text(encoding="utf-8")

    def test_next_is_the_only_frontend_build_runtime(self):
        self.assertIn("next", self.package["dependencies"])
        self.assertEqual("next dev --hostname 0.0.0.0", self.package["scripts"]["dev"])
        self.assertEqual("next build", self.package["scripts"]["build"])
        self.assertNotIn("vite", self.package["dependencies"])
        self.assertNotIn("vite", self.package.get("devDependencies", {}))




    def test_styles_use_supported_flex_end_alignment(self):
        self.assertNotIn("align-items:end", self.styles)
        self.assertIn("align-items:flex-end", self.styles)


    def test_unavailable_actions_are_disabled_instead_of_appearing_operational(self):
        self.assertIn('title="تماس صوتی پس از اتصال سرویس تماس فعال می‌شود" disabled', self.messenger_page)
        self.assertIn('title="تماس تصویری پس از اتصال سرویس تماس فعال می‌شود" disabled', self.messenger_page)
        self.assertIn('title="جست‌وجوی پیام‌ها هنوز پیاده‌سازی نشده است" disabled', self.messenger_page)
        self.assertIn('ضبط پیام صوتی', self.messenger_page)
        self.assertIn('title="ضبط پیام صوتی', self.messenger_page)
        self.assertIn('disabled title="ضبط پیام صوتی', self.messenger_page)
        self.assertIn('<Mic size={17}/>', self.messenger_page)
        self.assertIn('ذخیره محصول پس از اتصال حساب کاربری فعال می‌شود', self.workspace_pages)
        self.assertIn('گزارش محصول پس از اتصال سرویس پشتیبانی فعال می‌شود', self.workspace_pages)


    def test_next_config_uses_app_router_only_route_suffixes(self):
        self.assertIn('pageExtensions: ["page.js", "layout.js"]', self.next_config)

    def test_react_dependencies_are_declared(self):
        self.assertIn("react", self.package["dependencies"])
        self.assertIn("react-dom", self.package["dependencies"])
        self.assertIn("react-router-dom", self.package["dependencies"])

    def test_src_uses_javascript_for_react_source(self):
        source_files = [p for p in SRC.rglob("*") if p.is_file()]
        invalid = [p.relative_to(SRC).as_posix() for p in source_files
                   if p.suffix.lower() in {".jsx", ".ts", ".tsx"}]
        self.assertEqual([], invalid, f"Unexpected source extensions: {invalid}")
        self.assertTrue((SRC / "App.js").is_file())
        self.assertFalse((SRC / "App.jsx").exists())

    def test_next_app_router_entrypoints_are_javascript(self):
        self.assertTrue((APP / "layout.js").is_file())
        self.assertTrue((APP / "legacy-app.js").is_file())
        self.assertTrue((APP / "[[...slug]]" / "page.js").is_file())
        self.assertNotIn("layout.tsx", [p.name for p in APP.iterdir()])
        self.assertIn('dir="rtl"', self.layout)
        self.assertIn('lang="fa"', self.layout)

    def test_legacy_react_screens_are_mounted_after_hydration(self):
        self.assertIn('"use client"', self.bridge)
        self.assertIn('import App from "../src/App.js"', self.bridge)
        self.assertIn("BrowserRouter", self.bridge)
        self.assertIn("useEffect", self.bridge)
        self.assertIn("return <LegacyApp />", self.page)

    def test_application_routes_and_shared_shell_exist(self):
        for route in ['"/home"', '"/ideas"', '"/messages"', '"/market"', '"/investment"']:
            self.assertIn(route, self.app_source)
        self.assertIn("import Sidebar from './components/Sidebar.js'", self.app_source)
        self.assertIn("import Header from './components/Header.js'", self.app_source)
        self.assertIn("from './pages/WorkspacePages.js'", self.app_source)
        self.assertIn("app-footer", self.app_source)
        self.assertIn("import DashboardPage from './pages/DashboardPage.js'", self.app_source)
        self.assertIn("element={<DashboardPage/>}", self.app_source)
        self.assertIn("import IdeasPage from './pages/IdeasPage.js';", self.app_source)
        self.assertIn('element={<IdeasPage/>}', self.app_source)
        self.assertIn("ideas-hero", self.ideas_page)
        self.assertIn("ideas-discover", self.ideas_page)
        self.assertIn("پیش‌نویس فقط در همین صفحه", self.ideas_page)
        self.assertTrue((SRC / "pages" / "IdeasPage.js").is_file())
        self.assertIn("dashboard-hero", self.dashboard_page)
        self.assertIn("dashboard-journey-grid", self.dashboard_page)
        self.assertIn("dashboard-activity-panel", self.dashboard_page)
        self.assertTrue((SRC / "pages" / "DashboardPage.js").is_file())
        self.assertIn("export function MarketplacePage()", self.workspace_pages)
        self.assertIn("import { MessengerPage } from './pages/MessengerPage.js'", self.app_source)
        self.assertIn("export function MessengerPage()", self.messenger_page)
        self.assertTrue((SRC / "components" / "Sidebar.js").is_file())
        self.assertTrue((SRC / "components" / "Header.js").is_file())
        self.assertTrue((SRC / "config" / "navigation.js").is_file())

    def test_settings_profile_link_uses_client_side_navigation(self):
        settings = (SRC / "pages" / "SettingsPage.js").read_text(encoding="utf-8")
        self.assertIn('import { NavLink } from "react-router-dom";', settings)
        self.assertIn('className="settings-outline-button" to="/profile"', settings)
        self.assertNotIn('href="/profile"', settings)

    def test_messenger_source_has_no_literal_escaped_newlines(self):
        self.assertNotIn("\\n", self.messenger_page)

    def test_private_chat_does_not_seed_fake_conversations(self):
        start = self.messenger_page.find("export function MessengerPage()")
        self.assertGreaterEqual(start, 0)
        chat = self.messenger_page[start:]
        self.assertNotIn("data-conversation-id", chat)
        self.assertNotIn("نمونه گفت‌وگو", chat)
        self.assertIn("const demoConversations = [];", self.messenger_page)
        self.assertIn("useState(null)", chat)

    def test_global_styles_are_balanced_and_rtl_ready(self):
        self.assertEqual(self.styles.count("{"), self.styles.count("}"))
        self.assertIn('dir="rtl"', self.layout)
        self.assertIn("@media", self.styles)

    def test_no_typescript_or_vite_tooling_remains_in_package(self):
        self.assertNotIn("typescript", self.package.get("devDependencies", {}))
        self.assertFalse((ROOT / "tsconfig.json").exists())
        self.assertFalse((ROOT / "vite.config.js").exists())
        self.assertFalse((ROOT / "vite.config.ts").exists())

    def test_api_client_is_configurable_and_defines_no_product_endpoints(self):
        self.assertIn("createApiClient", self.api_client)
        self.assertIn("NEXT_PUBLIC_API_BASE_URL", self.api_client)
        self.assertIn("API_NOT_CONFIGURED", self.api_client)
        self.assertNotIn('"/users"', self.api_client)
        self.assertNotIn('"/messages"', self.api_client)

    def test_dashboard_does_not_claim_fake_member_metrics(self):
        self.assertIn('label: "ایده‌های دنبال‌شده"', self.dashboard_page)
        self.assertIn('پس از اتصال حساب', self.dashboard_page)
        self.assertIn('هنوز فعالیتی برای نمایش وجود ندارد', self.dashboard_page)
        self.assertNotIn('عدد ساختگی', self.dashboard_page)


    def test_trust_page_is_routed_and_has_responsive_verification_content(self):
        trust_page = (SRC / "pages" / "TrustPage.js").read_text(encoding="utf-8")
        self.assertIn("TrustPage from './pages/TrustPage.js'", self.app_source)
        self.assertIn('<Route path="/trust" element={<TrustPage/>}/>', self.app_source)
        self.assertIn('<NavLink to="/trust">اعتبار و نمادها</NavLink>', self.app_source)
        self.assertIn("trust-hero", trust_page)
        self.assertIn("trust-status", trust_page)
        self.assertIn("trust-verification", trust_page)
        self.assertIn("trust-grid", self.styles)
        self.assertIn("@media(max-width:650px)", self.styles)
        self.assertIn("هنوز نماد تأییدشده‌ای ثبت نشده", trust_page)
        self.assertNotIn("نماد اعتماد الکترونیکی", trust_page)

    def test_messenger_distinguishes_empty_inbox_from_no_search_results(self):
        self.assertIn("هنوز گفت‌وگویی ندارید", self.messenger_page)
        self.assertIn("گفت‌وگوهای مجاز پس از عضویت و دریافت دسترسی", self.messenger_page)
        self.assertIn("گفتگویی پیدا نشد", self.messenger_page)

    def test_mobile_messenger_fits_above_fixed_scrollable_navigation(self):
        mobile_start = self.styles.index("/* Mobile refinement: messenger")
        mobile_styles = self.styles[mobile_start:]
        self.assertIn("height:max(320px,calc(100dvh - 196px))", mobile_styles)
        self.assertIn(".mobile-bottom-nav{position:fixed", self.styles)
        self.assertIn("overflow-x:auto", self.styles)
        mobile_nav_start = self.styles.index(".mobile-bottom-nav{position:fixed")
        mobile_nav_end = self.styles.index("}", mobile_nav_start)
        self.assertIn("safe-area-inset-bottom", self.styles[mobile_nav_start:mobile_nav_end + 1])

    def test_mobile_settings_controls_remain_readable_and_keyboard_accessible(self):
        self.assertIn(".settings-row{align-items:flex-start;flex-wrap:wrap", self.styles)
        self.assertIn(".settings-row-copy small{max-width:none;overflow-wrap:anywhere}", self.styles)
        self.assertIn(".settings-tabs button{min-width:0;min-height:42px", self.styles)
        self.assertIn(".settings-tabs button:focus-visible", self.styles)
        self.assertIn(".mobile-bottom-link:focus-visible", self.styles)

    def test_mobile_ideas_market_and_workspace_layouts_stay_compact_and_scrollable(self):
        self.assertIn(".ideas-category-row{scroll-snap-type:x proximity;overscroll-behavior-x:contain}", self.styles)
        self.assertIn(".market-active-categories{display:flex;gap:7px;overflow-x:auto", self.styles)
        self.assertIn(".market-product-grid{grid-template-columns:repeat(2,minmax(0,1fr))", self.styles)
        self.assertIn(".workspace-overview-grid{grid-template-columns:repeat(2,minmax(0,1fr))", self.styles)
        self.assertIn(".workspace-project-toolbar>div{flex-wrap:nowrap;overflow-x:auto", self.styles)
        self.assertIn(".workspace-task-panel label input{margin-top:4px;flex:none}", self.styles)

    def test_community_experts_and_events_mobile_layouts(self):
        self.assertIn(".community-topic-filters{display:flex;gap:7px;overflow-x:auto", self.styles)
        self.assertIn(".community-composer{width:100%;max-height:88dvh;overflow:auto", self.styles)
        self.assertIn(".experts-filter-grid,.events-filter-grid{grid-template-columns:1fr 1fr", self.styles)
        self.assertIn(".experts-filter-bottom>button,.events-filter-action>button{width:100%;min-height:41px", self.styles)
        self.assertIn(".experts-category-grid,.events-type-grid{grid-template-columns:repeat(2,minmax(0,1fr))", self.styles)
        self.assertIn(".community-empty,.experts-empty,.events-empty{border-radius:14px", self.styles)

    def test_tablet_shell_keeps_sidebar_navigation_visible(self):
        tablet_start = self.styles.index("/* Tablet shell: keep primary navigation visible")
        tablet_styles = self.styles[tablet_start:]
        self.assertIn("@media(min-width:561px) and (max-width:800px)", tablet_styles)
        self.assertIn(".sidebar{position:sticky;right:auto;top:0;width:auto;height:100dvh", tablet_styles)
        self.assertIn(".app-shell{grid-template-columns:208px minmax(0,1fr)", tablet_styles)
        self.assertIn("@media(min-width:561px){", tablet_styles)
        self.assertIn(".mobile-bottom-nav{display:none!important}", tablet_styles)
        self.assertIn(":where(a,button,input,select,textarea,[tabindex]):focus-visible", tablet_styles)

    def test_team_page_uses_an_imported_chart_icon(self):
        team_page = (SRC / "pages" / "TeamPage.js").read_text(encoding="utf-8")
        self.assertIn("BarChart3", team_page.split("from \"lucide-react\"")[0])
        self.assertIn("<BarChart3 size={18}/>", team_page)
        self.assertNotIn("<ChartNoAxesCombined", team_page)

    def test_community_ideas_and_market_filters_are_accessible(self):
        community = (SRC / "pages" / "CommunityPage.js").read_text(encoding="utf-8")
        ideas = (SRC / "pages" / "IdeasPage.js").read_text(encoding="utf-8")
        market = (SRC / "pages" / "MarketLandingPage.js").read_text(encoding="utf-8")
        self.assertIn('aria-pressed={activeTab==="discussions"}', community)
        self.assertIn("aria-pressed={topic===x}", community)
        self.assertIn("aria-pressed={category===x}", ideas)
        self.assertIn("aria-pressed={category===name}", market)
        self.assertIn(".community-tabs button:focus-visible", self.styles)
        self.assertIn(".ideas-category-row button:focus-visible", self.styles)
        self.assertIn(".market-category-card:focus-visible", self.styles)

    def test_workspace_filters_and_task_disclosure_are_accessible(self):
        workspace = (SRC / "pages" / "WorkspaceLandingPage.js").read_text(encoding="utf-8")
        self.assertIn("aria-pressed={tab===s}", workspace)
        self.assertIn("aria-expanded={expanded===p.title}", workspace)
        self.assertIn('aria-label="پاک کردن جست‌وجوی پروژه‌ها"', workspace)
        self.assertIn(".workspace-project-toolbar>div button:focus-visible", self.styles)
        self.assertIn(".workspace-expand-button:focus-visible", self.styles)

    def test_expert_and_event_category_selection_is_accessible(self):
        experts = (SRC / "pages" / "ExpertsPage.js").read_text(encoding="utf-8")
        events = (SRC / "pages" / "EventsPage.js").read_text(encoding="utf-8")
        self.assertIn("aria-pressed={category===name}", experts)
        self.assertIn("aria-pressed={type===name}", events)
        self.assertIn(".experts-category-grid button:focus-visible", self.styles)
        self.assertIn(".events-type-grid button:focus-visible", self.styles)

    def test_settings_controls_expose_accessible_state(self):
        settings = (SRC / "pages" / "SettingsPage.js").read_text(encoding="utf-8")
        self.assertIn("aria-pressed={tab===id}", settings)
        self.assertIn('aria-label="تأیید دومرحله‌ای (نمایشی)"', settings)
        self.assertIn('aria-label="هشدار ورود جدید (نمایشی)"', settings)
        self.assertIn("aria-label={title}", settings)
        self.assertIn(".settings-tabs button:focus-visible", self.styles)

    def test_settings_buttons_are_explicit_and_feedback_is_announced(self):
        settings = (SRC / "pages" / "SettingsPage.js").read_text(encoding="utf-8")
        self.assertNotIn("<button className", settings)
        self.assertIn('<button type="button"', settings)
        self.assertIn('className="settings-feedback" role="status" aria-live="polite"', settings)
        self.assertIn('aria-pressed={tab===id}', settings)

    def test_notification_items_support_keyboard_interaction(self):
        notifications = (SRC / "pages" / "NotificationsPage.js").read_text(encoding="utf-8")
        self.assertIn('role="button" tabIndex={0}', notifications)
        self.assertIn("aria-pressed={filter===id}", notifications)
        self.assertIn('aria-label={"خواندن اعلان: "+item.title}', notifications)
        self.assertIn('e.key==="Enter"||e.key===" "', notifications)
        self.assertIn(".notification-item:focus-visible{outline:2px solid", self.styles)

    def test_notification_preferences_are_persisted_locally(self):
        settings = (SRC / "pages" / "SettingsPage.js").read_text(encoding="utf-8")
        self.assertIn('localStorage.getItem("ideafarin-notification-preferences")', settings)
        self.assertIn('localStorage.setItem("ideafarin-notification-preferences"', settings)
        self.assertIn("ترجیحات اعلان‌ها روی همین دستگاه ذخیره شده‌اند", settings)
        self.assertNotIn("تنظیمات این بخش هنوز به سامانهٔ ارسال اعلان متصل نیستند", settings)
        self.assertIn("useEffect", settings)

    def test_profile_draft_can_be_saved_and_restored_on_device(self):
        profile = (SRC / "pages" / "ProfilePage.js").read_text(encoding="utf-8")
        self.assertIn('localStorage.setItem("ideafarin-profile-draft"', profile)
        self.assertIn('localStorage.getItem("ideafarin-profile-draft")', profile)
        self.assertIn('localStorage.removeItem("ideafarin-profile-draft")', profile)
        self.assertIn("ذخیره روی این دستگاه", profile)
        self.assertIn("بازیابی پیش‌نویس ذخیره‌شده", profile)
        self.assertIn("فقط روی همین دستگاه", profile)
        self.assertIn("فقط با انتخاب «ذخیره روی این دستگاه» نگهداری می‌شود", profile)
        self.assertNotIn("با بارگذاری مجدد صفحه از بین می‌رود", profile)

    def test_generic_section_cards_do_not_claim_unavailable_features_are_operational(self):
        app = (SRC / "App.js").read_text(encoding="utf-8")
        generic = app[app.index("function GenericPage"):app.index("function App()")]
        self.assertNotIn("useState", generic)
        self.assertIn("نمای معرفی؛ نیازمند اتصال سرویس", generic)
        self.assertNotIn("قابل استفاده از پنل یکپارچه", generic)

    def test_messenger_empty_state_and_controls_are_accessible(self):
        messenger = (SRC / "pages" / "MessengerPage.js").read_text(encoding="utf-8")
        self.assertIn('aria-label="جست‌وجو در گفتگوها"', messenger)
        self.assertIn('aria-pressed={filter===x}', messenger)
        self.assertIn('role="status" aria-live="polite"', messenger)
        self.assertIn('aria-label="بازگشت به فهرست گفتگوها"', messenger)
        self.assertIn("x.name.toLocaleLowerCase('fa').includes(query.trim().toLocaleLowerCase('fa'))", messenger)
        self.assertIn("(active.messages||[]).map(msg=>", messenger)
        self.assertIn("هیچ نام یا گروه ساختگی نمایش داده نمی‌شود", messenger)

    def test_ideas_community_and_experts_empty_states_and_controls_are_accessible(self):
        ideas = (SRC / "pages" / "IdeasPage.js").read_text(encoding="utf-8")
        community = (SRC / "pages" / "CommunityPage.js").read_text(encoding="utf-8")
        experts = (SRC / "pages" / "ExpertsPage.js").read_text(encoding="utf-8")
        self.assertIn("disabled><option>تازه‌ترین", ideas)
        self.assertIn('role="status" aria-live="polite"', ideas)
        self.assertIn('aria-label="جست‌وجو در گفت‌وگوهای جامعه"', community)
        self.assertIn('role="status" aria-live="polite"', community)
        self.assertIn("const topicIcons=[Lightbulb,BriefcaseBusiness,GraduationCap,HeartHandshake]", community)
        self.assertIn('aria-label="عبارت جست‌وجوی متخصص یا خدمت"', experts)
        self.assertIn('aria-label="محدوده مکانی"', experts)
        self.assertIn('role="status" aria-live="polite"', experts)

    def test_store_manager_tabs_and_local_previews_are_accessible_and_honest(self):
        stores = self.workspace_pages[self.workspace_pages.index("export function MyStoresPage"):self.workspace_pages.index("export function InvestmentPage")]
        self.assertIn("aria-pressed={activeTab===tab}", stores)
        self.assertIn('role="status"', stores)
        self.assertIn("فقط پیش‌نمایش محلی؛ دعوت ارسال نشده", stores)
        self.assertIn("هنوز در فروشگاه یا سرور ثبت نشده", stores)
        self.assertIn('aria-label="عنوان محصول برای پیش‌نویس محلی"', stores)
        self.assertIn('aria-label="ایمیل عضو برای پیش‌نمایش دعوت"', stores)
        self.assertIn('required value={ownerTarget}', stores)

    def test_store_draft_rejects_invalid_public_slug_and_announces_feedback(self):
        stores = self.workspace_pages[self.workspace_pages.index("export function MyStoresPage"):self.workspace_pages.index("export function InvestmentPage")]
        self.assertIn("const normalizedSlug=storeSlug.trim().toLowerCase()", stores)
        self.assertIn("/^[a-z0-9]+(?:-[a-z0-9]+)*$/", stores)
        self.assertIn("شناسه باید فقط شامل حروف انگلیسی کوچک", stores)
        self.assertIn('role="status" aria-live="polite"', stores)
        self.assertIn('placeholder="ایمیل عضو"', stores)

    def test_product_detail_tabs_show_distinct_truthful_empty_states(self):
        product = self.workspace_pages[self.workspace_pages.index("export function ProductComparisonPage"):self.workspace_pages.index("export function MyStoresPage")]
        self.assertIn("const tabDetails", product)
        self.assertIn("aria-pressed={tab===x}", product)
        self.assertIn('aria-live="polite"', product)
        self.assertIn("مشخصات فنی هنوز ثبت نشده است", product)
        self.assertIn("هنوز نظری از خریداران ثبت نشده است", product)
        self.assertIn("پرسشی برای این محصول ثبت نشده است", product)

    def test_marketplace_does_not_present_sample_products_as_live_listings(self):
        market = (SRC / "pages" / "MarketLandingPage.js").read_text(encoding="utf-8")
        self.assertIn("const products = [];", market)
        self.assertIn("هنوز محصول تأییدشده‌ای منتشر نشده است", market)
        self.assertIn("محصول تأییدشده‌ای برای نمایش ثبت نشده است", market)
        self.assertNotIn("هدفون بی‌سیم", market)
        self.assertNotIn("چراغ رومیزی مدرن", market)
        self.assertNotIn("نمونه کارت محصول برای نمایش چیدمان بازار", market)

    def test_market_sort_is_disabled_until_real_products_exist(self):
        market = (SRC / "pages" / "MarketLandingPage.js").read_text(encoding="utf-8")
        self.assertNotIn('const [sort, setSort]', market)
        self.assertIn('select value="پیشنهادی" disabled', market)
        self.assertIn('مرتب‌سازی پس از انتشار محصولات واقعی فعال می‌شود', market)

    def test_market_saved_item_control_has_defined_local_state(self):
        market = (SRC / "pages" / "MarketLandingPage.js").read_text(encoding="utf-8")
        self.assertIn("const [saved, setSaved] = useState([]);", market)
        self.assertIn("const toggleSaved = (title) =>", market)
        self.assertIn("setSaved(current => current.includes(title)", market)
        self.assertIn("toggleSaved(product.title)", market)

    def test_notifications_filters_and_empty_state_announce_changes_accessibly(self):
        notifications = (SRC / "pages" / "NotificationsPage.js").read_text(encoding="utf-8")
        self.assertIn('aria-label="فیلتر اعلان‌ها"', notifications)
        self.assertIn('aria-pressed={filter===id}', notifications)
        self.assertIn('aria-live="polite" aria-atomic="true"', notifications)
        self.assertIn('role="status" aria-live="polite"', notifications)
        self.assertIn("اعلان‌های این نسخه از سرویس واقعی دریافت نمی‌شوند", notifications)
        self.assertIn("const [items,setItems]=useState([])", notifications)

    def test_learning_and_saved_have_dedicated_honest_empty_states(self):
        app = self.app_source
        learning = (SRC / "pages" / "LearningPage.js").read_text(encoding="utf-8")
        saved = (SRC / "pages" / "SavedPage.js").read_text(encoding="utf-8")
        self.assertIn("LearningPage", app)
        self.assertIn("path=\"/learning\"", app)
        self.assertIn("SavedPage", app)
        self.assertIn("path=\"/saved\"", app)
        self.assertIn("هنوز محتوای آموزشی منتشر نشده است", learning)
        self.assertIn("دوره یا مدرس ساختگی نمایش داده نمی‌شود", learning)
        self.assertIn("هنوز موردی برای نمایش وجود ندارد", saved)
        self.assertIn("ذخیره‌سازی و همگام‌سازی موارد با حساب کاربری هنوز فعال نشده است", saved)

    def test_legacy_javascript_has_valid_syntax(self):
        result = subprocess.run(
            ["node", "--check", str(ROOT / "app.js")],
            capture_output=True, text=True
        )
        self.assertEqual(0, result.returncode, result.stderr)




    def test_workspace_does_not_show_fabricated_projects_or_metrics(self):
        workspace = (SRC / "pages" / "WorkspaceLandingPage.js").read_text(encoding="utf-8")
        self.assertIn("const demoProjects=[];", workspace)
        self.assertNotIn("سامانهٔ مدیریت دانش", workspace)
        self.assertNotIn("پلتفرم خدمات محلی", workspace)
        self.assertIn("پروژهٔ ثبت‌شده‌ای نیست", workspace)
        self.assertIn("وظیفهٔ ثبت‌شده‌ای نیست", workspace)
        self.assertIn('role="status" aria-live="polite"', workspace)
        self.assertIn("فقط پروژه‌های واقعی و در دسترس حساب شما", workspace)

    def test_dashboard_and_workspace_sources_have_no_known_build_syntax_regressions(self):
        self.assertNotIn("index + ۱", self.dashboard_page)
        workspace = (SRC / "pages" / "WorkspacePages.js").read_text(encoding="utf-8")
        self.assertNotIn("\\n\\nexport function", workspace)


    def test_header_shortcuts_navigate_and_global_search_is_honestly_disabled(self):
        self.assertIn('to="/notifications"', self.header)
        self.assertIn('to="/profile"', self.header)
        self.assertIn('aria-label="رفتن به اعلان‌ها"', self.header)
        self.assertIn('aria-label="رفتن به پروفایل"', self.header)
        self.assertIn('disabled placeholder="جست‌وجوی سراسری به‌زودی فعال می‌شود"', self.header)
        self.assertNotIn("useState", self.header)


    def test_responsive_pages_keep_small_text_readable(self):
        self.assertIn("font-size: max(11px, 1em)", self.styles)
        self.assertIn("font-size: max(12px, 1em)", self.styles)
        self.assertIn(".page-content :where(button, input, select, textarea)", self.styles)
        self.assertIn("min-height: 40px", self.styles)


if __name__ == "__main__":
    unittest.main()


    def test_events_filters_are_not_claimed_to_filter_unloaded_data(self):
        events = (SRC / "pages" / "EventsPage.js").read_text(encoding="utf-8")
        self.assertIn("تا اتصال سرویس رویدادها، نتیجه‌ای فیلتر یا دریافت نمی‌شود", events)
        self.assertNotIn("فیلترها تا زمان اتصال سرویس، فقط در همین صفحه اعمال می‌شوند", events)
        self.assertIn('aria-live="polite" aria-atomic="true">۰ رویداد</span>', events)
        self.assertIn('className="events-empty" role="status" aria-live="polite"', events)


    def test_notification_items_expose_selected_state_accessibly(self):
        self.assertIn('aria-pressed={selected===item.id}', (SRC / "pages" / "NotificationsPage.js").read_text(encoding="utf-8"))


    def test_community_composer_is_exposed_as_an_accessible_dialog(self):
        community = (SRC / "pages" / "CommunityPage.js").read_text(encoding="utf-8")
        self.assertIn('role="dialog" aria-modal="true" aria-labelledby="community-composer-title"', community)
        self.assertIn('id="community-composer-title"', community)

    def test_new_chat_notice_is_exposed_as_an_accessible_dialog(self):
        messenger = (SRC / "pages" / "MessengerPage.js").read_text(encoding="utf-8")
        self.assertIn('role="dialog" aria-modal="true" aria-labelledby="messenger-new-chat-title"', messenger)
        self.assertIn('aria-label="بستن پنجره گفت‌وگوی جدید"', messenger)

    def test_expert_result_count_is_announced_accessibly(self):
        experts = (SRC / "pages" / "ExpertsPage.js").read_text(encoding="utf-8")
        self.assertIn('aria-live="polite" aria-atomic="true">۰ نتیجه</span>', experts)


    def test_team_search_announces_empty_state_and_result_count(self):
        team = (SRC / "pages" / "TeamPage.js").read_text(encoding="utf-8")
        self.assertIn('aria-live="polite" aria-atomic="true">۰ عضو</span>', team)
        self.assertIn('className="team-empty" role="status" aria-live="polite"', team)
        self.assertIn('className="team-notice" role="status" aria-live="polite"', team)
        self.assertIn('aria-label="پاک‌کردن فیلترهای هم‌تیمی"', team)

    def test_saved_items_empty_state_is_announced_accessibly(self):
        saved = (SRC / "pages" / "SavedPage.js").read_text(encoding="utf-8")
        self.assertIn('className="dedicated-empty" role="status" aria-live="polite"', saved)


    def test_event_filter_controls_have_explicit_button_semantics_and_feedback(self):
        events = (SRC / "pages" / "EventsPage.js").read_text(encoding="utf-8")
        self.assertIn('<button type="button" onClick={reset}>', events)
        self.assertIn('className={type===name?"selected":""} aria-pressed={type===name}', events)
        self.assertIn('className="events-notice" role="status" aria-live="polite"', events)
