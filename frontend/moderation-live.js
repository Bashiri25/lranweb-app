(() => {
  "use strict";
  const $ = selector => document.querySelector(selector);
  const api = path => window.IdeafarinMessagingApi?.api
    ? window.IdeafarinMessagingApi.api(path)
    : Promise.reject(new Error("سرویس گفتگو هنوز آماده نیست."));
  const panel = $("#moderationManagerPanel");
  if (!panel) return;
  const status = message => { const el=$("#moderationManagerStatus"); if(el) el.textContent=message||""; };
  const make = (tag, text, className) => {
    const element=document.createElement(tag);
    if(text!==undefined&&text!==null) element.textContent=String(text);
    if(className) element.className=className;
    return element;
  };
  let selectedCase=null, evidenceOffset=0, evidenceHasMore=false;

  function renderCases(items) {
    const root=$("#moderationCaseList");
    root.replaceChildren();
    if(!items.length){root.append(make("p","پرونده گزارش‌شده‌ای برای نمایش وجود ندارد.","muted"));return;}
    items.forEach(item=>{
      const button=make("button","");
      button.type="button";
      button.className="moderation-case-item"+(selectedCase?.public_id===item.public_id?" active":"");
      button.append(make("b",item.subject||"گزارش تخلف"));
      button.append(make("small",(item.priority==="urgent"?"فوری":"مهم")+" · "+(item.status||"جدید")));
      button.append(make("small",(item.description||"").slice(0,110)));
      button.addEventListener("click",()=>openCase(item));
      root.append(button);
    });
  }

  async function loadQueue() {
    if(!window.IdeafarinMessagingApi?.api||!sessionStorage.getItem("ideafarin_access")) {
      panel.hidden=true;return;
    }
    try {
      const data=await window.IdeafarinMessagingApi.api("/api/v1/support/moderation/cases/?limit=100&offset=0");
      panel.hidden=false;
      renderCases(data.results||[]);
      status(data.pagination?.total ? "پرونده‌های گزارش‌شده؛ برای بررسی، یک پرونده را انتخاب کن." : "گزارش بازی وجود ندارد.");
      if(selectedCase) {
        const updated=(data.results||[]).find(row=>row.public_id===selectedCase.public_id);
        if(updated) selectedCase=updated;
      }
    } catch(error) {
      if(error.status===403||error.status===401){panel.hidden=true;return;}
      panel.hidden=true;
    }
  }

  async function loadEvidence(ticketId, offset=0, append=false) {
    const data=await window.IdeafarinMessagingApi.api(
      "/api/v1/support/tickets/"+ticketId+"/evidence/?limit=100&offset="+offset
    );
    const root=$("#moderationEvidenceMessages");
    if(!append) root.replaceChildren();
    if(!append && data.conversation_snapshot?.messages?.length) {
      root.append(make("h4","تصویر گفتگو هنگام ثبت گزارش"));
      if(data.conversation_snapshot.truncated) {
        root.append(make("small","به‌دلیل طول گفتگو، فقط بخشی از پیام‌ها ذخیره شده است."));
      }
      data.conversation_snapshot.messages.forEach(message=>{
        const row=make("article","");
        row.className="moderation-evidence-message"+(message.public_id===data.reported_message_id?" reported":"");
        row.append(make("b",message.sender_name+(message.public_id===data.reported_message_id?" · پیام گزارش‌شده":"")));
        row.append(make("p",message.body));
        row.append(make("small",new Date(message.created_at).toLocaleString("fa-IR")+(message.deleted_at?" · در زمان گزارش حذف‌شده":message.edited_at?" · پیش از گزارش ویرایش‌شده":"")));
        root.append(row);
      });
      root.append(make("h4","وضعیت فعلی گفتگو"));
    } else if(!append && data.reported_message_snapshot) {
      const snapshot=make("article","");
      snapshot.className="moderation-evidence-message reported";
      snapshot.append(make("b","نسخه ثبت‌شده هنگام گزارش"));
      snapshot.append(make("p",data.reported_message_snapshot.body));
      snapshot.append(make("small",data.reported_message_snapshot.sender_name+" · "+new Date(data.reported_message_snapshot.created_at).toLocaleString("fa-IR")));
      root.append(snapshot);
    }
    (data.messages||[]).forEach(message=>{
      const row=make("article","");
      row.className="moderation-evidence-message"+(message.is_reported_message?" reported":"");
      row.append(make("b",message.sender_name+(message.is_reported_message?" · پیام گزارش‌شده":"")));
      row.append(make("p",message.body));
      row.append(make("small",new Date(message.created_at).toLocaleString("fa-IR")+(message.is_deleted?" · حذف‌شده":message.edited_at?" · ویرایش‌شده":"")));
      root.append(row);
    });
    const participants=$("#moderationEvidenceMeta");
    if(!append) {
      participants.replaceChildren();
      if(data.conversation_snapshot?.participants?.length) {
        participants.append(make("b","اعضای زمان ثبت گزارش"));
        data.conversation_snapshot.participants.forEach(person=>{
          participants.append(make("span",person.display_name+(person.is_active?"":" · در آن زمان خارج‌شده")));
        });
        if(data.conversation_snapshot.participants_truncated) {
          participants.append(make("small","فهرست اعضای زمان گزارش محدود شده است ("+data.conversation_snapshot.participant_count+" عضو)."));
        }
      }
      participants.append(make("b","اعضای فعلی گفتگو"));
      (data.participants||[]).forEach(person=>{
        participants.append(make("span",person.display_name+(person.is_active?"":" · خارج‌شده")));
      });
      if(!(data.participants||[]).length) participants.append(make("span","فهرست اعضا در دسترس نیست."));
    }
    evidenceOffset=offset+(data.messages||[]).length;
    evidenceHasMore=Boolean(data.pagination?.has_more);
    $("#loadMoreModerationMessages").hidden=!evidenceHasMore;
  }

  async function openCase(item) {
    selectedCase=item;
    renderCases((await window.IdeafarinMessagingApi.api("/api/v1/support/moderation/cases/?limit=100&offset=0")).results||[]);
    $("#moderationCaseDetail").hidden=false;
    $("#moderationCaseTitle").textContent=item.subject||"پرونده گزارش";
    $("#moderationCaseReason").textContent="شرح گزارش: "+(item.description||"بدون توضیح");
    const form=$("#moderationDecisionForm");
    form.elements.decision.value=item.report_evidence?.decision||"no_violation";
    form.elements.decision_note.value=item.report_evidence?.decision_note||"";
    form.elements.status.value=item.status==="open"?"in_progress":(item.status==="closed"?"closed":"resolved");
    status("در حال دریافت مستندات خصوصی پرونده…");
    try {
      await loadEvidence(item.public_id,0,false);
      status("مستندات پرونده بارگذاری شد. مشاهده این گفتگو در سابقه دسترسی مدیر ثبت می‌شود.");
    } catch(error) { status(error.message); }
  }

  document.addEventListener("submit",async event=>{
    const form=event.target;
    if(form.id!=="moderationDecisionForm"||!selectedCase)return;
    event.preventDefault();
    const button=form.querySelector('button[type="submit"]');
    button.disabled=true;
    try {
      const body={
        decision:form.elements.decision.value,
        decision_note:form.elements.decision_note.value,
        status:form.elements.status.value,
      };
      const result=await window.IdeafarinMessagingApi.api(
        "/api/v1/support/tickets/"+selectedCase.public_id+"/manage/",
        {method:"PATCH",body:JSON.stringify(body)}
      );
      selectedCase=result;
      status("رأی ثبت شد و نتیجه برای گزارش‌دهنده اعلان شد.");
      await loadQueue();
      await openCase(result);
    } catch(error) { status(error.message); }
    finally { button.disabled=false; }
  },true);

  document.addEventListener("click",async event=>{
    if(event.target.closest("#refreshModerationCases")){await loadQueue();return;}
    if(event.target.closest("#loadMoreModerationMessages")&&selectedCase&&evidenceHasMore){
      const button=$("#loadMoreModerationMessages");button.disabled=true;
      try{await loadEvidence(selectedCase.public_id,evidenceOffset,true);}
      catch(error){status(error.message);}
      finally{button.disabled=false;}
    }
  });

  window.addEventListener("ideafarin:authenticated",loadQueue);
  window.addEventListener("ideafarin:load-messages",loadQueue);
  document.addEventListener("click",event=>{
    if(event.target.closest('[data-route="messages-page"],[data-route-link="messages-page"]')) loadQueue();
  });
  if(location.hash==="#messages-page") loadQueue();
})();
