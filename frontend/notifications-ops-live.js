(() => {
  "use strict";
  const panel=document.getElementById("notificationOpsPanel");
  if(!panel || window.IDEAFARIN_DEMO_MODE !== false) return;
  const $=selector=>panel.querySelector(selector);
  const base=(window.IDEAFARIN_API_BASE||"http://localhost:8000").replace(/\/$/,"");
  const status=$("#notificationOpsStatus"), stats=$("#notificationOpsStats"), rows=$("#notificationOpsRows");
  let loading=false, visible=false;
  const labels={pending:"در انتظار",processing:"در حال پردازش",failed:"شکست‌خورده",processed:"پردازش‌شده"};
  const fa=value=>new Intl.NumberFormat("fa-IR").format(Number(value||0));
  const date=value=>value?new Date(value).toLocaleString("fa-IR"):"—";
  function cell(text){const td=document.createElement("td");td.textContent=String(text??"—");return td;}
  function showMessage(message,isError=false){status.textContent=message;status.dataset.state=isError?"error":"normal";}
  async function load(){
    if(loading || !visible) return;
    const token=sessionStorage.getItem("ideafarin_access");
    if(!token){panel.hidden=true;return;}
    loading=true;const refresh=$("#refreshEventOps");if(refresh)refresh.disabled=true;
    showMessage("در حال دریافت اطلاعات فعالیت‌ها…");
    const query=new URLSearchParams({status:$("#notificationOpsFilter").value,limit:$("#notificationOpsLimit").value});
    try{
      const response=await fetch(base+"/api/v1/events/?"+query.toString(),{headers:{Authorization:"Bearer "+token,Accept:"application/json"}});
      const data=await response.json().catch(()=>({}));
      if(response.status===403 || response.status===401){panel.hidden=true;return;}
      if(!response.ok)throw new Error(data.detail||"دریافت اطلاعات فعالیت‌ها ناموفق بود.");
      panel.hidden=false;
      stats.replaceChildren();
      const names={total:"کل فعالیت‌ها",pending:"در انتظار",processing:"در حال پردازش",failed:"شکست‌خورده",processed:"پردازش‌شده"};
      Object.entries(names).forEach(([key,label])=>{
        const item=document.createElement("article");item.className="notification-ops-stat";
        const value=document.createElement("b");value.textContent=fa(data.counts?.[key]);
        const caption=document.createElement("small");caption.textContent=label;
        item.append(value,caption);stats.append(item);
      });
      rows.replaceChildren();
      if(!Array.isArray(data.events)||!data.events.length){
        const tr=document.createElement("tr"),td=cell("برای این فیلتر فعالیتی وجود ندارد.");td.colSpan=5;tr.append(td);rows.append(tr);
      }else data.events.forEach(event=>{
        const tr=document.createElement("tr");
        tr.append(cell(event.event_type));
        const statusCell=cell(event.processed_at?"پردازش‌شده":event.failed_at?"شکست‌خورده":event.locked_until&&new Date(event.locked_until)>new Date()?"در حال پردازش":"در انتظار");
        tr.append(statusCell,cell(fa(event.attempts)+" / "+fa(event.max_attempts)),cell(date(event.created_at)),cell(event.processed_at?date(event.processed_at):event.failed_at?date(event.failed_at):event.locked_until?date(event.locked_until):date(event.available_at)));
        rows.append(tr);
      });
      showMessage(fa(data.events?.length)+" فعالیت در این فهرست نمایش داده می‌شود.");
    }catch(error){showMessage(error.message,true);}
    finally{loading=false;if(refresh)refresh.disabled=false;}
  }
  function activate(){
    visible=location.hash==="#notifications-page" || document.querySelector('[data-page="notifications-page"].active')!==null;
    if(visible && !panel.hidden) load();
    else if(visible && sessionStorage.getItem("ideafarin_access")){panel.hidden=false;load();}
  }
  $("#refreshEventOps")?.addEventListener("click",load);
  $("#notificationOpsFilter")?.addEventListener("change",load);
  $("#notificationOpsLimit")?.addEventListener("change",load);
  window.addEventListener("hashchange",activate);
  window.addEventListener("ideafarin:route-changed",activate);
  window.addEventListener("ideafarin:authenticated",activate);
  document.addEventListener("visibilitychange",()=>{if(!document.hidden)activate();});
  activate();
})();