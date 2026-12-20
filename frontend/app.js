(() => {
  "use strict";
  const DEMO_MODE = window.IDEAFARIN_DEMO_MODE !== false; // فقط با تنظیم صریح false به API واقعی متصل شو.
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
    "events-page":"رویدادها","extensions-page":"مرکز افزونه‌ها","saved-page":"ذخیره‌شده‌ها","market-page":"بازار خدمات",
    "community-page":"جامعه و شبکه‌سازی","team-page":"پیدا کردن هم‌تیمی","notifications-page":"اعلان‌ها",
    "signup-page":"عضویت","role-page":"انتخاب نقش"
  };
  const demoChatKey="ideafarin_demo_private_chats";
  const demoChatUsers=[{id:"user-negar",name:"نگار محمدی"},{id:"user-ali",name:"علی کاظمی"}];
  const currentDemoUserId="local-owner";
  const readDemoChats=()=>{try{const data=JSON.parse(localStorage.getItem(demoChatKey)||"[]");return Array.isArray(data)?data.filter(chat=>chat&&typeof chat.id==="string"&&Array.isArray(chat.messages)&&(chat.type==="group"?Array.isArray(chat.memberIds)&&chat.memberIds.includes(currentDemoUserId):typeof chat.userId==="string")):[];}catch{return [];}};
  const writeDemoChats=chats=>{try{localStorage.setItem(demoChatKey,JSON.stringify(chats));return true;}catch{toast("ذخیره گفت‌وگو در این مرورگر ممکن نیست.");return false;}};
  let activeDemoChatId=null;
  function renderDemoChats(){
    const list=$("#demoConversationList"),empty=$("#demoChatEmpty"),active=$("#demoChatActive");if(!list||!empty||!active)return;
    const chats=readDemoChats();list.replaceChildren();
    if(!chats.length){const state=document.createElement("div");state.className="chat-empty-state";state.append(communityNode("span","◌"),communityNode("b","هنوز گفت‌وگویی نداری"),communityNode("p","از صفحه جامعه، برای یک نفر گپ خصوصی شروع کن یا یک گروه محلی بساز."));list.append(state);}
    chats.forEach(chat=>{const group=chat.type==="group",user=demoChatUsers.find(item=>item.id===chat.userId);if(!group&&!user)return;const title=group?chat.name:user.name;const button=communityNode("button","","demo-conversation-item");button.type="button";button.dataset.chatId=chat.id;button.append(communityNode("span",group?"گ":user.name.slice(0,1),"avatar avatar-purple"));const details=document.createElement("span");details.append(communityNode("b",title),communityNode("small",chat.messages.at(-1)?.text||(group?"گپ گروهی":"گفت‌وگوی خصوصی")));button.append(details);if(chat.id===activeDemoChatId)button.classList.add("active");list.append(button);});
    const chat=chats.find(item=>item.id===activeDemoChatId);empty.hidden=!!chat;active.hidden=!chat;if(!chat){activeDemoChatId=null;return;}
    const group=chat.type==="group",user=demoChatUsers.find(item=>item.id===chat.userId);$("#demoChatTitle").textContent=group?chat.name:(user?.name||"گفت‌وگو");$("#demoChatSubtitle").textContent=group?"گپ گروهی · "+chat.memberIds.length+" عضو · فقط محلی":"گپ خصوصی · فقط در این مرورگر";
    $("#demoGroupMembersToggle").hidden=!group;$("#demoGroupMembers").hidden=true;if(group)renderDemoGroupMembers(chat);
    const messages=$("#demoChatMessages");messages.replaceChildren();const search=($("#demoChatSearch")?.value||"").trim().toLocaleLowerCase("fa");const pinned=$("#demoChatPinned"),pinnedMessage=chat.messages.find(item=>item.id===chat.pinnedMessageId);pinned.replaceChildren();pinned.hidden=!pinnedMessage;if(pinnedMessage)pinned.append(communityNode("b","پیام سنجاق‌شده"),communityNode("span",pinnedMessage.text));
    chat.messages.filter(message=>!search||message.text.toLocaleLowerCase("fa").includes(search)).forEach(message=>{const bubble=document.createElement("article");bubble.className="demo-chat-bubble"+(message.from==="me"?" mine":"");bubble.dataset.messageId=message.id;if(message.replyTo){const original=chat.messages.find(item=>item.id===message.replyTo);if(original)bubble.append(communityNode("blockquote","پاسخ به: "+original.text.slice(0,100),"demo-chat-reply-preview"));}bubble.append(communityNode("p",message.text));if(message.reaction)bubble.append(communityNode("span",message.reaction,"demo-chat-reaction"));bubble.append(communityNode("small",new Date(message.createdAt).toLocaleString("fa-IR")+(message.editedAt?" · ویرایش‌شده":"")));const controls=document.createElement("div");controls.className="demo-chat-message-actions";const addAction=(label,action)=>{const button=communityNode("button",label);button.type="button";button.dataset.chatAction=action;button.dataset.messageId=message.id;controls.append(button);};addAction("پاسخ","reply");addAction("واکنش","react");addAction(chat.pinnedMessageId===message.id?"برداشتن سنجاق":"سنجاق","pin");if(message.from==="me"){addAction("ویرایش","edit");addAction("حذف","delete");}bubble.append(controls);messages.append(bubble);});
    if(search&&!messages.children.length)messages.append(communityNode("p","پیامی با این عبارت پیدا نشد.","muted"));messages.scrollTop=messages.scrollHeight;
  }
  function renderDemoGroupMembers(chat){const target=$("#demoGroupMemberList");if(!target)return;$("#demoGroupInviteCode").textContent=chat.inviteCode||"—";const requests=$("#demoGroupRequests");requests.replaceChildren();(chat.joinRequests||[]).filter(request=>request.status==="pending").forEach(request=>{const row=document.createElement("div");row.className="demo-group-request-row";row.append(communityNode("span",request.displayName+" · درخواست عضویت"));const approve=communityNode("button","تأیید");approve.type="button";approve.dataset.reviewRequest=request.id;approve.dataset.decision="approve";const reject=communityNode("button","رد");reject.type="button";reject.dataset.reviewRequest=request.id;reject.dataset.decision="reject";row.append(approve,reject);requests.append(row);});if(!(chat.joinRequests||[]).some(request=>request.status==="pending"))requests.append(communityNode("small","درخواست عضویت در انتظار وجود ندارد."));target.replaceChildren();chat.memberIds.forEach(memberId=>{const person=memberId===currentDemoUserId?{name:"شما"}:demoChatUsers.find(item=>item.id===memberId);if(!person)return;const row=document.createElement("div");row.className="demo-group-member-row";row.append(communityNode("span",person.name+(memberId===chat.ownerId?" · مدیر":"")));if(chat.ownerId===currentDemoUserId&&memberId!==currentDemoUserId){const remove=communityNode("button","حذف عضو");remove.type="button";remove.dataset.removeMember=memberId;row.append(remove);}target.append(row);});}
  function navigate(route, push = false) {
    if (!pageTitles[route] && window.IdeafarinModules?.canAccess(route)) pageTitles[route] = window.IdeafarinModules.getPageTitles()[route] || route;
    if (!pageTitles[route]) route = "home";
    if (window.IdeafarinModules?.canAccess(route)) Promise.resolve(window.IdeafarinModules.mountRoute(route)).catch(error => toast("بارگذاری ماژول ناموفق بود: " + error.message));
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
    window.dispatchEvent(new CustomEvent("ideafarin:route-changed", {detail:{route}}));
    window.scrollTo({top:0, behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth"});
  }

  window.addEventListener("ideafarin:module-registered", () => Object.assign(pageTitles, window.IdeafarinModules?.getPageTitles() || {}));
  window.addEventListener("ideafarin:module-context-changed", () => window.IdeafarinModules?.syncNavigation());
  const initial = location.hash.slice(1);
  navigate(pageTitles[initial] ? initial : "home");
  document.addEventListener("click", event => {
    const startChat=event.target.closest(".community-start-chat");
    if(startChat){
      const userId=startChat.dataset.userId,state=readCommunityInteractions();
      if(state["blocked:"+userId]){toast("برای شروع گفتگو ابتدا محدودیت این کاربر را بردار.");return;}
      const chats=readDemoChats();let chat=chats.find(item=>item.type!=="group"&&item.userId===userId);
      if(!chat){chat={id:"chat-"+userId,userId,type:"private",messages:[]};chats.unshift(chat);if(!writeDemoChats(chats))return;}
      activeDemoChatId=chat.id;navigate("messages-page",true);renderDemoChats();return;
    }
    const conversationButton=event.target.closest(".demo-conversation-item");
    if(conversationButton){activeDemoChatId=conversationButton.dataset.chatId;renderDemoChats();return;}
    if(event.target.closest("#demoChatClose")){activeDemoChatId=null;renderDemoChats();return;}
    const link = event.target.closest("[data-route], [data-route-link]");
    if (link) {
      const route = link.dataset.route || link.dataset.routeLink;
      if (pageTitles[route]) { event.preventDefault(); navigate(route, true); }
    }
    if (event.target.closest("[data-open-detail]")) {
      event.preventDefault(); navigate("idea-detail", true);
    }
    const primaryAction = event.target.closest("[data-action='primary']");
    if (primaryAction) {
      const activePage = document.querySelector(".page-view.active");
      const route = activePage?.dataset.page;
      const targets = {
        "experts-page": { selector: ".page-toolbar input", message: "جست‌وجوی متخصصان آماده است." },
        "investment-page": { selector: "#investmentOpportunities", message: "فرصت‌های سرمایه‌گذاری نمایشی را بررسی کن؛ اطلاعات مالی هنوز داده واقعی نیست." },
        "workspace-page": { selector: "#workspaceKanban", message: "تابلوی وظایف فضای کار در دسترس است." },
        "community-page": { selector: ".feed-compose input", message: "می‌توانی متن مطلبت را در کادر انتشار بنویسی؛ انتشار واقعی هنوز فعال نیست." },
        "idea-detail": { selector: ".detail-main", message: "جزئیات ایده را بررسی کن." }
      };
      const target = targets[route];
      const element = target && activePage?.querySelector(target.selector);
      if (element) {
        element.scrollIntoView({ behavior: "smooth", block: "center" });
        if (element.matches("input,textarea,select")) element.focus({ preventScroll: true });
        toast(target.message);
      } else {
        toast("این بخش هنوز به سرویس عملیاتی متصل نشده است.");
      }
    }
  });

  $("#demoGroupForm")?.addEventListener("submit",event=>{event.preventDefault();const name=$("#demoGroupName")?.value.trim();if(!name)return;const selected=$$("input[name=groupMember]:checked").map(input=>input.value);const memberIds=[currentDemoUserId,...new Set(selected)];if(memberIds.length<3){toast("برای ساخت گروه، دست‌کم دو عضو دیگر انتخاب کن.");return;}const chats=readDemoChats(),group={id:"group-"+Date.now(),type:"group",name,ownerId:currentDemoUserId,memberIds,messages:[],inviteCode:Math.random().toString(36).slice(2,10).toUpperCase(),joinRequests:[],createdAt:new Date().toISOString()};chats.unshift(group);if(writeDemoChats(chats)){activeDemoChatId=group.id;event.target.reset();renderDemoChats();toast("گروه محلی ساخته شد؛ فقط اعضای ثبت‌شده آن را می‌بینند.");}});
  $("#demoJoinRequestForm")?.addEventListener("submit",event=>{event.preventDefault();const code=$("#demoInviteCodeInput").value.trim().toUpperCase(),displayName=$("#demoJoinDisplayName").value.trim();if(!code||!displayName)return;const chats=readDemoChats(),group=chats.find(item=>item.type==="group"&&item.inviteCode===code);if(!group){toast("کد دعوت معتبر نیست یا این گروه در این پیش‌نمایش در دسترس نیست.");return;}if(group.memberIds.includes("local-request-"+displayName)){toast("این درخواست قبلاً ثبت شده است.");return;}group.joinRequests=Array.isArray(group.joinRequests)?group.joinRequests:[];if(group.joinRequests.some(item=>item.displayName===displayName&&item.status==="pending")){toast("درخواست شما در انتظار بررسی است.");return;}group.joinRequests.push({id:"request-"+Date.now(),displayName,requesterId:"local-request-"+displayName,status:"pending",createdAt:new Date().toISOString()});if(writeDemoChats(chats)){event.target.reset();toast("درخواست عضویت ثبت شد؛ مدیر گروه باید آن را بررسی کند.");}});
  $("#demoCopyInviteCode")?.addEventListener("click",()=>{const code=$("#demoGroupInviteCode")?.textContent;if(code&&code!=="—"){if(navigator.clipboard?.writeText)navigator.clipboard.writeText(code).then(()=>toast("کد دعوت کپی شد.")).catch(()=>toast("کپی خودکار ممکن نشد؛ کد را دستی بردار."));else toast("کد دعوت را دستی کپی کن.");}});
  $("#demoGroupRequests")?.addEventListener("click",event=>{const button=event.target.closest("[data-review-request]");if(!button||!activeDemoChatId)return;const chats=readDemoChats(),group=chats.find(item=>item.id===activeDemoChatId&&item.type==="group");if(!group||group.ownerId!==currentDemoUserId)return;const request=group.joinRequests?.find(item=>item.id===button.dataset.reviewRequest&&item.status==="pending");if(!request)return;if(button.dataset.decision==="approve"){group.memberIds.push(request.requesterId);request.status="approved";}else request.status="rejected";if(writeDemoChats(chats)){renderDemoChats();$("#demoGroupMembers").hidden=false;toast(button.dataset.decision==="approve"?"درخواست تأیید شد و عضو به گروه اضافه شد.":"درخواست عضویت رد شد.");}});
  $("#demoGroupMembersToggle")?.addEventListener("click",()=>{$("#demoGroupMembers").hidden=!$("#demoGroupMembers").hidden;});
  $("#demoGroupMemberList")?.addEventListener("click",event=>{const button=event.target.closest("[data-remove-member]");if(!button||!activeDemoChatId)return;const chats=readDemoChats(),group=chats.find(item=>item.id===activeDemoChatId&&item.type==="group");if(!group||group.ownerId!==currentDemoUserId)return;group.memberIds=group.memberIds.filter(id=>id!==button.dataset.removeMember);if(writeDemoChats(chats)){renderDemoChats();$("#demoGroupMembers").hidden=false;toast("عضو از گروه محلی حذف شد.");}});
  $("#demoGroupAddForm")?.addEventListener("submit",event=>{event.preventDefault();if(!activeDemoChatId)return;const select=$("#demoGroupAddSelect"),memberId=select.value;if(!memberId)return;const chats=readDemoChats(),group=chats.find(item=>item.id===activeDemoChatId&&item.type==="group");if(!group||group.ownerId!==currentDemoUserId)return;if(group.memberIds.includes(memberId)){toast("این فرد از قبل عضو گروه است.");return;}group.memberIds.push(memberId);if(writeDemoChats(chats)){select.value="";renderDemoChats();$("#demoGroupMembers").hidden=false;toast("عضو به گروه محلی اضافه شد.");}});
  let demoReplyToId=null,demoEditMessageId=null;
  $("#demoChatSearch")?.addEventListener("input",renderDemoChats);
  $("#demoChatMessages")?.addEventListener("click",event=>{
    const button=event.target.closest("[data-chat-action]");if(!button||!activeDemoChatId)return;
    const chats=readDemoChats(),chat=chats.find(item=>item.id===activeDemoChatId);if(!chat)return;
    const message=chat.messages.find(item=>item.id===button.dataset.messageId);if(!message)return;
    const action=button.dataset.chatAction,input=$("#demoChatInput");
    if(action==="reply"){demoReplyToId=message.id;demoEditMessageId=null;input.focus();input.placeholder="در حال پاسخ به: "+message.text.slice(0,45);toast("پاسخ به پیام انتخاب‌شده ثبت می‌شود.");return;}
    if(action==="edit"){
      demoEditMessageId=message.id;demoReplyToId=null;input.value=message.text;input.focus();input.placeholder="متن پیام را ویرایش کن...";return;
    }
    if(action==="delete"){
      if(!confirm("این پیام از پیش‌نمایش محلی حذف شود؟"))return;
      chat.messages=chat.messages.filter(item=>item.id!==message.id);if(chat.pinnedMessageId===message.id)chat.pinnedMessageId=null;
    }else if(action==="pin"){chat.pinnedMessageId=chat.pinnedMessageId===message.id?null:message.id;}
    else if(action==="react"){message.reaction=message.reaction?"":"❤️";}
    if(writeDemoChats(chats))renderDemoChats();
  });
  $("#demoChatForm")?.addEventListener("submit",event=>{
    event.preventDefault();const input=$("#demoChatInput"),textValue=input?.value.trim();if(!textValue||!activeDemoChatId)return;
    const chats=readDemoChats(),chat=chats.find(item=>item.id===activeDemoChatId);if(!chat)return;
    if(demoEditMessageId){
      const target=chat.messages.find(item=>item.id===demoEditMessageId);
      if(!target||target.from!=="me")return;
      target.text=textValue;target.editedAt=new Date().toISOString();demoEditMessageId=null;
    }else{
      chat.messages.push({id:"msg-"+Date.now()+"-"+Math.random().toString(36).slice(2,7),from:"me",text:textValue,createdAt:new Date().toISOString(),replyTo:demoReplyToId});
      demoReplyToId=null;
    }
    if(writeDemoChats(chats)){input.value="";input.placeholder="پیامت را بنویس...";renderDemoChats();toast("تغییر در پیش‌نمایش محلی ذخیره شد؛ برای طرف مقابل ارسال نشده است.");}
  });

  // Community posts are intentionally local-only while the frontend is in demo mode.
  const communityForm = $("#communityPostForm");
  const communityText = $("#communityPostText");
  const communityCount = $("#communityCharCount");
  const communityFeed = $("#communityFeed");
  const communityStorageKey = "ideafarin_demo_community_posts";
  const readCommunityPosts = () => {
    try {
      const value = JSON.parse(localStorage.getItem(communityStorageKey) || "[]");
      return Array.isArray(value) ? value.filter(item => item && typeof item.content === "string" && typeof item.topic === "string") : [];
    } catch { return []; }
  };
  const communityInteractionKey = "ideafarin_demo_community_interactions";
  const communityFilter = $("#communityFilter");
  const communityResultCount = $("#communityResultCount");
  const readCommunityInteractions = () => {
    try {
      const value = JSON.parse(localStorage.getItem(communityInteractionKey) || "{}");
      return value && typeof value === "object" && !Array.isArray(value) ? value : {};
    } catch { return {}; }
  };
  const writeCommunityInteractions = value => {
    try { localStorage.setItem(communityInteractionKey, JSON.stringify(value)); return true; }
    catch { toast("ذخیره‌سازی مرورگر در دسترس نیست."); return false; }
  };
  const communityNode = (tag, value, className) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    node.textContent = value == null ? "" : String(value);
    return node;
  };
  const renderCommunityPosts = () => {
    if (!communityFeed) return;
    communityFeed.replaceChildren();
    const posts = readCommunityPosts();
    posts.forEach((post, index) => {
      const article = document.createElement("article");
      article.className = "panel-card feed-post community-user-post";
      article.dataset.topic = post.topic;
      const head = document.createElement("div"); head.className = "feed-author";
      const identity = document.createElement("div");
      let localProfile={};try{localProfile=JSON.parse(localStorage.getItem("ideafarin_demo_profile")||"{}");}catch{}
      const authorName=localProfile.display_name||"کاربر محلی";
      identity.append(communityNode("b", authorName), communityNode("small", new Date(post.createdAt).toLocaleString("fa-IR")));
      head.append(communityNode("span", authorName.slice(0,1), "avatar avatar-purple"), identity, communityNode("span", "فقط در این مرورگر", "community-local-label"));
      const body = communityNode("p", post.content);
      const topic = communityNode("span", post.topic, "community-topic-tag");
      const actions = document.createElement("div"); actions.className = "feed-actions";
      const postId = "local-" + (post.id || post.createdAt || index);
      article.dataset.communityPostId = postId;
      const like = communityNode("button", "♡ ۰ پسند", "community-like");
      like.type = "button"; like.dataset.postId = postId; like.setAttribute("aria-pressed", "false");
      const commentToggle = communityNode("button", "◌ دیدگاه‌ها", "community-comment-toggle");
      commentToggle.type = "button"; commentToggle.dataset.postId = postId; commentToggle.setAttribute("aria-expanded", "false");
      const share = communityNode("button", "↗ اشتراک‌گذاری", "community-share");
      share.type = "button"; share.dataset.postId = postId;
      const save = communityNode("button", "☆ ذخیره", "community-save");
      save.type = "button"; save.dataset.postId = postId; save.setAttribute("aria-pressed", "false");
      actions.append(like, commentToggle, share, save);
      const comments = document.createElement("div"); comments.className = "community-comments"; comments.dataset.commentsFor = postId; comments.hidden = true;
      const commentList = document.createElement("div"); commentList.className = "community-comment-list";
      const commentForm = document.createElement("form"); commentForm.className = "community-comment-form"; commentForm.dataset.postId = postId;
      const commentInput = document.createElement("input"); commentInput.name = "comment"; commentInput.maxLength = 240; commentInput.required = true; commentInput.placeholder = "دیدگاه خود را بنویس";
      const commentSubmit = communityNode("button", "ثبت دیدگاه نمایشی", "btn btn-outline"); commentSubmit.type = "submit";
      commentForm.append(commentInput, commentSubmit); comments.append(commentList, commentForm);
      article.append(head, body, topic, actions, comments);
      communityFeed.append(article);
    });
    renderCommunityState();
    applyCommunityFilter();
  };
  const demoCommunityUsers=[
    {id:"user-negar",name:"نگار محمدی",role:"طراح محصول",skills:"اعتبارسنجی ایده، تجربه کاربری",city:"تهران",bio:"علاقه‌مند به تبدیل ایده‌های خام به تجربه‌های ساده و کاربردی.",visibility:"public"},
    {id:"user-ali",name:"علی کاظمی",role:"توسعه‌دهنده وب",skills:"JavaScript، توسعه وب",city:"کرج",bio:"روی ساخت محصولات وب و همکاری در تیم‌های کوچک کار می‌کنم.",visibility:"followers"}
  ];
  const renderCommunityDirectory=()=>{
    const root=$("#communityPeopleList");if(!root)return;
    const state=readCommunityInteractions();
    const query=($("#communityPeopleSearch")?.value||"").trim().toLocaleLowerCase("fa");
    root.replaceChildren();
    const visible=demoCommunityUsers.filter(user=>!state["blocked:"+user.id]&&[user.name,user.role,user.skills].some(value=>value.toLocaleLowerCase("fa").includes(query)));
    if(!visible.length){root.append(communityNode("p","فردی با این مشخصات پیدا نشد.","muted"));return;}
    visible.forEach(user=>{
      const card=document.createElement("article");card.className="community-person-card";
      const identity=document.createElement("div");identity.className="community-person-identity";
      identity.append(communityNode("span",user.name.slice(0,1),"avatar avatar-purple"));
      const details=document.createElement("div");details.append(communityNode("b",user.name),communityNode("small",user.role),communityNode("p",user.skills));
      identity.append(details);
      const detailsPanel=document.createElement("div");detailsPanel.className="community-person-details";detailsPanel.hidden=true;
      const isConnected=state["connection:"+user.id]==="connected";
      const canView=user.visibility==="public"||isConnected||Boolean(state["follow:"+user.id]);
      detailsPanel.append(communityNode("p",canView?user.bio:"این بخش از پروفایل فقط برای دنبال‌کنندگان یا ارتباط‌های پذیرفته‌شده قابل مشاهده است.","muted"));
      if(canView){detailsPanel.append(communityNode("small","شهر: "+user.city),communityNode("small","مهارت‌ها: "+user.skills));}
      const actions=document.createElement("div");actions.className="community-user-actions";
      const view=communityNode("button","مشاهده پروفایل","community-profile-view");view.type="button";view.dataset.userId=user.id;view.setAttribute("aria-expanded","false");
      const follow=communityNode("button",state["follow:"+user.id]?"دنبال می‌کنی":"دنبال‌کردن","community-follow");follow.type="button";follow.dataset.userId=user.id;follow.setAttribute("aria-pressed",String(!!state["follow:"+user.id]));
      const connect=communityNode("button",state["connection:"+user.id]==="pending"?"درخواست ارسال شد":isConnected?"متصل هستید":"درخواست ارتباط","community-connect");connect.type="button";connect.dataset.userId=user.id;connect.disabled=state["connection:"+user.id]==="pending"||isConnected||state["blocked:"+user.id];
      const startChat=communityNode("button","شروع گپ خصوصی","community-start-chat");startChat.type="button";startChat.dataset.userId=user.id;
      actions.append(view,follow,connect,startChat);card.append(identity,actions,detailsPanel);root.append(card);
    });
  };
  $("#communityPeopleSearch")?.addEventListener("input",renderCommunityDirectory);
  const renderCommunityState = () => {
    const state = readCommunityInteractions();
    $$(".community-like").forEach(button => {
      const item = state[button.dataset.postId] || {};
      const liked = Boolean(item.liked);
      button.setAttribute("aria-pressed", String(liked));
      const count = button.querySelector("span");
      const base = button.dataset.postId === "sample-1" ? 24 : button.dataset.postId === "sample-2" ? 17 : 0;
      if (count) count.textContent = new Intl.NumberFormat("fa-IR").format(base + (liked ? 1 : 0));
      if (button.firstChild) button.firstChild.textContent = liked ? "♥ " : "♡ ";
    });
    $(".community-follow").forEach(button => {
      const followed = Boolean(state["follow:" + button.dataset.userId]);
      button.setAttribute("aria-pressed", String(followed));
      button.textContent = followed ? "دنبال می‌کنی" : "دنبال‌کردن";
    });
    $(".community-connect").forEach(button=>{
      const status=state["connection:"+button.dataset.userId];
      button.textContent=status==="connected"?"متصل هستید":status==="pending"?"درخواست ارسال شد":status==="rejected"?"ارسال دوباره":"درخواست ارتباط";
      button.disabled=status==="connected"||status==="pending"||state["blocked:"+button.dataset.userId];
    });
    $(".community-block").forEach(button=>{
      const blocked=Boolean(state["blocked:"+button.dataset.userId]);
      button.textContent=blocked?"مسدودشده":"مسدودسازی";
      button.disabled=blocked;
    });
    $$(".community-save").forEach(button => {
      const saved = Boolean(state["save:" + button.dataset.postId]);
      button.setAttribute("aria-pressed", String(saved));
      button.textContent = saved ? "★ ذخیره‌شده" : "☆ ذخیره";
    });
    $$(".community-comments").forEach(panel => {
      const item = state[panel.dataset.commentsFor] || {};
      const list = $(".community-comment-list", panel);
      if (!list) return;
      list.replaceChildren();
      (Array.isArray(item.comments) ? item.comments : []).forEach(comment => {
        const row = communityNode("p", "", "community-comment");
        row.append(communityNode("b", "دیدگاه نمایشی"), communityNode("span", comment));
        list.append(row);
      });
    });
  };
  const applyCommunityFilter = () => {
    if (!communityFeed) return;
    const selected = communityFilter?.value || "all";
    const cards = $$(".community-user-post", communityFeed);
    let visible = 0;
    cards.forEach(card => {
      const show = selected === "all" || card.dataset.topic === selected;
      card.hidden = !show;
      if (show) visible++;
    });
    $$(".feed-post", communityFeed.parentElement).forEach(card => {
      if (card.classList.contains("community-user-post")) return;
      const matches = selected === "all" || card.dataset.topic === selected;
      card.hidden = !matches;
      if (matches) visible++;
    });
    if (communityResultCount) communityResultCount.textContent = new Intl.NumberFormat("fa-IR").format(visible) + " مطلب در این فیلتر";
  };
  communityText?.addEventListener("input", () => {
    if (communityCount) communityCount.textContent = new Intl.NumberFormat("fa-IR").format(communityText.value.length) + " از ۶۰۰";
  });
  communityForm?.addEventListener("submit", event => {
    event.preventDefault();
    const data = new FormData(communityForm);
    const content = String(data.get("content") || "").trim();
    const topic = String(data.get("topic") || "گفت‌وگو");
    if (content.length < 3) { toast("متن مطلب باید دست‌کم ۳ نویسه باشد."); communityText?.focus(); return; }
    const posts = readCommunityPosts();
    posts.unshift({id:"post-"+Date.now().toString(36)+"-"+Math.random().toString(36).slice(2,8),content,topic,createdAt:new Date().toISOString()});
    try {
      localStorage.setItem(communityStorageKey, JSON.stringify(posts.slice(0, 30)));
      communityForm.reset();
      if (communityCount) communityCount.textContent = "۰ از ۶۰۰";
      if (communityFilter) communityFilter.value = "all";
      renderCommunityPosts();
      toast("مطلب در پیش‌نمایش همین مرورگر ذخیره شد.");
    } catch { toast("ذخیره‌سازی مرورگر در دسترس نیست؛ مطلب ذخیره نشد."); }
  });
  communityFilter?.addEventListener("change", applyCommunityFilter);
  document.addEventListener("click", event => {
    const like = event.target.closest(".community-like");
    const follow = event.target.closest(".community-follow");
    const save = event.target.closest(".community-save");
    const unfollow = event.target.closest(".community-unfollow");
    const connect = event.target.closest(".community-connect");
    const block = event.target.closest(".community-block");
    const requestDecision = event.target.closest(".connection-accept, .connection-reject");
    if(!DEMO_MODE && ((connect && connect.dataset.userId) || (requestDecision && requestDecision.dataset.connectionId) || (unfollow && (unfollow.classList.contains("live-connection-cancel") || unfollow.classList.contains("live-connection-remove"))))) return;
    const profileView = event.target.closest(".community-profile-view");
    if(profileView){
      const card=profileView.closest(".community-person-card"),panel=card?.querySelector(".community-person-details");
      if(panel){panel.hidden=!panel.hidden;profileView.setAttribute("aria-expanded",String(!panel.hidden));profileView.textContent=panel.hidden?"مشاهده پروفایل":"بستن پروفایل";}
      return;
    }
    const unblock = event.target.closest(".community-unblock");
    if(unblock){
      const state=readCommunityInteractions(),id=unblock.dataset.userId;
      state["blocked:"+id]=false;
      if(state["connection:"+id]==="blocked")state["connection:"+id]="none";
      if(writeCommunityInteractions(state)){loadProfile();renderCommunityState();renderCommunityDirectory();toast("مسدودیت کاربر برداشته شد.");}
      return;
    }
    if(connect || block || requestDecision){
      const state=readCommunityInteractions();
      const id=(connect||block||requestDecision).dataset.userId;
      if(connect){
        if(state["blocked:"+id]){toast("ابتدا باید این کاربر را از فهرست مسدودشده‌ها خارج کنی.");return;}
        state["connection:"+id]="pending";
        toast("درخواست ارتباط در پیش‌نمایش ثبت شد.");
      }else if(block){
        state["blocked:"+id]=true;state["connection:"+id]="blocked";state["follow:"+id]=false;
        toast("کاربر در فهرست مسدودشده‌های محلی قرار گرفت.");
      }else{
        state["incoming:"+id]=false;
        state["connection:"+id]=requestDecision.dataset.decision==="accept"?"connected":"rejected";
        toast(requestDecision.dataset.decision==="accept"?"درخواست ارتباط پذیرفته شد.":"درخواست ارتباط رد شد.");
      }
      if(writeCommunityInteractions(state)){renderCommunityState();loadProfile();renderCommunityDirectory();}
      return;
    }
    if (unfollow) {
      const state=readCommunityInteractions();
      state["follow:"+unfollow.dataset.userId]=false;
      if(writeCommunityInteractions(state)){loadProfile();renderCommunityState();toast("دنبال‌کردن لغو شد.");}
      return;
    }
    if (like || follow || save) {
      const state = readCommunityInteractions();
      if (like) {
        const id = like.dataset.postId;
        state[id] = state[id] || {liked:false,comments:[]};
        state[id].liked = !state[id].liked;
      } else if (follow) {
        const key = "follow:" + follow.dataset.userId;
        state[key] = !state[key];
      } else {
        const key = "save:" + save.dataset.postId;
        state[key] = !state[key];
      }
      if (writeCommunityInteractions(state)) {
        renderCommunityState();
        renderCommunityDirectory();
        if (save) toast(state["save:" + save.dataset.postId] ? "مطلب در ذخیره‌شده‌های محلی قرار گرفت." : "مطلب از ذخیره‌شده‌های محلی برداشته شد.");
        if (follow || save) loadProfile();
      }
      return;
    }
    const toggle = event.target.closest(".community-comment-toggle");
    if (toggle) {
      const panel = document.querySelector('[data-comments-for="' + toggle.dataset.postId + '"]');
      if (panel) {
        panel.hidden = !panel.hidden;
        toggle.setAttribute("aria-expanded", String(!panel.hidden));
      }
      return;
    }
    const share = event.target.closest(".community-share");
    if (share) {
      const card = share.closest(".feed-post");
      const value = card?.querySelector(":scope > p")?.textContent || "";
      if (navigator.clipboard?.writeText) navigator.clipboard.writeText(value).then(() => toast("متن مطلب کپی شد.")).catch(() => toast("امکان کپی خودکار وجود ندارد."));
      else toast("قابلیت کپی در این مرورگر در دسترس نیست.");
    }
  });
  document.addEventListener("submit", event => {
    const form = event.target.closest(".community-comment-form");
    if (!form) return;
    event.preventDefault();
    const input = form.elements.comment;
    const comment = String(input.value || "").trim();
    if (comment.length < 2) { toast("دیدگاه خیلی کوتاه است."); input.focus(); return; }
    const state = readCommunityInteractions(), id = form.dataset.postId;
    state[id] = state[id] || {liked:false,comments:[]};
    state[id].comments = Array.isArray(state[id].comments) ? state[id].comments : [];
    state[id].comments.push(comment);
    if (writeCommunityInteractions(state)) {
      input.value = "";
      renderCommunityState();
      toast("دیدگاه فقط در پیش‌نمایش همین مرورگر ثبت شد.");
    }
  });
  renderCommunityPosts();
  renderCommunityDirectory();
  renderDemoChats();

  const menuToggle = $("#menuToggle");
  const sidebar = $("#sidebar");
  const closeMenu = () => {
    sidebar?.classList.remove("open");
    document.body.classList.remove("menu-open");
    menuToggle?.setAttribute("aria-expanded", "false");
    menuToggle?.setAttribute("aria-label", "باز کردن منو");
  };
  const toggleMenu = () => {
    const open = !sidebar?.classList.contains("open");
    sidebar?.classList.toggle("open", open);
    document.body.classList.toggle("menu-open", open);
    menuToggle?.setAttribute("aria-expanded", String(open));
    menuToggle?.setAttribute("aria-label", open ? "بستن منو" : "باز کردن منو");
  };
  menuToggle?.addEventListener("click", toggleMenu);
  sidebar?.querySelectorAll(".side-nav [data-route], .brand[data-route]").forEach(link => {
    link.addEventListener("click", closeMenu);
  });
  document.addEventListener("click", event => {
    if (document.body.classList.contains("menu-open") &&
        !event.target.closest("#sidebar") && !event.target.closest("#menuToggle")) closeMenu();
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape") closeMenu();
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
    // خروج در حالت پیش‌نمایش فقط نشست محلی را پاک می‌کند.
    sessionStorage.removeItem("ideafarin_access");
    sessionStorage.removeItem("ideafarin_refresh");
    sessionStorage.removeItem("ideafarin_demo_user");
    $("#profileName") && ($("#profileName").textContent = "مهمان");
    $("#profileStatus") && ($("#profileStatus").textContent = "برای شروع وارد شو");
    $("#loginButton") && ($("#loginButton").textContent = "ورود");
    toast("از حساب خارج شدی.");
    window.location.reload();
  }
  if (sessionStorage.getItem("ideafarin_access")) setLoggedIn("کاربر");

  $("#loginForm")?.addEventListener("submit", event => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const username = String(form.get("username") || "").trim();
    const password = String(form.get("password") || "");
    const message = $("#loginMessage");
    if (username.length < 3 || !password) {
      message.textContent = "برای پیش‌نمایش، نام کاربری و رمز عبور را وارد کن.";
      return;
    }
    sessionStorage.setItem("ideafarin_access", "local-demo-session");
    sessionStorage.setItem("ideafarin_demo_user", username);
    setLoggedIn(username); message.textContent = ""; closeLogin();
    event.currentTarget.reset(); toast("ورود نمایشی انجام شد؛ اطلاعات فقط در همین مرورگر است.");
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
  $$(".feed-compose").forEach(compose => {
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
  $$(".feed-actions button").forEach(button => button.addEventListener("click", () => {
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
  $$(".chat-compose").forEach(form => form.addEventListener("submit", event => {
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
  $$(".page-view").forEach(view => {
    const input = $(".page-toolbar input[type=search], .page-search input", view);
    if (!input) return;
    input.addEventListener("input", () => {
      const query = input.value.trim().toLocaleLowerCase("fa");
      const cards = $$( ".catalog-card,.expert-card,.idea-card,.product-card,.chat-person", view );
      cards.forEach(card => { card.hidden = query && !card.textContent.toLocaleLowerCase("fa").includes(query); });
    });
  });

  // Saved ideas persist locally and are rendered on the Saved screen.
  const savedContainer = $("#savedItems"), savedEmpty = $("#savedEmpty");
  function renderSavedItems() {
    if (!savedContainer) return;
    savedContainer.replaceChildren();
    const savedIds = readSaved();
    const allCards = $$( ".idea-card,.catalog-card[data-saveable='true']" );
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
          const original = $$("[data-saved-id]").find(card => card.dataset.savedId === key);
          const originalButton = original && $(".bookmark", original);
          if (originalButton) { originalButton.textContent = "♡"; originalButton.classList.remove("saved"); }
          renderSavedItems();
        });
      });
      savedContainer.append(clone); count++;
    });
    // Community posts saved in this browser are included in the same collection.
    let communityState = {};
    try { communityState = JSON.parse(localStorage.getItem("ideafarin_demo_community_interactions") || "{}"); } catch {}
    Object.keys(communityState).filter(key => key.startsWith("save:") && communityState[key]).forEach(key => {
      const postId = key.slice(5);
      let source = null;
      if (postId.startsWith("local-")) {
        source = document.querySelector('.community-user-post[data-community-post-id="' + postId + '"]') || null;
      } else {
        source = document.querySelector('.feed-post [data-post-id="' + postId + '"]')?.closest(".feed-post") || null;
      }
      if (!source) return;
      const clone = source.cloneNode(true);
      clone.classList.add("saved-copy", "saved-community-post");
      clone.querySelectorAll(".community-comments,.community-comment-form").forEach(node => node.remove());
      clone.querySelectorAll(".community-save").forEach(button => {
        button.textContent = "حذف از ذخیره‌ها";
        button.setAttribute("aria-pressed", "true");
        button.addEventListener("click", () => {
          const state = (() => { try { return JSON.parse(localStorage.getItem("ideafarin_demo_community_interactions") || "{}"); } catch { return {}; } })();
          state["save:" + postId] = false;
          try { localStorage.setItem("ideafarin_demo_community_interactions", JSON.stringify(state)); } catch {}
          renderSavedItems();
        });
      });
      savedContainer.append(clone); count++;
    });
    if (savedEmpty) savedEmpty.hidden = count > 0;
    savedContainer.hidden = count === 0;
  }
  renderSavedItems();



  $("#closeOrderCreate")?.addEventListener("click",()=>{ $("#orderCreateModal").hidden=true; });
  $("#orderCreateModal")?.addEventListener("click",e=>{if(e.target.id==="orderCreateModal")e.target.hidden=true;});
  $("#orderCreateForm")?.addEventListener("submit",async e=>{e.preventDefault();if(!orderProduct)return;const f=e.currentTarget,d=new FormData(f),btn=$("button[type=submit]",f);btn.disabled=true;$("#orderCreateMessage").textContent="در حال ایجاد سفارش...";try{const order=await apiRequest("/api/v1/marketplace/orders/",{method:"POST",body:JSON.stringify({items:[{product_id:orderProduct.public_id,quantity:Number(d.get("quantity"))}],shipping_name:d.get("shipping_name"),shipping_phone:d.get("shipping_phone"),shipping_address:d.get("shipping_address"),shipping_postal_code:d.get("shipping_postal_code")})});$("#orderCreateMessage").textContent="سفارش با موفقیت ایجاد شد. شناسه: "+order.public_id+" · پرداخت هنوز از طریق درگاه فعال نیست.";toast("سفارش ایجاد شد.");}catch(error){$("#orderCreateMessage").textContent=error.message;}finally{btn.disabled=false;}});
  // Live idea discovery, details, bookmarking and draft publishing.
  let activeIdeaId = null;
  let activeIdeaFilter = "all";
  const ideaList = $("#liveIdeas");
  const ideaModal = $("#ideaCreateModal");
  $("#openIdeaCreate")?.addEventListener("click", () => {
    if (!accessToken()) { openLogin(); toast("برای ثبت ایده ابتدا وارد حساب شو."); return; }
    ideaModal.hidden = false; $("input[name=title]",ideaModal)?.focus();
  });
  $("#closeIdeaCreate")?.addEventListener("click", () => { ideaModal.hidden = true; });
  ideaModal?.addEventListener("click", event => { if(event.target===ideaModal) ideaModal.hidden=true; });

  function renderIdeaCard(idea) {
    const card=document.createElement("article");card.className="catalog-card live-idea-card";
    card.dataset.publicId=idea.public_id;
    const art=safeText("div","✧","catalog-art art-purple");
    art.append(safeText("small",idea.industry || "ایده و نوآوری"));
    const body=document.createElement("div");body.className="catalog-content";
    const meta=document.createElement("div");meta.className="card-meta";
    meta.append(safeText("span",idea.seeking_investment?"پذیرای سرمایه":"ایده منتشرشده","status status-open"));
    meta.append(safeText("span",new Date(idea.created_at).toLocaleDateString("fa-IR")));
    body.append(meta,safeText("h3",idea.title),safeText("p",idea.summary));
    const tags=document.createElement("div");tags.className="tag-row";
    (idea.tags||[]).slice(0,5).forEach(tag=>tags.append(safeText("span",tag)));
    if(tags.childElementCount)body.append(tags);
    const foot=document.createElement("div");foot.className="catalog-foot";
    foot.append(safeText("span","نویسنده: "+(idea.owner_name||"کاربر")));
    const actions=document.createElement("div");actions.className="idea-card-actions";
    const detail=safeText("button","مشاهده جزئیات ←","text-link");detail.type="button";
    detail.addEventListener("click",()=>loadIdeaDetail(idea.public_id));
    actions.append(detail);
    if(accessToken()){
      const bookmark=safeText("button","ذخیره","text-link");bookmark.type="button";
      bookmark.addEventListener("click",async()=>{
        try{const result=await apiRequest("/api/v1/ideas/"+idea.public_id+"/bookmark/",{method:"POST"});toast(result.bookmarked?"ایده ذخیره شد.":"از ذخیره‌ها حذف شد.");}
        catch(error){toast(error.message);}
      });actions.append(bookmark);
    }
    foot.append(actions);body.append(foot);card.append(art,body);return card;
  }
  async function loadIdeas() {
    if(!ideaList || DEMO_MODE)return;
    try{
      const params=new URLSearchParams();
      const search=$("#ideaSearch")?.value.trim(),industry=$("#ideaIndustryFilter")?.value;
      if(search)params.set("q",search);if(industry)params.set("industry",industry);
      if(activeIdeaFilter==="team")params.set("seeking_team","true");
      if(activeIdeaFilter==="investment")params.set("seeking_investment","true");
      if(activeIdeaFilter==="prototype")params.set("stage","prototype");
      const data=await apiRequest("/api/v1/ideas/"+(params.toString()?"?"+params.toString():""));
      const ideas=asList(data);
      ideaList.replaceChildren();
      if(!ideas.length){ideaList.append(safeText("p","هنوز ایده منتشرشده‌ای برای نمایش وجود ندارد.","api-empty-state"));return;}
      ideas.forEach(idea=>ideaList.append(renderIdeaCard(idea)));
    }catch(error){apiNotice(ideaList,"بارگذاری ایده‌ها ممکن نشد: "+error.message,"error");}
  }
  async function loadIdeaDetail(publicId) {
    try{
      const idea=await apiRequest("/api/v1/ideas/"+encodeURIComponent(publicId)+"/");
      activeIdeaId=idea.public_id;
      const root=$("#liveIdeaDetail");if(!root)return;
      root.replaceChildren();
      const main=document.createElement("article");main.className="detail-main panel-card";
      main.append(safeText("div","✧ · "+(idea.industry||"ایده و نوآوری"),"detail-cover art-ai"));
      main.append(safeText("div",idea.status==="published"?"منتشرشده":"پیش‌نویس","status status-open"));
      main.append(safeText("h2",idea.title),safeText("p",idea.summary),safeText("h3","توضیحات"),safeText("p",idea.description));
      if(idea.problem)main.append(safeText("h3","مسئله یا نیاز"),safeText("p",idea.problem));
      if(idea.solution)main.append(safeText("h3","راهکار پیشنهادی"),safeText("p",idea.solution));
      if(idea.target_audience)main.append(safeText("h3","مخاطبان و بهره‌مندان"),safeText("p",idea.target_audience));
      if(idea.tags?.length)main.append(safeText("h3","برچسب‌ها"),safeText("p",idea.tags.join("، ")));
      main.append(safeText("small","ایجادکننده: "+(idea.owner_name||"کاربر")));
      const actions=document.createElement("div");actions.className="detail-actions";
      if(accessToken() && idea.status!=="published"){
        const publish=safeText("button","انتشار ایده","btn btn-glow");publish.type="button";
        publish.addEventListener("click",async()=>{
          publish.disabled=true;
          try{await apiRequest("/api/v1/ideas/"+idea.public_id+"/publish/",{method:"POST",body:"{}"});toast("ایده منتشر شد.");await loadIdeaDetail(idea.public_id);await loadIdeas();}
          catch(error){toast(error.message);publish.disabled=false;}
        });actions.append(publish);
      }
      const back=safeText("button","بازگشت به فهرست","btn btn-outline");back.type="button";back.addEventListener("click",()=>navigate("ideas-page",true));
      actions.append(back);main.append(actions);root.append(main);
      navigate("idea-detail",true);
    }catch(error){toast("دریافت جزئیات ایده ناموفق بود: "+error.message);}
  }
  $("#ideaCreateForm")?.addEventListener("submit",async event=>{
    event.preventDefault();
    const form=event.currentTarget,data=new FormData(form),message=$("#ideaCreateMessage"),button=$("button[type=submit]",form);
    const payload={title:data.get("title").trim(),summary:data.get("summary").trim(),description:data.get("description").trim(),industry:data.get("industry").trim(),problem:data.get("problem").trim(),solution:data.get("solution").trim(),target_audience:data.get("target_audience").trim(),stage:data.get("stage"),seeking_team:data.has("seeking_team"),seeking_investment:data.has("seeking_investment"),tags:data.get("tags").split(",").map(tag=>tag.trim()).filter(Boolean).slice(0,20)};
    button.disabled=true;message.textContent="در حال ذخیره...";
    try{
      if(DEMO_MODE){
        const ideas=JSON.parse(localStorage.getItem("ideafarin_demo_ideas")||"[]");
        const idea={...payload,local_id:"local-"+Date.now(),created_at:new Date().toISOString(),status:"draft"};
        ideas.unshift(idea);localStorage.setItem("ideafarin_demo_ideas",JSON.stringify(ideas));
        const card=document.createElement("article");card.className="catalog-card live-idea-card";
        const art=safeText("div","✧","catalog-art art-purple");art.append(safeText("small",idea.industry||"ایده نمایشی"));
        const body=document.createElement("div");body.className="catalog-content";
        body.append(safeText("span","پیش‌نویس محلی","status status-review"),safeText("h3",idea.title),safeText("p",idea.summary),safeText("small","فقط در مرورگر تو ذخیره شده است."));
        card.append(art,body);ideaList?.prepend(card);
        form.reset();ideaModal.hidden=true;message.textContent="";toast("پیش‌نویس ایده در همین مرورگر ذخیره شد.");
        return;
      }
      const idea=await apiRequest("/api/v1/ideas/",{method:"POST",body:JSON.stringify(payload)});
      form.reset();ideaModal.hidden=true;message.textContent="";toast("پیش‌نویس ایده ثبت شد.");
      await loadIdeas();await loadIdeaDetail(idea.public_id);
    }catch(error){message.textContent=error.message||"ثبت ایده انجام نشد.";}
    finally{button.disabled=false;}
  });
  $("#ideas-page [data-idea-filter]").forEach(button=>button.addEventListener("click",()=>{
    activeIdeaFilter=button.dataset.ideaFilter;
    $("#ideas-page [data-idea-filter]").forEach(item=>item.classList.toggle("active",item===button));
    loadIdeas();
  }));
  $("#ideaSearch")?.addEventListener("input",()=>loadIdeas());
  $("#ideaIndustryFilter")?.addEventListener("change",()=>loadIdeas());
  loadIdeas();


  // Authenticated API integration for investment and project workspaces.
  const accessToken = () => sessionStorage.getItem("ideafarin_access");
  async function apiRequest(path, options = {}) {
    if (DEMO_MODE) throw new Error("این بخش در پیش‌نمایش محلی نمایشی است و هنوز به سرور متصل نیست.");
    const token = accessToken();
    const response = await fetch(API_BASE + path, {
      ...options,
      headers: {
        "Content-Type":"application/json",
        ...(token ? {Authorization:"Bearer " + token} : {}),
        ...(options.headers || {})
      }
    });
    const data = response.status === 204 ? null : await response.json().catch(() => ({}));
    if (!response.ok) {
      const error = new Error(data.detail || data.non_field_errors?.[0] || "دریافت اطلاعات از سرور ناموفق بود.");
      error.status = response.status; throw error;
    }
    return data;
  }
  const asList = data => Array.isArray(data) ? data : (data?.results || []);
  const money = value => new Intl.NumberFormat("fa-IR").format(Number(value || 0)) + " ریال";
  const safeText = (tag, text, className) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    node.textContent = text == null ? "" : String(text);
    return node;
  };
  // Live expert directory, marketplace, account profile and notifications.
  async function loadExperts(){
    const root=$("#liveExperts");if(!root || DEMO_MODE)return;
    try{const rows=asList(await apiRequest("/api/v1/experts/profiles/"));root.replaceChildren();
      if(!rows.length)root.append(safeText("p","متخصص فعالی برای نمایش وجود ندارد.","api-empty-state"));
      rows.forEach(p=>{const card=document.createElement("article");card.className="expert-card";
        card.append(safeText("div",(p.display_name||"م").slice(0,2),"expert-avatar expert-one"),safeText("h3",p.display_name),safeText("span",p.headline,"expert-role"));
        const tags=document.createElement("div");tags.className="skill-tags";(p.skills||[]).slice(0,6).forEach(s=>tags.append(safeText("span",s)));card.append(tags);
        card.append(safeText("small",(p.city||"")+" "+(p.remote_available?"· دورکاری":"")));root.append(card);});
    }catch(e){apiNotice(root,"بارگذاری متخصصان ناموفق بود: "+e.message,"error");}
  }
  async function loadMarketplace(){
    const root=$("#liveMarket");if(!root || DEMO_MODE)return;
    try{
      const query=new URLSearchParams();
      const search=$("#marketSearch")?.value.trim(),category=$("#marketCategoryFilter")?.value;
      if(search)query.set("q",search);if(category)query.set("category",category);
      const suffix=query.toString()?"?"+query.toString():"";
      const [products,services]=await Promise.all([apiRequest("/api/v1/marketplace/products/"+suffix),apiRequest("/api/v1/experts/services/"+suffix)]);
      root.replaceChildren();const rows=[...asList(products).map(x=>({...x,kind:"product"})),...asList(services).map(x=>({...x,kind:"service"}))];
      if(!rows.length)root.append(safeText("p","محصول یا خدمت فعالی ثبت نشده است.","api-empty-state"));
      rows.forEach(item=>{const card=document.createElement("article");card.className="catalog-card";const art=safeText("div",item.kind==="product"?"▣":"✧","catalog-art art-purple");
        art.append(safeText("small",item.kind==="product"?"PRODUCT":"SERVICE"));const body=document.createElement("div");body.className="catalog-content";
        body.append(safeText("span",item.kind==="product"?"محصول":"خدمت تخصصی","status status-open"),safeText("h3",item.title),safeText("p",item.description));
        const foot=document.createElement("div");foot.className="catalog-foot";foot.append(safeText("span",item.store_name||item.provider_name||"ارائه‌دهنده"));
        foot.append(safeText("b",item.kind==="product"?moneyIRR(item.price_amount):(item.pricing_type==="negotiable"?"قیمت توافقی":(item.price_amount?moneyIRR(item.price_amount):"قیمت توافقی"))));body.append(foot);
        if(item.kind==="service"&&accessToken()&&item.status==="draft"){const publish=safeText("button","انتشار خدمت","btn btn-outline btn-card");publish.type="button";publish.addEventListener("click",async()=>{publish.disabled=true;try{await apiRequest("/api/v1/experts/services/"+encodeURIComponent(item.public_id)+"/publish/",{method:"POST",body:"{}"});toast("خدمت منتشر شد.");await loadMarketplace();}catch(error){toast(error.message);publish.disabled=false;}});body.append(publish);}
        if(item.kind==="product"&&accessToken()){
          if(item.status==="draft"){
            const publish=safeText("button","انتشار آگهی","btn btn-outline btn-card");publish.type="button";
            publish.addEventListener("click",async()=>{publish.disabled=true;try{await apiRequest("/api/v1/marketplace/products/"+encodeURIComponent(item.public_id)+"/publish/",{method:"POST",body:"{}"});toast("آگهی منتشر شد.");await loadMarketplace();}catch(error){toast(error.message);publish.disabled=false;}});
            body.append(publish);
          }else{
            const btn=safeText("button","ثبت سفارش","btn btn-outline btn-card");btn.type="button";btn.addEventListener("click",()=>openOrderDialog(item));body.append(btn);
          }
        }
        card.append(art,body);root.append(card);});
    }catch(e){apiNotice(root,"بارگذاری بازار ناموفق بود: "+e.message,"error");}
  }
  const moneyIRR=value=>new Intl.NumberFormat("fa-IR").format(Number(value||0))+" ریال";
  async function loadProfileConnections(){
    const roots={
      accepted:$("#profileConnectionsList"),
      incoming:$("#profileConnectionRequests"),
      outgoing:$("#profileFollowingList")
    };
    if(!roots.accepted&&!roots.incoming&&!roots.outgoing)return;
    const data=await apiRequest("/api/v1/accounts/connections/");
    const render=(root,items,kind)=>{
      if(!root)return;root.replaceChildren();
      if(!items.length){root.append(safeText("p",kind==="incoming"?"درخواست دریافتی وجود ندارد.":kind==="outgoing"?"درخواست ارسالی وجود ندارد.":"هنوز ارتباط پذیرفته‌شده‌ای نداری.","muted"));return;}
      items.forEach(item=>{
        const row=document.createElement("div");row.className="profile-following-row";
        const user=item.user||{};const identity=document.createElement("div");
        identity.append(safeText("b",user.display_name||user.username||"کاربر"),safeText("small",[user.headline,user.city].filter(Boolean).join(" · ")||"عضو ایده‌آفرین"));
        row.append(identity);
        if(kind==="incoming"){
          const actions=document.createElement("div");actions.className="connection-request-actions";
          [["پذیرفتن","accept"],["رد","reject"]].forEach(([label,decision])=>{
            const button=safeText("button",label,decision==="accept"?"connection-accept":"connection-reject");
            button.type="button";button.dataset.connectionId=item.public_id;button.dataset.decision=decision;actions.append(button);
          });
          row.append(actions);
        }else if(kind==="outgoing"){
          const button=safeText("button","لغو درخواست","community-unfollow");
          button.type="button";button.dataset.connectionId=item.public_id;button.classList.add("live-connection-cancel");row.append(button);
        }else{
          const button=safeText("button","قطع ارتباط","community-unfollow");
          button.type="button";button.dataset.connectionId=item.public_id;button.classList.add("live-connection-remove");row.append(button);
        }
        root.append(row);
      });
    };
    render(roots.accepted,data.connections||[],"accepted");
    render(roots.incoming,data.incoming||[],"incoming");
    render(roots.outgoing,data.outgoing||[],"outgoing");
    $("#profileFollowingCount").textContent=new Intl.NumberFormat("fa-IR").format((data.connections||[]).length);
  }
  async function loadProfile(){
    const form=$("#profileForm");if(!form)return;
    if(DEMO_MODE){
      const profile=JSON.parse(localStorage.getItem("ideafarin_demo_profile")||"{}");
      const account=JSON.parse(localStorage.getItem("ideafarin_demo_account")||"{}");
      form.elements.display_name.value=profile.display_name||account.display_name||"";
      form.elements.city.value=profile.city||"";
      form.elements.headline.value=profile.headline||"";
      form.elements.bio.value=profile.bio||"";
      form.elements.skills.value=profile.skills||"";
      form.elements.profile_visibility.value=profile.profile_visibility||"public";
      form.elements.auto_join_city_groups.checked=!!profile.auto_join_city_groups;
      form.elements.allow_personalized_recommendations.checked=!!profile.allow_personalized_recommendations;
      const displayName=profile.display_name||account.display_name||account.username||"پروفایل کاربری";
      $("#profileDisplayName").textContent=displayName;
      $("#profileUsername").textContent=profile.headline||profile.city||(account.username?"@"+account.username:"حساب نمایشی");
      $("#profileInitial").textContent=displayName.slice(0,1);
      $("#profileHeadlineView").textContent=profile.headline||"";
      $("#profileBioView").textContent=profile.bio||"";
      $("#profileSkillsView").textContent=profile.skills?"مهارت‌ها: "+profile.skills:"";
      $("#profileEmail").textContent="ایمیل: "+(account.email||"ثبت نشده");
      $("#profilePhone").textContent="موبایل: "+(account.phone_number||"ثبت نشده");
      $("#profileRoles").textContent="نقش‌ها: "+((JSON.parse(sessionStorage.getItem("ideafarin_roles")||"[]")).join("، ")||"ثبت نشده");
      $("#profileJoined").textContent="نمایشی";
      let interactions={};
      try{interactions=JSON.parse(localStorage.getItem("ideafarin_demo_community_interactions")||"{}");}catch{}
      if(!interactions["demo_incoming_initialized"]){
        interactions["incoming:user-ali"]=true;
        interactions["demo_incoming_initialized"]=true;
        try{localStorage.setItem("ideafarin_demo_community_interactions",JSON.stringify(interactions));}catch{}
      }
      const following=Object.keys(interactions).filter(key=>key.startsWith("follow:")&&interactions[key]).length;
      const savedPosts=Object.keys(interactions).filter(key=>key.startsWith("save:")&&interactions[key]).length;
      $("#profileFollowingCount").textContent=new Intl.NumberFormat("fa-IR").format(following);
      $("#profileSavedPostsCount").textContent=new Intl.NumberFormat("fa-IR").format(savedPosts);
      const connectionsList=$("#profileConnectionsList");
      if(connectionsList){
        connectionsList.replaceChildren();
        const connectedIds=Object.keys(interactions).filter(key=>key.startsWith("connection:")&&interactions[key]==="connected").map(key=>key.slice(11));
        const knownUsers={"user-negar":{name:"نگار محمدی",role:"طراح محصول"},"user-ali":{name:"علی کاظمی",role:"توسعه‌دهنده وب"}};
        if(!connectedIds.length)connectionsList.append(communityNode("p","هنوز ارتباط پذیرفته‌شده‌ای نداری.","muted"));
        connectedIds.forEach(id=>{
          const user=knownUsers[id];if(!user)return;
          const row=document.createElement("div");row.className="profile-following-row";
          row.append(communityNode("b",user.name),communityNode("small",user.role));connectionsList.append(row);
        });
      }
      const blockedList=$("#profileBlockedList");
      if(blockedList){
        blockedList.replaceChildren();
        const blockedIds=Object.keys(interactions).filter(key=>key.startsWith("blocked:")&&interactions[key]).map(key=>key.slice(8));
        const knownUsers={"user-negar":{name:"نگار محمدی",role:"طراح محصول"},"user-ali":{name:"علی کاظمی",role:"توسعه‌دهنده وب"}};
        if(!blockedIds.length)blockedList.append(communityNode("p","کاربری مسدود نشده است.","muted"));
        blockedIds.forEach(id=>{
          const user=knownUsers[id];if(!user)return;
          const row=document.createElement("div");row.className="profile-following-row";
          const identity=document.createElement("div");identity.append(communityNode("b",user.name),communityNode("small",user.role));
          const action=communityNode("button","رفع مسدودیت","community-unblock");action.type="button";action.dataset.userId=id;
          row.append(identity,action);blockedList.append(row);
        });
      }
      const requestList=$("#profileConnectionRequests");
      if(requestList){
        requestList.replaceChildren();
        const incomingIds=Object.keys(interactions).filter(key=>key.startsWith("incoming:")&&interactions[key]).map(key=>key.slice(9));
        const knownUsers={"user-negar":{name:"نگار محمدی",role:"طراح محصول"},"user-ali":{name:"علی کاظمی",role:"توسعه‌دهنده وب"}};
        if(!incomingIds.length) requestList.append(communityNode("p","درخواست دریافتی جدیدی وجود ندارد.","muted"));
        incomingIds.forEach(id=>{
          const user=knownUsers[id];if(!user)return;
          const row=document.createElement("div");row.className="profile-following-row";
          const identity=document.createElement("div");identity.append(communityNode("b",user.name),communityNode("small",user.role+" · درخواست نمایشی"));
          const actions=document.createElement("div");actions.className="connection-request-actions";
          ["پذیرفتن","رد"].forEach((label,index)=>{const button=communityNode("button",label,index===0?"connection-accept":"connection-reject");button.type="button";button.dataset.userId=id;button.dataset.decision=index===0?"accept":"reject";actions.append(button);});
          row.append(identity,actions);requestList.append(row);
        });
      }
      const followingList=$("#profileFollowingList");
      if(followingList){
        followingList.replaceChildren();
        const knownUsers={"user-negar":{name:"نگار محمدی",role:"طراح محصول"},"user-ali":{name:"علی کاظمی",role:"توسعه‌دهنده وب"}};
        const followedIds=Object.keys(interactions).filter(key=>key.startsWith("follow:")&&interactions[key]).map(key=>key.slice(7));
        if(!followedIds.length) followingList.append(communityNode("p","هنوز کسی را دنبال نکرده‌ای.","muted"));
        followedIds.forEach(id=>{
          const user=knownUsers[id];if(!user)return;
          const row=document.createElement("div");row.className="profile-following-row";
          const identity=document.createElement("div");
          identity.append(communityNode("b",user.name),communityNode("small",user.role));
          const action=communityNode("button","لغو دنبال‌کردن","community-unfollow");
          action.type="button";action.dataset.userId=id;
          row.append(identity,action);followingList.append(row);
        });
      }
      return;
    }
    if(!accessToken()){ $("#profileMessage").textContent="برای مشاهده پروفایل وارد حساب شو.";return;}
    try{const u=await apiRequest("/api/v1/accounts/me/");form.elements.display_name.value=u.display_name||"";form.elements.city.value=u.city||"";form.elements.headline.value=u.headline||"";form.elements.bio.value=u.bio||"";form.elements.skills.value=u.skills||"";form.elements.profile_visibility.value=u.profile_visibility||"public";
      $("#profileHeadlineView").textContent=u.headline||"";$("#profileBioView").textContent=u.bio||"";$("#profileSkillsView").textContent=u.skills?"مهارت‌ها: "+u.skills:"";
      form.elements.auto_join_city_groups.checked=!!u.auto_join_city_groups;form.elements.allow_personalized_recommendations.checked=!!u.allow_personalized_recommendations;
      $("#profileDisplayName").textContent=u.display_name||u.username;$("#profileUsername").textContent="@"+u.username;
      $("#profileInitial").textContent=(u.display_name||u.username||"؟").slice(0,1);$("#profileEmail").textContent="ایمیل: "+(u.email||"ثبت نشده");
      $("#profilePhone").textContent="موبایل: "+(u.phone_number||"ثبت نشده")+(u.phone_verified?" · تأییدشده":"");
      $("#profileRoles").textContent="نقش‌ها: "+((u.roles||[]).join("، ")||"ثبت نشده");$("#profileJoined").textContent=u.date_joined?new Date(u.date_joined).toLocaleDateString("fa-IR"):"—";
      $("#profileMessage").textContent="";await loadProfileConnections();
    }catch(e){$("#profileMessage").textContent="بارگذاری پروفایل ناموفق بود: "+e.message;}
  }
  $("#profileForm")?.addEventListener("submit",async e=>{
    e.preventDefault();const f=e.currentTarget,b=$("#saveProfile");b.disabled=true;
    const profile={display_name:f.elements.display_name.value.trim(),city:f.elements.city.value.trim(),headline:f.elements.headline.value.trim(),bio:f.elements.bio.value.trim(),skills:f.elements.skills.value.trim(),profile_visibility:f.elements.profile_visibility.value,auto_join_city_groups:f.elements.auto_join_city_groups.checked,allow_personalized_recommendations:f.elements.allow_personalized_recommendations.checked};
    if(DEMO_MODE){localStorage.setItem("ideafarin_demo_profile",JSON.stringify(profile));$("#profileDisplayName").textContent=profile.display_name||"پروفایل کاربری";$("#profileUsername").textContent=profile.headline||profile.city||"حساب نمایشی";$("#profileInitial").textContent=(profile.display_name||"؟").slice(0,1);$("#profileHeadlineView").textContent=profile.headline||"";$("#profileBioView").textContent=profile.bio||"";$("#profileSkillsView").textContent=profile.skills?"مهارت‌ها: "+profile.skills:"";$("#profileMessage").textContent="تغییرات فقط در همین مرورگر ذخیره شد.";renderCommunityPosts();toast("پروفایل نمایشی ذخیره شد.");b.disabled=false;return;}
    $("#profileMessage").textContent="در حال ذخیره...";
    try{await apiRequest("/api/v1/accounts/me/",{method:"PATCH",body:JSON.stringify(profile)});await loadProfile();$("#profileMessage").textContent="تغییرات ذخیره شد.";}
    catch(err){$("#profileMessage").textContent=err.message;}finally{b.disabled=false;}
  });
  $("#saveProfile")?.addEventListener("click",()=>$("#profileForm")?.requestSubmit());
  $("#profileConnectionSearchForm")?.addEventListener("submit",async event=>{
    event.preventDefault();const form=event.currentTarget,query=form.elements.query.value.trim(),root=$("#profileConnectionSearchResults");
    if(query.length<2){root.replaceChildren(safeText("small","برای جست‌وجو حداقل دو نویسه بنویس.","form-message"));return;}
    root.replaceChildren(safeText("small","در حال جست‌وجو...","muted"));
    try{
      const users=asList(await apiRequest("/api/v1/messaging/users/search/?q="+encodeURIComponent(query)));
      root.replaceChildren();
      if(!users.length){root.append(safeText("p","کاربری پیدا نشد.","muted"));return;}
      users.forEach(user=>{
        const row=document.createElement("div");row.className="profile-following-row";
        const identity=document.createElement("div");identity.append(safeText("b",user.display_name||user.username),safeText("small","@"+user.username));
        const button=safeText("button","درخواست ارتباط","community-connect");button.type="button";button.dataset.userId=user.public_id;
        button.addEventListener("click",async()=>{
          button.disabled=true;
          try{await apiRequest("/api/v1/accounts/connections/",{method:"POST",body:JSON.stringify({user_id:user.public_id})});button.textContent="درخواست ارسال شد";await loadProfileConnections();}
          catch(error){button.disabled=false;toast(error.message);}
        });
        row.append(identity,button);root.append(row);
      });
    }catch(error){root.replaceChildren(safeText("p",error.message,"form-message"));}
  });
  document.addEventListener("click",async event=>{
    const decision=event.target.closest(".connection-accept, .connection-reject");
    const cancel=event.target.closest(".live-connection-cancel");
    const remove=event.target.closest(".live-connection-remove");
    try{
      if(decision&&decision.dataset.connectionId){
        decision.disabled=true;
        await apiRequest("/api/v1/accounts/connections/"+decision.dataset.connectionId+"/respond/",{method:"POST",body:JSON.stringify({decision:decision.dataset.decision})});
        await loadProfileConnections();toast(decision.dataset.decision==="accept"?"ارتباط پذیرفته شد.":"درخواست رد شد.");
      }else if((cancel||remove)&& (cancel||remove).dataset.connectionId){
        const button=cancel||remove;button.disabled=true;
        await apiRequest("/api/v1/accounts/connections/"+button.dataset.connectionId+"/",{method:"DELETE"});
        await loadProfileConnections();toast(cancel?"درخواست لغو شد.":"ارتباط حذف شد.");
      }
    }catch(error){toast(error.message);if(event.target)event.target.disabled=false;}
  });
  async function loadNotifications(){
    const root=$("#notificationsList");if(!root || DEMO_MODE)return;if(!accessToken()){apiNotice(root,"برای دیدن اعلان‌ها وارد حساب شو.");return;}
    try{const [data,count]=await Promise.all([apiRequest("/api/v1/notifications/"),apiRequest("/api/v1/notifications/unread-count/")]);root.replaceChildren();
      const bar=document.createElement("div");bar.className="notification-toolbar";bar.append(safeText("span",new Intl.NumberFormat("fa-IR").format(count.unread_count||0)+" اعلان خوانده‌نشده"));
      const all=safeText("button","خواندن همه","btn btn-outline");all.type="button";all.addEventListener("click",async()=>{try{await apiRequest("/api/v1/notifications/read-all/",{method:"POST",body:"{}"});loadNotifications();}catch(e){toast(e.message);}});bar.append(all);root.append(bar);
      const rows=asList(data);if(!rows.length)root.append(safeText("p","اعلان تازه‌ای نداری.","api-empty-state"));
      rows.forEach(n=>{const row=document.createElement("article");row.className="notification-item"+(n.is_read?"":" unread");row.append(safeText("b",n.title||"اعلان"),safeText("p",n.body||n.message||""),safeText("small",n.created_at?new Date(n.created_at).toLocaleString("fa-IR"):""));
        if(!n.is_read){const read=safeText("button","خواندم","text-link");read.type="button";read.addEventListener("click",async()=>{try{await apiRequest("/api/v1/notifications/"+n.public_id+"/read/",{method:"POST",body:"{}"});loadNotifications();}catch(e){toast(e.message);}});row.append(read);}root.append(row);});
    }catch(e){apiNotice(root,"بارگذاری اعلان‌ها ناموفق بود: "+e.message,"error");}
  }

  $("#registrationForm")?.addEventListener("submit",async e=>{
    e.preventDefault();const f=e.currentTarget,d=new FormData(f),button=$("button[type=submit]",f),message=$("#registrationMessage");
    const account={username:d.get("username").trim(),email:d.get("email").trim(),display_name:d.get("display_name").trim(),phone_number:d.get("phone_number").trim()};
    if(account.username.length<3 || String(d.get("password")||"").length<8){message.textContent="نام کاربری باید حداقل ۳ و رمز عبور حداقل ۸ نویسه داشته باشد.";return;}
    if(DEMO_MODE){
      localStorage.setItem("ideafarin_demo_account",JSON.stringify(account));
      sessionStorage.setItem("ideafarin_access","local-demo-session");sessionStorage.setItem("ideafarin_demo_user",account.username);
      setLoggedIn(account.display_name||account.username);f.reset();
      message.textContent="حساب نمایشی ساخته شد؛ اطلاعات فقط در همین مرورگر ذخیره شده‌اند و رمز عبور نگهداری نمی‌شود.";
      toast("ثبت‌نام نمایشی انجام شد.");return;
    }
    button.disabled=true;message.textContent="در حال ساخت حساب...";
    try{await apiRequest("/api/v1/accounts/register/",{method:"POST",body:JSON.stringify({...account,password:d.get("password")})});f.reset();message.textContent="حساب ساخته شد. اکنون می‌توانی وارد شوی.";toast("ثبت‌نام موفق بود.");}
    catch(error){message.textContent=error.message;}finally{button.disabled=false;}
  });
  const productModal=$("#productCreateModal");
  $("#openProductCreate")?.addEventListener("click",()=>{if(!accessToken()){openLogin();toast("برای ثبت آگهی ابتدا وارد حساب شو.");return;}productModal.hidden=false;});
  $("#closeProductCreate")?.addEventListener("click",()=>{productModal.hidden=true;});
  productModal?.addEventListener("click",e=>{if(e.target===productModal)productModal.hidden=true;});
  $("#productCreateForm")?.addEventListener("submit",async e=>{
    e.preventDefault();const f=e.currentTarget,d=new FormData(f),button=$("button[type=submit]",f),message=$("#productCreateMessage");button.disabled=true;message.textContent="در حال ثبت آگهی...";
    const payload={title:d.get("title").trim(),description:d.get("description").trim(),category:d.get("category").trim(),sku:d.get("sku").trim(),price_amount:Number(d.get("price_amount")),stock_quantity:Number(d.get("stock_quantity")),currency:"IRR"};
    if(!payload.title||!payload.description||!payload.category||!Number.isInteger(payload.price_amount)||payload.price_amount<1||!Number.isInteger(payload.stock_quantity)||payload.stock_quantity<0){message.textContent="اطلاعات آگهی معتبر نیست.";button.disabled=false;return;}
    try{await apiRequest("/api/v1/marketplace/products/",{method:"POST",body:JSON.stringify(payload)});message.textContent="آگهی به‌صورت پیش‌نویس ثبت شد. پس از تأیید فروشگاه توسط مدیریت می‌توانی آن را منتشر کنی.";f.reset();await loadMarketplace();}
    catch(error){message.textContent=error.message;}finally{button.disabled=false;}
  });
  const serviceModal=$("#serviceCreateModal");
  $("#openServiceCreate")?.addEventListener("click",()=>{if(!accessToken()){openLogin();toast("برای ثبت خدمت ابتدا وارد حساب شو.");return;}serviceModal.hidden=false;});
  $("#closeServiceCreate")?.addEventListener("click",()=>{serviceModal.hidden=true;});
  serviceModal?.addEventListener("click",e=>{if(e.target===serviceModal)serviceModal.hidden=true;});
  $("#serviceCreateForm")?.addEventListener("submit",async e=>{
    e.preventDefault();const f=e.currentTarget,d=new FormData(f),button=$("button[type=submit]",f),message=$("#serviceCreateMessage");button.disabled=true;message.textContent="در حال ثبت...";
    const pricing=d.get("pricing_type"),amount=d.get("price_amount");
    const payload={title:d.get("title").trim(),description:d.get("description").trim(),category:d.get("category").trim(),skills:d.get("skills").split(",").map(x=>x.trim()).filter(Boolean),pricing_type:pricing,price_amount:amount?Number(amount):null};
    if(DEMO_MODE){
      const rows=JSON.parse(localStorage.getItem("ideafarin_demo_services")||"[]");rows.unshift(payload);localStorage.setItem("ideafarin_demo_services",JSON.stringify(rows));
      const root=$("#liveMarket");
      if(root){const card=document.createElement("article");card.className="catalog-card";const art=safeText("div","✧","catalog-art art-purple");art.append(safeText("small","خدمت نمایشی"));const body=document.createElement("div");body.className="catalog-content";body.append(safeText("span","پیش‌نویس محلی","status status-review"),safeText("h3",payload.title),safeText("p",payload.description));const foot=document.createElement("div");foot.className="catalog-foot";foot.append(safeText("span",payload.category),safeText("b",payload.pricing_type==="negotiable"?"قیمت توافقی":moneyIRR(payload.price_amount)));body.append(foot);card.append(art,body);root.prepend(card);}
      f.reset();message.textContent="خدمت به‌صورت پیش‌نویس محلی ذخیره شد؛ فقط در همین مرورگر قابل مشاهده است.";toast("پیش‌نویس خدمت ساخته شد.");return;
    }
    try{await apiRequest("/api/v1/experts/services/",{method:"POST",body:JSON.stringify(payload)});message.textContent="پیش‌نویس خدمت ثبت شد.";f.reset();await loadMarketplace();}
    catch(error){message.textContent=error.message;}finally{button.disabled=false;}
  });

  $("#notificationButton")?.addEventListener("click",()=>navigate("notifications-page",true));
  $("#marketSearch")?.addEventListener("input",()=>loadMarketplace());
  $("#marketCategoryFilter")?.addEventListener("change",()=>loadMarketplace());
  const liveLoaders={"experts-page":loadExperts,"market-page":loadMarketplace,"profile-page":loadProfile,"notifications-page":loadNotifications};
  document.addEventListener("click",e=>{const link=e.target.closest("[data-route]");if(link&&liveLoaders[link.dataset.route])liveLoaders[link.dataset.route]();});
  loadExperts();loadMarketplace();loadProfile();loadNotifications();
  // Event registration is a local preview interaction; no booking is sent to a server.
  const eventKey="ideafarin_demo_events";
  const joinedEvents=new Set(JSON.parse(localStorage.getItem(eventKey)||"[]"));
  $$("#events-page .events-calendar .event-card").forEach(card=>{
    const button=$("button",card), title=$("h3",card)?.textContent.trim();
    if(!button||!title)return;
    const sync=()=>{button.textContent=joinedEvents.has(title)?"لغو ثبت‌نام نمایشی":"ثبت‌نام نمایشی";button.classList.toggle("btn-glow",joinedEvents.has(title));};
    sync();
    button.addEventListener("click",()=>{
      if(joinedEvents.has(title)){joinedEvents.delete(title);toast("ثبت‌نام نمایشی لغو شد.");}
      else{joinedEvents.add(title);toast("در فهرست شرکت‌کنندگان نمایشی قرار گرفتی.");}
      localStorage.setItem(eventKey,JSON.stringify([...joinedEvents]));sync();
    });
  });


  function apiNotice(container, message, kind = "info") {
    if (!container) return;
    let note = $(".api-notice", container);
    if (!note) { note = document.createElement("p"); note.className = "api-notice demo-note"; container.prepend(note); }
    note.dataset.kind = kind; note.textContent = message;
  }

  async function loadInvestmentHub() {
    const container = $("#investmentOpportunities");
    if (!container || DEMO_MODE) return;
    if (!accessToken()) {
      apiNotice(container, "برای مشاهده پیشنهادها و کمپین‌های مرتبط با حساب خودت وارد شو. فرصت‌های عمومی پس از اتصال حساب بارگذاری می‌شوند.");
      return;
    }
    try {
      const [ideasData, proposalsData] = await Promise.all([
        apiRequest("/api/v1/ideas/"),
        apiRequest("/api/v1/investments/proposals/")
      ]);
      const ideas = asList(ideasData).filter(idea => idea.seeking_investment && idea.status === "published" && idea.visibility === "public");
      const campaigns = await Promise.all(ideas.map(async idea => {
        try { return {idea, campaign:await apiRequest("/api/v1/investments/campaigns/" + encodeURIComponent(idea.public_id) + "/")}; }
        catch (error) { return null; }
      }));
      const available = campaigns.filter(item => item && item.campaign.is_active);
      container.replaceChildren();
      const proposals = asList(proposalsData);
      const summary = document.createElement("div"); summary.className = "api-summary demo-note";
      summary.textContent = "اطلاعات زنده حساب: " + new Intl.NumberFormat("fa-IR").format(available.length) +
        " کمپین فعال · " + new Intl.NumberFormat("fa-IR").format(proposals.length) + " پیشنهاد مرتبط با حساب";
      container.append(summary);
      if (!available.length) {
        const empty = safeText("p", "در حال حاضر کمپین عمومی و فعالی برای نمایش پیدا نشد.", "api-empty-state");
        container.append(empty); return;
      }
      available.forEach(({idea,campaign}) => {
        const card = document.createElement("article"); card.className = "catalog-card api-card";
        const art = safeText("div", "◈", "catalog-art art-purple");
        art.append(safeText("small", idea.industry || "فرصت سرمایه‌گذاری"));
        const body = document.createElement("div"); body.className = "catalog-content";
        body.append(safeText("span", "کمپین فعال", "status status-open"));
        body.append(safeText("h3", idea.title));
        body.append(safeText("p", idea.summary));
        const percent = Math.max(0, Math.min(100, Number(campaign.progress_percent || 0)));
        const track = document.createElement("div"); track.className = "progress-track";
        const fill = document.createElement("i"); fill.style.width = percent + "%"; track.append(fill); body.append(track);
        const foot = document.createElement("div"); foot.className = "catalog-foot";
        foot.append(safeText("span", new Intl.NumberFormat("fa-IR").format(percent) + "٪ تأمین‌شده"));
        foot.append(safeText("b", money(campaign.target_amount)));
        body.append(foot);
        const owner = safeText("small", "صاحب ایده: " + (idea.owner_name || "کاربر"), "api-card-owner");
        body.append(owner);
        card.append(art,body); container.append(card);
      });
    } catch (error) {
      apiNotice(container, error.status === 401 ? "نشستت معتبر نیست؛ دوباره وارد شو." : "دریافت اطلاعات سرمایه‌گذاری ناموفق بود: " + error.message, "error");
    }
  }

  async function loadWorkspace() {
    const overview = $("#workspaceOverview"), board = $("#workspaceKanban");
    if (!overview || !board || DEMO_MODE) return;
    if (!accessToken()) {
      apiNotice(overview, "برای دیدن پروژه‌ها و وظایف اختصاصی خودت وارد حساب شو. داده‌های فعلی صرفاً نمونه طراحی هستند.");
      return;
    }
    try {
      const [workspaceData, taskData] = await Promise.all([
        apiRequest("/api/v1/workspace/"),
        apiRequest("/api/v1/workspace/tasks/")
      ]);
      const workspaces = asList(workspaceData), tasks = asList(taskData);
      overview.replaceChildren();
      const summary = document.createElement("div"); summary.className = "panel-card workspace-live-summary";
      summary.append(safeText("span", "YOUR LIVE WORKSPACE", "eyebrow"));
      summary.append(safeText("h2", "فضاهای کاری تو"));
      summary.append(safeText("p", "اطلاعات زیر از حساب واردشده دریافت شده است."));
      const stats = document.createElement("div"); stats.className = "workspace-stats";
      [[workspaces.length,"فضای کاری"],[tasks.filter(t=>t.status!=="done").length,"وظیفه باز"],[tasks.filter(t=>t.status==="done").length,"انجام‌شده"]].forEach(([value,label]) => {
        const item = document.createElement("div"); item.append(safeText("b",new Intl.NumberFormat("fa-IR").format(value)),safeText("small",label)); stats.append(item);
      });
      summary.append(stats); overview.append(summary);
      const due = document.createElement("div"); due.className = "panel-card task-card";
      due.append(safeText("h3","فضاهای کاری"));
      if (!workspaces.length) due.append(safeText("p","هنوز فضای کاری در دسترس حسابت نیست."));
      workspaces.forEach(workspace => due.append(safeText("div",workspace.title,"task-row")));
      overview.append(due);
      board.replaceChildren();
      const columns = [
        {key:"todo",title:"برای انجام"},{key:"in_progress",title:"در حال انجام"},
        {key:"blocked",title:"متوقف"},{key:"done",title:"انجام‌شده"}
      ];
      columns.forEach(column => {
        const col = document.createElement("div"); col.className = "kanban-column";
        const items = tasks.filter(task => task.status === column.key);
        const heading = document.createElement("h3"); heading.append(document.createTextNode(column.title + " "));
        heading.append(safeText("b",new Intl.NumberFormat("fa-IR").format(items.length))); col.append(heading);
        if (!items.length) col.append(safeText("p","وظیفه‌ای وجود ندارد.","kanban-empty"));
        items.forEach(task => {
          const article = document.createElement("article"); article.className = "kanban-task";
          article.append(safeText("b",task.title),safeText("small",(task.assigned_name ? "مسئول: "+task.assigned_name+" · " : "") + "اولویت: " + ({low:"کم",normal:"معمولی",high:"زیاد",urgent:"فوری"}[task.priority] || task.priority)));
          if (task.due_at) article.append(safeText("small","موعد: " + new Date(task.due_at).toLocaleDateString("fa-IR")));
          const select = document.createElement("select"); select.className = "task-status-select"; select.setAttribute("aria-label","تغییر وضعیت وظیفه");
          columns.forEach(item => {const option=safeText("option",item.title);option.value=item.key;option.selected=item.key===task.status;select.append(option);});
          select.addEventListener("change", async () => {
            select.disabled=true;
            try { await apiRequest("/api/v1/workspace/tasks/"+encodeURIComponent(task.public_id)+"/",{method:"PATCH",body:JSON.stringify({status:select.value})}); toast("وضعیت وظیفه به‌روزرسانی شد."); await loadWorkspace(); }
            catch(error){toast(error.message);select.value=task.status;}
            finally{select.disabled=false;}
          });
          article.append(select); col.append(article);
        });
        board.append(col);
      });
      const heading = $(".board-card .section-heading p");
      if (heading) heading.textContent = "وظایف واقعی فضای کاری · " + new Intl.NumberFormat("fa-IR").format(tasks.length) + " مورد";
    } catch (error) {
      apiNotice(overview, error.status === 401 ? "نشستت معتبر نیست؛ دوباره وارد شو." : "دریافت پروژه‌ها ناموفق بود: " + error.message, "error");
    }
  }
  loadInvestmentHub();
  loadWorkspace();

  const today = $("#todayLabel");
  if (today) today.textContent = new Intl.DateTimeFormat("fa-IR", {weekday:"long", day:"numeric", month:"long"}).format(new Date());
  document.documentElement.dataset.api = "demo";
})();