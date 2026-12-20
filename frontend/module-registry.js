(() => {
  "use strict";
  const modules=new Map(),routes=new Map(),featureFlags=new Map(),mounted=new Set();
  let context={permissions:[],featureFlags:{}};
  const idPattern=/^[a-z][a-z0-9-]{1,63}$/;
  const hasPermission=p=>!p||(Array.isArray(context.permissions)&&context.permissions.includes(p));
  const featureEnabled=f=>!f||(context.featureFlags?.[f]!==false&&featureFlags.get(f)!==false);
  const enabled=m=>m.enabled!==false&&featureEnabled(m.featureFlag);
  function register(input){
    if(!input||typeof input!=="object"||!idPattern.test(input.id||""))throw new TypeError("شناسه ماژول معتبر نیست.");
    if(modules.has(input.id))throw new Error("شناسه ماژول تکراری است.");
    if(!Array.isArray(input.routes)||!input.routes.length)throw new TypeError("ماژول باید حداقل یک مسیر داشته باشد.");
    const module={id:input.id,title:String(input.title||input.id),version:String(input.version||"1.0.0"),enabled:input.enabled!==false,featureFlag:input.featureFlag||null,permissions:Array.isArray(input.permissions)?input.permissions.slice():[],routes:[]};
    const localRouteIds=new Set();
    input.routes.forEach(route=>{
      if(!route||!idPattern.test(route.id||"")||routes.has(route.id)||localRouteIds.has(route.id))throw new TypeError("شناسه مسیر نامعتبر یا تکراری است.");
      localRouteIds.add(route.id);
      if(typeof route.title!=="string"||!route.title.trim())throw new TypeError("عنوان مسیر الزامی است.");
      if(route.render!==undefined&&typeof route.render!=="function")throw new TypeError("render باید تابع باشد.");
      if(route.mount!==undefined&&typeof route.mount!=="function")throw new TypeError("mount باید تابع باشد.");
      if(route.onEnter!==undefined&&typeof route.onEnter!=="function")throw new TypeError("onEnter باید تابع باشد.");
      module.routes.push({id:route.id,title:route.title,elementId:route.elementId||route.id,nav:route.nav||null,permission:route.permission||null,featureFlag:route.featureFlag||null,render:route.render||null,mount:route.mount||null,onEnter:route.onEnter||null});
    });
    modules.set(module.id,module);
    module.routes.forEach(route=>routes.set(route.id,{...route,moduleId:module.id}));
    syncNavigation();
    window.dispatchEvent(new CustomEvent("ideafarin:module-registered",{detail:{id:module.id}}));
    return Object.freeze({id:module.id,version:module.version});
  }
  function canAccess(id){
    const route=routes.get(id);if(!route)return false;
    const module=modules.get(route.moduleId);
    return !!module&&enabled(module)&&featureEnabled(route.featureFlag)&&hasPermission(route.permission)&&module.permissions.every(hasPermission);
  }
  function getPageTitles(){const result={};routes.forEach((route,id)=>{if(canAccess(id))result[id]=route.title;});return result;}
  function syncNavigation(){
    ["primary","secondary"].forEach(group=>{
      const slot=document.querySelector('[data-module-nav="'+group+'"]');if(!slot)return;
      slot.replaceChildren();
      routes.forEach(route=>{
        if(!route.nav||route.nav.group!==group||!canAccess(route.id))return;
        const link=document.createElement("a");link.href="#"+route.id;link.dataset.route=route.id;link.textContent=route.nav.label||route.title;slot.append(link);
      });
    });
  }
  async function mountRoute(id){
    const route=routes.get(id);if(!route||!canAccess(id))return false;
    let element=document.getElementById(route.elementId);
    if(!element&&route.render){
      const host=document.querySelector("#modulePageHost, .main-content");if(!host)return false;
      element=document.createElement("section");element.className="page-view";element.dataset.page=id;element.id=route.elementId;host.append(element);
    }
    if(!element)return false;
    element.classList.add("page-view");element.dataset.page=id;
    if(!mounted.has(id)){
      if(route.render){const output=await route.render({element,api,context:{...context}});if(output instanceof Node&&output!==element)element.append(output);}
      if(route.mount)await route.mount({element,api,context:{...context}});
      mounted.add(id);
    }
    if(route.onEnter)await route.onEnter({element,api,context:{...context}});
    element.classList.add("active");
    return true;
  }
  function api(path,options={}){
    const base=(window.IDEAFARIN_API_BASE||"http://localhost:8000").replace(/\/$/,"");
    const token=sessionStorage.getItem("ideafarin_access");
    return fetch(base+path,{...options,headers:{...(token?{Authorization:"Bearer "+token}:{}),...(options.headers||{})}});
  }
  function setContext(next={}){context={permissions:Array.isArray(next.permissions)?next.permissions.slice():[],featureFlags:next.featureFlags&&typeof next.featureFlags==="object"?{...next.featureFlags}:{}};syncNavigation();window.dispatchEvent(new CustomEvent("ideafarin:module-context-changed"));}
  function setFeatureFlag(name,value){if(!idPattern.test(name)||typeof value!=="boolean")throw new TypeError("تنظیم قابلیت نامعتبر است.");featureFlags.set(name,value);syncNavigation();}
  function list(){return Array.from(modules.values()).map(m=>({id:m.id,title:m.title,version:m.version,enabled:enabled(m),routes:m.routes.map(r=>r.id)}));}
  window.IdeafarinModules=Object.freeze({register,canAccess,getPageTitles,syncNavigation,mountRoute,setContext,setFeatureFlag,list});
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",syncNavigation,{once:true});else syncNavigation();
})();
