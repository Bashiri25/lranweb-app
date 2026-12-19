(() => {
  "use strict";
  const API_BASE = (window.IDEAFARIN_API_BASE || "http://localhost:8000").replace(/\/$/, "");
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const toastNode = $("#toast");
  let toastTimer;
  const toast = (message) => {
    if (!toastNode) return;
    toastNode.textContent = message;
    toastNode.classList.add("show");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => toastNode.classList.remove("show"), 2800);
  };

  const pageTitles = {
    home:"نمای کلی","ideas-page":"کشف ایده‌ها","idea-detail":"جزئیات ایده",
    "experts-page":"متخصصان","investment-page":"سرمایه‌گذاری","workspace-page":"فضای پروژه‌ها",
    "messages-page":"گپ‌ها","profile-page":"پروفایل من","learning-page":"مرکز آموزش",
    "events-page":"رویدادها","saved-page":"ذخیره‌شده‌ها","market-page":"بازار خدمات",
    "community-page":"جامعه و شبکه‌سازی","team-page":"پیدا کردن هم‌تیمی",
    "signup-page":"عضویت","role-page":"انتخاب نقش"
  };
  function navigate(route, push = false) {
    if (!pageTitles[route]) route = "home";
    $$(".page-view").forEach(view => view.classList.toggle("active", view.dataset.page === route));
    $$(".side-nav [data-route], .mobile-dock [data-route]").forEach(link => {
      const active = link.dataset.route === route;
      link.classList.toggle("active", active);
      if (active) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    });
    if (route === "saved-page" && typeof renderSavedItems === "function") renderSavedItems();
    const crumb = $("#breadcrumbCurrent");
    if (crumb) crumb.textContent = pageTitles[route];
    $("#sidebar")?.classList.remove("open");
    document.body.classList.remove("menu-open");
    if (push && location.hash !== "#" + route) history.pushState({route}, "", "#" + route);
    window.scrollTo({top:0, behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth"});
  }

  const initial = location.hash.slice(1);
  navigate(pageTitles[initial] ? initial : "home");
  document.addEventListener("click", event => {
    const link = event.target.closest("[data-route], [data-route-link]");
    if (link) {
      const route = link.dataset.route || link.dataset.routeLink;
      if (pageTitles[route]) { event.preventDefault(); navigate(route, true); }
    }
    if (event.target.closest("[data-open-detail]")) {
      event.preventDefault(); navigate("idea-detail", true);
    }
    if (event.target.closest("[data-action='primary']")) {
      toast("این فرم پس از اتصال سرویس مربوطه فعال می‌شود.");
    }
  });
  window.addEventListener("popstate", () => navigate(location.hash.slice(1) || "home"));

  const menuToggle = $("#menuToggle");
  menuToggle?.addEventListener("click", () => {
    const open = $("#sidebar").classList.toggle("open");
    document.body.classList.toggle("menu-open", open);
    menuToggle.setAttribute("aria-expanded", String(open));
  });
  document.addEventListener("click", event => {
    if (document.body.classList.contains("menu-open") &&
        !event.target.closest("#sidebar") && !event.target.closest("#menuToggle")) {
      $("#sidebar").classList.remove("open");
      document.body.classList.remove("menu-open");
      menuToggle?.setAttribute("aria-expanded", "false");
    }
  });

  const modal = $("#loginModal");
  const openLogin = () => { if (modal) { modal.hidden = false; $("input[name=username]", modal)?.focus(); } };
  const closeLogin = () => { if (modal) modal.hidden = true; };
  $("#loginButton")?.addEventListener("click", () => {
    if (sessionStorage.getItem("ideafarin_access")) logout();
    else openLogin();
  });
  $("#profileButton")?.addEventListener("click", () => {
    if (sessionStorage.getItem("ideafarin_access")) navigate("profile-page", true);
    else openLogin();
  });
  $("#closeLogin")?.addEventListener("click", closeLogin);
  modal?.addEventListener("click", event => { if (event.target === modal) closeLogin(); });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape") { closeLogin(); $("#sidebar")?.classList.remove("open"); document.body.classList.remove("menu-open"); }
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
      event.preventDefault(); $("#globalSearch")?.focus();
    }
  });

  function setLoggedIn(username) {
    const name = $("#profileName"), status = $("#profileStatus"), button = $("#loginButton");
    if (name) name.textContent = username || "کاربر";
    if (status) status.textContent = "حساب فعال";
    if (button) button.textContent = "خروج";
  }
  async function logout() {
    const access = sessionStorage.getItem("ideafarin_access");
    const refresh = sessionStorage.getItem("ideafarin_refresh");
    try {
      await fetch(API_BASE + "/api/v1/accounts/logout/", {
        method:"POST", headers:{"Content-Type":"application/json", ...(access ? {Authorization:"Bearer " + access} : {})},
        body:JSON.stringify({refresh})
      });
    } catch (_) { /* local session is still cleared */ }
    sessionStorage.removeItem("ideafarin_access");
    sessionStorage.removeItem("ideafarin_refresh");
    $("#profileName") && ($("#profileName").textContent = "مهمان");
    $("#profileStatus") && ($("#profileStatus").textContent = "برای شروع وارد شو");
    $("#loginButton") && ($("#loginButton").textContent = "ورود");
    toast("از حساب خارج شدی.");
  }
  if (sessionStorage.getItem("ideafarin_access")) setLoggedIn("کاربر");

  $("#loginForm")?.addEventListener("submit", async event => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const message = $("#loginMessage"), button = $("button[type=submit]", event.currentTarget);
    message.textContent = "در حال بررسی اطلاعات...";
    button.disabled = true;
    try {
      const response = await fetch(API_BASE + "/api/v1/auth/token/", {
        method:"POST", headers:{"Content-Type":"application/json"},
        body:JSON.stringify({username:form.get("username"), password:form.get("password")})
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "نام کاربری یا رمز عبور صحیح نیست.");
      sessionStorage.setItem("ideafarin_access", data.access);
      sessionStorage.setItem("ideafarin_refresh", data.refresh);
      setLoggedIn(form.get("username")); message.textContent = ""; closeLogin();
      event.currentTarget.reset(); toast("با موفقیت وارد شدی.");
    } catch (error) { message.textContent = error.message || "ارتباط با سرور برقرار نشد."; }
    finally { button.disabled = false; }
  });

  const search = $("#globalSearch");
  search?.addEventListener("keydown", event => {
    if (event.key !== "Enter") return;
    const query = search.value.trim().toLocaleLowerCase("fa");
    if (!query) return;
    const views = $$(".page-view");
    const match = views.flatMap(view => $$(".idea-card,.expert-card,.product-card,.catalog-card,.feed-post", view)
      .map(card => ({card, view}))).find(item => item.card.textContent.toLocaleLowerCase("fa").includes(query));
    if (match) {
      navigate(match.view.dataset.page, true);
      window.setTimeout(() => { match.card.scrollIntoView({behavior:"smooth",block:"center"}); match.card.classList.add("search-hit"); }, 80);
      window.setTimeout(() => match.card.classList.remove("search-hit"), 1800);
    } else toast("موردی با این عبارت در محتوای فعلی پیدا نشد.");
  });

  $("#ideaFilters")?.addEventListener("click", event => {
    const button = event.target.closest("[data-filter]");
    if (!button) return;
    $$(".filter-pill").forEach(item => item.classList.toggle("selected", item === button));
    $$(".idea-card").forEach(card => { card.hidden = button.dataset.filter !== "all" && card.dataset.category !== button.dataset.filter; });
  });
  $("#ideaSort")?.addEventListener("change", () => toast("مرتب‌سازی پس از اتصال داده‌های واقعی فعال می‌شود."));

  const savedKey = "ideafarin_saved_cards";
  const readSaved = () => { try { return JSON.parse(localStorage.getItem(savedKey) || "[]"); } catch (_) { return []; } };
  const saved = new Set(readSaved());
  $$(".idea-card").forEach((card, index) => {
    const button = $(".bookmark", card);
    if (!button) return;
    const key = card.dataset.savedId || "idea-" + index;
    card.dataset.savedId = key;
    button.classList.toggle("saved", saved.has(key));
    button.textContent = saved.has(key) ? "♥" : "♡";
    button.addEventListener("click", () => {
      if (saved.has(key)) { saved.delete(key); toast("از ذخیره‌شده‌ها حذف شد."); }
      else { saved.add(key); toast("به ذخیره‌شده‌ها اضافه شد."); }
      localStorage.setItem(savedKey, JSON.stringify([...saved]));
      button.classList.toggle("saved", saved.has(key));
      button.textContent = saved.has(key) ? "♥" : "♡";
      renderSavedItems();
    });
  });
  $(".feed-compose").forEach(compose => {
    const input = $("input", compose), publish = $("button", compose);
    publish?.addEventListener("click", () => {
      const value = input?.value.trim();
      if (!value) { toast("متن مطلب را بنویس."); input?.focus(); return; }
      const post = document.createElement("article");
      post.className = "panel-card feed-post";
      const author = document.createElement("div"); author.className = "feed-author";
      author.innerHTML = '<span class="avatar avatar-purple">ش</span><div><b>شما</b><small>همین الان · پیش‌نویس محلی</small></div>';
      const body = document.createElement("p"); body.textContent = value;
      const note = document.createElement("small"); note.className = "local-draft-note"; note.textContent = "این مطلب فقط در همین نمایش محلی است و هنوز به سرور ارسال نشده.";
      post.append(author, body, note);
      compose.after(post); input.value = "";
      toast("پیش‌نمایش مطلب اضافه شد؛ برای انتشار واقعی باید API وصل شود.");
    });
  });
  $(".feed-actions button").forEach(button => button.addEventListener("click", () => {
    if (button.textContent.includes("پسند")) {
      const liked = button.dataset.liked === "true";
      button.dataset.liked = String(!liked);
      const count = Number((button.textContent.match(/[۰-۹0-9]+/) || ["0"])[0].replace(/[۰-۹]/g, d => "۰۱۲۳۴۵۶۷۸۹".indexOf(d)));
      button.textContent = (liked ? "♡ " : "♥ ") + new Intl.NumberFormat("fa-IR").format(Math.max(0, count + (liked ? -1 : 1))) + " پسند";
    } else toast("این تعامل پس از اتصال جامعه به سرور ثبت می‌شود.");
  }));
  $$(".role-card").forEach(card => card.addEventListener("click", () => {
    card.classList.toggle("selected");
    card.setAttribute("aria-pressed", String(card.classList.contains("selected")));
  }));
  $(".role-continue")?.addEventListener("click", () => {
    const selected = $$(".role-card.selected").map(card => $("b", card)?.textContent);
    if (!selected.length) { toast("حداقل یک نقش را انتخاب کن."); return; }
    sessionStorage.setItem("ideafarin_roles", JSON.stringify(selected));
    navigate("home", true); toast("انتخاب نقش‌ها در همین مرورگر ذخیره شد.");
  });
  $$(".auth-form").forEach(form => form.addEventListener("submit", event => {
    event.preventDefault(); toast("فرم آماده است؛ اتصال ثبت‌نام و کد تأیید باید در بک‌اند تکمیل شود.");
  }));
  $(".chat-compose").forEach(form => form.addEventListener("submit", event => {
    event.preventDefault();
    const input = $("input", form), messages = $(".chat-messages", form.closest(".chat-window"));
    const value = input?.value.trim();
    if (!value) return;
    if (messages) {
      const bubble = document.createElement("div"); bubble.className = "bubble outgoing local-message";
      const body = document.createElement("span"); body.textContent = value;
      const meta = document.createElement("small"); meta.textContent = "پیش‌نمایش محلی · ارسال‌نشده";
      bubble.append(body, meta); messages.append(bubble); messages.scrollTop = messages.scrollHeight;
    }
    input.value = "";
    toast("پیام فقط به‌صورت پیش‌نمایش محلی اضافه شد؛ هنوز ارسال نشده است.");
  }));
  $$(".chat-person").forEach(person => person.addEventListener("click", () => {
    $$(".chat-person").forEach(item => item.classList.toggle("active", item === person));
    const title = $("b", person)?.textContent;
    const header = $(".chat-window header b");
    if (header && title) header.textContent = title;
    toast("نمای گفتگو تغییر کرد؛ تاریخچه واقعی از سرور دریافت می‌شود.");
  }));


  // Search and filtering are scoped to the current screen.
  $(".page-view").forEach(view => {
    const input = $(".page-toolbar input[type=search], .page-search input", view);
    if (!input) return;
    input.addEventListener("input", () => {
      const query = input.value.trim().toLocaleLowerCase("fa");
      const cards = $(".catalog-card,.expert-card,.idea-card,.product-card,.chat-person", view);
      cards.forEach(card => { card.hidden = query && !card.textContent.toLocaleLowerCase("fa").includes(query); });
    });
  });

  // Saved ideas persist locally and are rendered on the Saved screen.
  const savedContainer = $("#savedItems"), savedEmpty = $("#savedEmpty");
  function renderSavedItems() {
    if (!savedContainer) return;
    savedContainer.replaceChildren();
    const savedIds = readSaved();
    const allCards = $(".idea-card,.catalog-card[data-saveable='true']");
    let count = 0;
    savedIds.forEach(key => {
      const source = allCards.find((card,index) => (card.dataset.savedId || (card.dataset.savedId = "idea-" + index)) === key);
      if (!source) return;
      const clone = source.cloneNode(true);
      clone.classList.add("saved-copy");
      const bookmark = $(".bookmark", clone);
      if (bookmark) { bookmark.textContent = "♥"; bookmark.classList.add("saved"); bookmark.setAttribute("aria-label","حذف از ذخیره‌شده‌ها"); }
      clone.querySelectorAll("button").forEach(button => {
        if (button.classList.contains("bookmark")) button.addEventListener("click", () => {
          const next = readSaved().filter(item => item !== key);
          localStorage.setItem(savedKey, JSON.stringify(next));
          const original = $("[data-saved-id]").find(card => card.dataset.savedId === key);
          const originalButton = original && $(".bookmark", original);
          if (originalButton) { originalButton.textContent = "♡"; originalButton.classList.remove("saved"); }
          renderSavedItems();
        });
      });
      savedContainer.append(clone); count++;
    });
    if (savedEmpty) savedEmpty.hidden = count > 0;
    savedContainer.hidden = count === 0;
  }
  renderSavedItems();

  const today = $("#todayLabel");
  if (today) today.textContent = new Intl.DateTimeFormat("fa-IR", {weekday:"long", day:"numeric", month:"long"}).format(new Date());
  async function checkApi() {
    const endpoints = ["/api/v1/ideas/", "/api/v1/experts/profiles/"];
    const results = await Promise.all(endpoints.map(async endpoint => {
      try { const response = await fetch(API_BASE + endpoint, {headers: sessionStorage.getItem("ideafarin_access") ? {Authorization:"Bearer " + sessionStorage.getItem("ideafarin_access")} : {} }); return response.ok; }
      catch (_) { return false; }
    }));
    document.documentElement.dataset.api = results.some(Boolean) ? "connected" : "demo";
  }
  checkApi();
})();