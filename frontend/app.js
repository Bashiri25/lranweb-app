(() => {
  const API_BASE = (window.IDEAFARIN_API_BASE || "http://localhost:8000").replace(/\/$/, "");
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  const toast = (message) => {
    const node = $("#toast");
    node.textContent = message;
    node.classList.add("show");
    clearTimeout(toast.timer);
    toast.timer = setTimeout(() => node.classList.remove("show"), 2600);
  };

  const today = new Intl.DateTimeFormat("fa-IR", { weekday: "long", day: "numeric", month: "long" }).format(new Date());
  $("#todayLabel").textContent = today;

  // Navigation drawer on small screens.
  $("#menuToggle").addEventListener("click", () => $("#sidebar").classList.toggle("open"));
  $$(".side-nav a").forEach(link => link.addEventListener("click", () => $("#sidebar").classList.remove("open")));

  // Login uses the session-aware JWT endpoint already exposed by the Django API.
  const modal = $("#loginModal");
  const openLogin = () => { modal.hidden = false; $("input[name=username]", modal).focus(); };
  const closeLogin = () => { modal.hidden = true; };
  $("#loginButton").addEventListener("click", () => {
    if (sessionStorage.getItem("ideafarin_access")) logout();
    else openLogin();
  });
  $("#profileButton").addEventListener("click", () => {
    if (sessionStorage.getItem("ideafarin_access")) toast("حساب شما در این مرورگر فعال است.");
    else openLogin();
  });
  $("#closeLogin").addEventListener("click", closeLogin);
  modal.addEventListener("click", event => { if (event.target === modal) closeLogin(); });
  document.addEventListener("keydown", event => { if (event.key === "Escape") closeLogin(); });

  const setLoggedIn = (username) => {
    $("#profileName").textContent = username || "کاربر ایده‌آفرین";
    $("#profileStatus").textContent = "حساب فعال";
    $("#loginButton").textContent = "خروج از حساب";
  };
  const logout = async () => {
      const refresh = sessionStorage.getItem("ideafarin_refresh");
      try {
        await fetch(API_BASE + "/api/v1/accounts/logout/", {
          method: "POST",
          headers: { "Content-Type": "application/json", "Authorization": "Bearer " + sessionStorage.getItem("ideafarin_access") },
          body: JSON.stringify({ refresh })
        });
      } catch (_) {}
      sessionStorage.removeItem("ideafarin_access");
      sessionStorage.removeItem("ideafarin_refresh");
      $("#profileName").textContent = "مهمان ایده‌آفرین";
      $("#profileStatus").textContent = "برای شروع وارد شو";
      $("#loginButton").textContent = "ورود / عضویت";
      toast("از حساب خارج شدی.");
  };
  if (sessionStorage.getItem("ideafarin_access")) setLoggedIn("کاربر ایده‌آفرین");

  $("#loginForm").addEventListener("submit", async event => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const message = $("#loginMessage");
    const button = $("button[type=submit]", event.currentTarget);
    message.textContent = "در حال بررسی اطلاعات...";
    button.disabled = true;
    try {
      const response = await fetch(API_BASE + "/api/v1/auth/token/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: form.get("username"), password: form.get("password") })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "نام کاربری یا رمز عبور صحیح نیست.");
      sessionStorage.setItem("ideafarin_access", data.access);
      sessionStorage.setItem("ideafarin_refresh", data.refresh);
      setLoggedIn(form.get("username"));
      message.textContent = "";
      closeLogin();
      toast("با موفقیت وارد شدی.");
      event.currentTarget.reset();
    } catch (error) {
      message.textContent = error.message || "ارتباط با سرور برقرار نشد.";
    } finally {
      button.disabled = false;
    }
  });

  // Search highlights visible cards and scrolls to the first match.
  $("#globalSearch").addEventListener("keydown", event => {
    if (event.key !== "Enter") return;
    const query = event.currentTarget.value.trim().toLocaleLowerCase("fa");
    if (!query) return;
    const cards = $$(".idea-card, .expert-card, .product-card");
    const match = cards.find(card => card.textContent.toLocaleLowerCase("fa").includes(query));
    if (match) {
      match.scrollIntoView({ behavior: "smooth", block: "center" });
      match.classList.add("search-hit");
      setTimeout(() => match.classList.remove("search-hit"), 1600);
    } else toast("موردی در محتوای نمایشی پیدا نشد.");
  });

  // Idea category filters.
  $("#ideaFilters").addEventListener("click", event => {
    const button = event.target.closest("[data-filter]");
    if (!button) return;
    $$(".filter-pill").forEach(item => item.classList.toggle("selected", item === button));
    const filter = button.dataset.filter;
    $$(".idea-card").forEach(card => { card.hidden = filter !== "all" && card.dataset.category !== filter; });
  });
  $("#ideaSort").addEventListener("change", () => toast("مرتب‌سازی روی داده‌های نمایشی اعمال شد."));

  // Small interactions for bookmarks and product actions.
  document.addEventListener("click", event => {
    const bookmark = event.target.closest(".bookmark");
    if (bookmark) {
      bookmark.classList.toggle("saved");
      bookmark.textContent = bookmark.classList.contains("saved") ? "♥" : "♡";
      toast(bookmark.classList.contains("saved") ? "به ذخیره‌شده‌ها اضافه شد." : "از ذخیره‌شده‌ها حذف شد.");
    }
    const cart = event.target.closest(".add-cart");
    if (cart) toast("این بخش پس از اتصال بازار واقعی فعال می‌شود.");
  });

  // Load public API collections when available; the clearly-labelled demo view remains as fallback.
  async function checkApi() {
    const access = sessionStorage.getItem("ideafarin_access");
    const headers = access ? { Authorization: "Bearer " + access } : {};
    const endpoints = ["/api/v1/ideas/", "/api/v1/experts/profiles/", "/api/v1/marketplace/products/"];
    const results = await Promise.all(endpoints.map(async endpoint => {
      try {
        const response = await fetch(API_BASE + endpoint, { headers });
        if (!response.ok) return { endpoint, ok: false };
        const data = await response.json();
        return { endpoint, ok: true, count: Array.isArray(data) ? data.length : (data.results || []).length };
      } catch (_) { return { endpoint, ok: false }; }
    }));
    const available = results.some(item => item.ok);
    document.documentElement.dataset.api = available ? "connected" : "demo";
    if (available) {
      const note = $(".demo-note");
      note.innerHTML = "<span>✓</span> ارتباط با API برقرار شد؛ بخش‌هایی که هنوز به داده زنده متصل نشده‌اند با محتوای نمایشی نمایش داده می‌شوند.";
    }
  }
  checkApi();
})();
  // Page routing: each major area is a real screen with a shared responsive shell.
  const pageTitles = {
    home:"نمای کلی","ideas-page":"فهرست ایده‌ها","idea-detail":"جزئیات ایده",
    "experts-page":"متخصصان","investment-page":"سرمایه‌گذاری","workspace-page":"فضای پروژه‌ها",
    "messages-page":"گپ‌ها","profile-page":"پروفایل من","learning-page":"آموزش",
    "events-page":"رویدادها","saved-page":"ذخیره‌شده‌ها","market-page":"بازار خدمات","community-page":"جامعه و شبکه‌سازی","team-page":"پیدا کردن هم‌تیمی","signup-page":"عضویت","role-page":"انتخاب نقش"
  };
  function navigate(route) {
    if (!pageTitles[route]) route = "home";
    $$(".page-view").forEach(view => view.classList.toggle("active", view.dataset.page === route));
    $$(".side-nav a[data-route], .mobile-dock a[data-route]").forEach(link => link.classList.toggle("active", link.dataset.route === route));
    $("#breadcrumbCurrent").textContent = pageTitles[route];
    $("#sidebar").classList.remove("open");
    window.scrollTo({top:0,behavior:"smooth"});
  }
  document.addEventListener("click", event => {
    const routeLink = event.target.closest("[data-route], [data-route-link]");
    if (routeLink) {
      const route = routeLink.dataset.route || routeLink.dataset.routeLink;
      if (pageTitles[route]) { event.preventDefault(); history.pushState({route}, "", "#"+route); navigate(route); }
    }
    if (event.target.closest("[data-open-detail]")) {
      event.preventDefault(); history.pushState({route:"idea-detail"},"","#idea-detail"); navigate("idea-detail");
    }
    if (event.target.closest("[data-action='primary']")) {
      toast("فرم ثبت این بخش در مرحله اتصال به API تکمیل می‌شود.");
    }
  });
  window.addEventListener("popstate", () => navigate(location.hash.replace("#","") || "home"));
  const initialRoute = location.hash.replace("#","") || "home";
  navigate(pageTitles[initialRoute] ? initialRoute : "home");
  $(".auth-form").forEach(form => form.addEventListener("submit", event => { event.preventDefault(); toast("اتصال ثبت‌نام و تأیید شماره در مرحله بعد انجام می‌شود."); }));
  $(".role-card").forEach(card => card.addEventListener("click", () => { $(".role-card").forEach(item => item.classList.remove("selected")); card.classList.add("selected"); }));
  $(".chat-compose").forEach(form => form.addEventListener("submit", event => {
    event.preventDefault(); const input = $("input",form);
    if(input.value.trim()) { toast("ارسال پیام پس از اتصال سرویس گفتگو فعال می‌شود."); input.value=""; }
  }));
