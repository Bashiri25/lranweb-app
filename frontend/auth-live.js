(() => {
  "use strict";
  // حالت پیش‌نمایش باید کاملاً محلی بماند؛ listenerهای API در این حالت نصب نمی‌شوند.
  if (window.IDEAFARIN_DEMO_MODE !== false) return;
  const base=(window.IDEAFARIN_API_BASE||"http://localhost:8000").replace(/\/$/,"");
  const tokenKey="ideafarin_access", refreshKey="ideafarin_refresh";
  const request=async(path,options={})=>{
    const response=await fetch(base+path,{...options,headers:{"Content-Type":"application/json",...(options.headers||{})}});
    const data=response.status===204?null:await response.json().catch(()=>({}));
    if(!response.ok){const error=new Error(data?.detail||data?.non_field_errors?.[0]||Object.values(data||{}).flat().join(" ")||"درخواست ناموفق بود.");error.status=response.status;throw error;}
    return data;
  };
  document.addEventListener("submit",async event=>{
    const form=event.target;
    if(form.id!=="loginForm"&&form.id!=="registrationForm")return;
    event.preventDefault();event.stopImmediatePropagation();
    const data=new FormData(form),message=document.getElementById(form.id==="loginForm"?"loginMessage":"registrationMessage");
    const button=form.querySelector("button[type=submit]");if(button)button.disabled=true;
    try{
      if(form.id==="loginForm"){
        const result=await request("/api/v1/auth/token/",{method:"POST",body:JSON.stringify({username:String(data.get("username")||"").trim(),password:String(data.get("password")||"")})});
        sessionStorage.setItem(tokenKey,result.access);sessionStorage.setItem(refreshKey,result.refresh);
        const name=document.getElementById("profileName");if(name)name.textContent="حساب فعال";
        const login=document.getElementById("loginButton");if(login)login.textContent="خروج";
        document.getElementById("loginModal").hidden=true;form.reset();
        window.location.hash="#messages-page";
        document.querySelectorAll(".page-view").forEach(v=>v.classList.toggle("active",v.dataset.page==="messages-page"));
        document.querySelectorAll("[data-route]").forEach(a=>a.classList.toggle("active",a.dataset.route==="messages-page"));
        window.dispatchEvent(new CustomEvent("ideafarin:load-messages"));
      }else{
        const payload={username:String(data.get("username")||"").trim(),password:String(data.get("password")||""),display_name:String(data.get("display_name")||"").trim(),phone_number:String(data.get("phone_number")||"").trim(),email:String(data.get("email")||"").trim()};
        await request("/api/v1/accounts/register/",{method:"POST",body:JSON.stringify(payload)});
        form.reset();message.textContent="حساب ساخته شد. اکنون با نام کاربری و رمز عبور وارد شو.";
      }
    }catch(error){if(message)message.textContent=error.message;}
    finally{if(button)button.disabled=false;}
  },true);
  document.addEventListener("click",async event=>{
    const button=event.target.closest("#loginButton");
    if(!button||!sessionStorage.getItem(tokenKey))return;
    event.preventDefault();event.stopImmediatePropagation();
    const refresh=sessionStorage.getItem(refreshKey);
    try{if(refresh)await request("/api/v1/accounts/logout/",{method:"POST",headers:{Authorization:"Bearer "+sessionStorage.getItem(tokenKey)},body:JSON.stringify({refresh})});}catch(error){console.warn("Server logout:",error.message);}
    sessionStorage.removeItem(tokenKey);sessionStorage.removeItem(refreshKey);sessionStorage.removeItem("ideafarin_demo_user");window.location.reload();
  },true);
})();