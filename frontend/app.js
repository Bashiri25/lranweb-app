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