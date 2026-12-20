(() => {
  "use strict";
  const root=document;
  const $=(selector,scope=root)=>scope.querySelector(selector);
  const base=(window.IDEAFARIN_API_BASE||"http://localhost:8000").replace(/\/$/,"");
  const tokenKey="ideafarin_access";
  const capabilityNames={
    read_profile:"مشاهده پروفایل",
    read_public_ideas:"مشاهده ایده‌های عمومی",
    send_notifications:"ارسال اعلان",
    add_dashboard_widget:"افزودن ابزارک داشبورد"
  };
  const statusNames={draft:"پیش‌نویس",review:"در حال بررسی",approved:"تأییدشده",enabled:"فعال",disabled:"غیرفعال",rejected:"ردشده"};
  let publicItems=[];
  let adminItems=[];
  const textNode=(tag,value,className)=>{
    const node=root.createElement(tag);
    if(className)node.className=className;
    node.textContent=value==null?"":String(value);
    return node;
  };
  const request=async(path,options={})=>{
    const token=sessionStorage.getItem(tokenKey);
    const response=await fetch(base+path,{
      ...options,
      headers:{"Content-Type":"application/json",...(token?{Authorization:"Bearer "+token}:{}),...(options.headers||{})}
    });
    const data=response.status===204?null:await response.json().catch(()=>({}));
    if(!response.ok){
      const error=new Error(data?.detail||data?.manifest||data?.status||"ارتباط با سرور ناموفق بود.");
      error.status=response.status;
      throw error;
    }
    return data;
  };
  const showMessage=(container,message,kind="info")=>{
    if(!container)return;
    const note=textNode("p",message,"api-notice");note.dataset.kind=kind;container.replaceChildren(note);
  };
  const asList=data=>Array.isArray(data)?data:(data?.results||[]);
  function renderPublic(){
    const list=$("#extensionPublicList"),search=$("#extensionSearch"),count=$("#extensionCount");
    if(!list)return;
    const q=(search?.value||"").trim().toLocaleLowerCase("fa");
    const rows=publicItems.filter(item=>[item.name,item.slug,item.description,item.publisher].join(" ").toLocaleLowerCase("fa").includes(q));
    list.replaceChildren();
    if(count)count.textContent=new Intl.NumberFormat("fa-IR").format(rows.length)+" افزونه فعال";
    if(!rows.length){list.append(textNode("p",publicItems.length?"نتیجه‌ای با این جست‌وجو پیدا نشد.":"در حال حاضر افزونه فعال و قابل نمایشی وجود ندارد.","api-empty-state"));return;}
    rows.forEach(item=>{
      const card=textNode("article","","extension-card");
      const head=textNode("div","","extension-card-head");
      head.append(textNode("h3",item.name||item.slug),textNode("span","نسخه "+(item.version||"—"),"extension-version"));
      card.append(head);
      card.append(textNode("p",item.description||"توضیحی برای این افزونه ثبت نشده است."));
      card.append(textNode("small","ناشر: "+(item.publisher||"نامشخص")));
      const caps=textNode("div","","extension-capabilities");
      (item.manifest?.capabilities||[]).forEach(cap=>caps.append(textNode("span",capabilityNames[cap]||"دسترسی تعریف‌شده")));
      if(caps.childElementCount)card.append(caps);
      list.append(card);
    });
  }
  function renderAdmin(){
    const panel=$("#extensionAdminPanel"),list=$("#extensionAdminList");
    if(!panel||!list)return;
    panel.hidden=false;
    list.replaceChildren();
    if(!adminItems.length){list.append(textNode("p","هنوز افزونه‌ای ثبت نشده است.","api-empty-state"));return;}
    adminItems.forEach(item=>{
      const row=textNode("article","","extension-admin-row"),info=textNode("div","");
      info.append(textNode("b",item.name+" · "+(statusNames[item.status]||item.status)));
      info.append(textNode("p",(item.slug||"")+" · نسخه "+(item.version||"—")+" · "+(item.publisher||"ناشر نامشخص")));
      row.append(info);
      const actions=textNode("div","","extension-admin-actions");
      const addAction=(label,decision)=>{
        const button=textNode("button",label,"btn btn-outline btn-small");
        button.type="button";button.addEventListener("click",()=>review(item.public_id,decision,button));
        actions.append(button);
      };
      if(item.status==="draft")addAction("ارسال برای بررسی","submit");
      if(item.status==="review"){addAction("تأیید","approve");addAction("رد","reject");}
      if(item.status==="approved")addAction("فعال‌سازی","enable");
      if(item.status==="enabled")addAction("غیرفعال‌سازی","disable");
      if(item.status==="disabled")addAction("فعال‌سازی مجدد","enable");
      row.append(actions);list.append(row);
    });
  }
  async function loadExtensions(){
    const list=$("#extensionPublicList");
    if(!list)return;
    if(window.IDEAFARIN_DEMO_MODE!==false){
      showMessage(list,"مرکز افزونه‌ها در پیش‌نمایش نمایشی است. برای دریافت افزونه‌های واقعی، IDEAFARIN_DEMO_MODE را پیش از بارگذاری صفحه روی false قرار بده.");
      const count=$("#extensionCount");if(count)count.textContent="حالت پیش‌نمایش";
      return;
    }
    if(!sessionStorage.getItem(tokenKey)){showMessage(list,"برای مشاهده فهرست افزونه‌های فعال، ابتدا وارد حساب شو.");return;}
    list.replaceChildren(textNode("p","در حال دریافت افزونه‌های فعال…","api-empty-state"));
    try{
      publicItems=asList(await request("/api/v1/extensions/"));
      renderPublic();
      try{
        adminItems=asList(await request("/api/v1/extensions/manage/"));
        renderAdmin();
      }catch(error){
        const panel=$("#extensionAdminPanel");if(panel)panel.hidden=true;
        if(error.status!==403&&error.status!==401)console.warn("Extension admin list:",error.message);
      }
    }catch(error){
      showMessage(list,error.status===401?"نشست معتبر نیست؛ دوباره وارد حساب شو.":"دریافت افزونه‌ها ناموفق بود: "+error.message,"error");
    }
  }
  async function review(publicId,decision,button){
    button.disabled=true;
    try{
      await request("/api/v1/extensions/"+encodeURIComponent(publicId)+"/review/",{method:"POST",body:JSON.stringify({decision})});
      await loadExtensions();
    }catch(error){window.alert(error.message);button.disabled=false;}
  }
  $("#refreshExtensions")?.addEventListener("click",loadExtensions);
  $("#extensionSearch")?.addEventListener("input",renderPublic);
  $("#extensionCreateForm")?.addEventListener("submit",async event=>{
    event.preventDefault();
    const form=event.currentTarget,data=new FormData(form),button=$('button[type="submit"]',form),message=$("#extensionCreateMessage");
    const capabilities=data.getAll("capabilities");
    const payload={
      name:String(data.get("name")||"").trim(),
      slug:String(data.get("slug")||"").trim(),
      version:String(data.get("version")||"").trim(),
      publisher:String(data.get("publisher")||"").trim(),
      description:String(data.get("description")||"").trim(),
      manifest:{api_version:"1",capabilities},
      settings_schema:{},settings:{},status:"draft"
    };
    if(!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(payload.slug)){if(message)message.textContent="شناسه باید فقط شامل حروف کوچک لاتین، عدد و خط تیره باشد.";return;}
    if(button)button.disabled=true;
    if(message)message.textContent="در حال ثبت پیش‌نویس…";
    try{
      await request("/api/v1/extensions/manage/",{method:"POST",body:JSON.stringify(payload)});
      form.reset();if(message)message.textContent="پیش‌نویس افزونه ثبت شد و هنوز فعال نیست.";
      await loadExtensions();
    }catch(error){if(message)message.textContent=error.message;}
    finally{if(button)button.disabled=false;}
  });
  window.IdeafarinModules?.register({id:"extensions",title:"مرکز افزونه‌ها",version:"1.0.0",featureFlag:"extensions.center",routes:[{id:"extensions-page",title:"مرکز افزونه‌ها",elementId:"extensions-page",nav:{group:"primary",label:"مرکز افزونه‌ها"}}]});
  const activate=()=>{if(location.hash==="#extensions-page")loadExtensions();};
  root.addEventListener("click",event=>{
    const link=event.target.closest('[data-route="extensions-page"]');
    if(link)window.setTimeout(loadExtensions,0);
  });
  window.addEventListener("hashchange",activate);
  window.addEventListener("storage",event=>{if(event.key===tokenKey)loadExtensions();});
  if(document.readyState==="loading")root.addEventListener("DOMContentLoaded",activate,{once:true});else activate();
})();
