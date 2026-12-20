(() => {
  "use strict";
  const $ = selector => document.querySelector(selector);
  const api = (path, options) => window.IdeafarinMessagingApi?.api
    ? window.IdeafarinMessagingApi.api(path, options)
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

  async function loadAppeals() {
    if(!window.IdeafarinMessagingApi?.api||!sessionStorage.getItem("ideafarin_access")) return;
    const userPanel=$("#moderationAppealUserPanel"), managerPanel=$("#moderationAppealManagerPanel");
    try {
      const data=await api("/api/v1/support/moderation/appeals/");
      const eligible=data.eligible_tickets||[], mine=data.results||[];
      const isManager=!Object.prototype.hasOwnProperty.call(data,"eligible_tickets");
      if(isManager) {
        if(userPanel) userPanel.hidden=true;
        if(managerPanel) managerPanel.hidden=false;
        renderAppealQueue(mine);
      } else {
        if(managerPanel) managerPanel.hidden=true;
        if(userPanel) userPanel.hidden=!(eligible.length||mine.length);
        renderEligibleAppeals(eligible,mine);
      }
    } catch(error) {
      if(userPanel) userPanel.hidden=true;
      if(managerPanel) managerPanel.hidden=true;
    }
  }

  function renderEligibleAppeals(eligible,mine) {
    const root=$("#moderationAppealEligible"), history=$("#moderationMyAppeals");
    if(!root||!history) return;
    root.replaceChildren();history.replaceChildren();
    if(eligible.length) {
      root.append(make("h3","رأی‌های قابل اعتراض"));
      eligible.forEach(ticket=>{
        const card=make("article","");card.className="moderation-appeal-card";
        card.append(make("b",ticket.decision==="warning"?"اخطار ثبت‌شده":"حذف محتوای گزارش‌شده"));
        card.append(make("p",ticket.decision_note||"بدون توضیح"));
        card.append(make("small","زمان رأی: "+new Date(ticket.decided_at).toLocaleString("fa-IR")));
        const form=make("form","");form.className="moderation-appeal-form";form.dataset.ticketId=ticket.ticket_id;
        const label=make("label","شرح اعتراض (حداقل ۲۰ نویسه)");
        const textarea=make("textarea","");textarea.name="body";textarea.required=true;textarea.minLength=20;textarea.maxLength=3000;textarea.rows=3;
        label.append(textarea);
        const button=make("button","ثبت درخواست بررسی دوباره");button.type="submit";button.className="btn btn-outline";
        form.append(label,button);card.append(form);root.append(card);
      });
    } else root.append(make("p","در حال حاضر رأی قابل اعتراضی برای حساب تو وجود ندارد.","muted"));
    if(mine.length) {
      history.append(make("h3","درخواست‌های قبلی من"));
      mine.forEach(item=>{
        const card=make("article","");card.className="moderation-appeal-card";
        const state={pending:"در انتظار بررسی",confirmed:"رأی قبلی تأیید شد",overturned:"رأی قبلی نقض شد"}[item.status]||item.status;
        card.append(make("b",state));card.append(make("p",item.body));
        if(item.review_note) card.append(make("small","نتیجه: "+item.review_note));
        history.append(card);
      });
    }
  }

  function renderAppealQueue(items) {
    const root=$("#moderationAppealQueue");if(!root)return;root.replaceChildren();
    if(!items.length){root.append(make("p","اعتراض در انتظار رسیدگی وجود ندارد.","muted"));return;}
    items.forEach(item=>{
      const card=make("article","");card.className="moderation-appeal-card";
      card.append(make("h3",item.appellant_name+" · "+(item.reported_user_name||"کاربر گزارش‌شده")));
      card.append(make("p","رأی اولیه: "+(item.original_decision==="warning"?"اخطار":"حذف محتوا")));
      card.append(make("p","دلیل رأی اولیه: "+(item.original_decision_note||"—")));
      card.append(make("p","شرح اعتراض: "+item.body));
      card.append(make("small","دسته گزارش: "+(item.report_category||"سایر")));
      const form=make("form","");form.className="moderation-appeal-review-form";form.dataset.appealId=item.public_id;
      const outcomeLabel=make("label","نتیجه رسیدگی"), select=make("select","");
      select.name="outcome";
      [["confirmed","تأیید رأی قبلی"],["overturned","نقض رأی قبلی"]].forEach(([value,label])=>{const option=make("option",label);option.value=value;select.append(option);});
      outcomeLabel.append(select);
      const noteLabel=make("label","دلیل تصمیم"), textarea=make("textarea","");
      textarea.name="review_note";textarea.required=true;textarea.minLength=3;textarea.maxLength=3000;textarea.rows=3;noteLabel.append(textarea);
      const button=make("button","ثبت نتیجه رسیدگی");button.type="submit";button.className="btn btn-glow";
      form.append(outcomeLabel,noteLabel,button);card.append(form);root.append(card);
    });
  }

  async function loadAccountSanctions() {
    if(!window.IdeafarinMessagingApi?.api||!sessionStorage.getItem("ideafarin_access")) return;
    const managerPanel=$("#accountSanctionManagerPanel"), userPanel=$("#accountSanctionUserPanel");
    try {
      const queue=await api("/api/v1/support/moderation/sanctions/?status=pending");
      if(managerPanel) managerPanel.hidden=false;
      if(userPanel) userPanel.hidden=true;
      renderSanctionQueue(queue.results||[]);
      const appeals=await api("/api/v1/support/moderation/sanctions/appeals/");
      renderSanctionAppealQueue(appeals.results||[]);
    } catch(managerError) {
      if(managerPanel) managerPanel.hidden=true;
      try {
        const data=await api("/api/v1/support/moderation/sanctions/appeals/");
        const sanctions=data.active_sanctions||[], appeals=data.appeals||[];
        if(userPanel) userPanel.hidden=!(sanctions.length||appeals.length);
        renderUserSanctions(sanctions,appeals);
      } catch(userError) {
        if(userPanel) userPanel.hidden=true;
      }
    }
  }

  function renderSanctionQueue(items) {
    const root=$("#accountSanctionQueue");if(!root)return;root.replaceChildren();
    if(!items.length){root.append(make("p","درخواست منتظر تأیید وجود ندارد.","muted"));return;}
    items.forEach(item=>{
      const card=make("article","");card.className="moderation-appeal-card";
      card.append(make("h3",item.target_user_name+" · "+(item.kind==="temporary"?"محدودیت موقت":"مسدودسازی دائمی")));
      card.append(make("p",item.reason));
      card.append(make("small","ثبت‌کننده: "+item.requested_by+" · پایان: "+(item.expires_at?new Date(item.expires_at).toLocaleString("fa-IR"):"بدون تاریخ انقضا")));
      const actions=make("div","");actions.className="sanction-review-actions";
      [["approve","تأیید مدیر دوم"],["reject","رد درخواست"]].forEach(([decision,label])=>{
        const button=make("button",label);button.type="button";button.className="btn "+(decision==="approve"?"btn-glow":"btn-outline");
        button.dataset.sanctionAction=decision;button.dataset.sanctionId=item.public_id;actions.append(button);
      });
      card.append(actions);root.append(card);
    });
  }

  function renderSanctionAppealQueue(items) {
    const root=$("#accountSanctionAppealQueue");if(!root)return;root.replaceChildren();
    if(!items.length){root.append(make("p","اعتراض در انتظار رسیدگی وجود ندارد.","muted"));return;}
    items.forEach(item=>{
      const card=make("article","");card.className="moderation-appeal-card";
      card.append(make("h3",item.target_user_name+" · "+(item.kind==="temporary"?"محدودیت موقت":"مسدودسازی دائمی")));
      card.append(make("p","دلیل محدودیت: "+item.reason));
      card.append(make("p","شرح اعتراض: "+item.body));
      const form=make("form","");form.className="account-sanction-appeal-review-form";form.dataset.appealId=item.public_id;
      const select=make("select","");select.name="outcome";
      [["upheld","تأیید محدودیت"],["overturned","لغو محدودیت"]].forEach(([value,label])=>{const option=make("option",label);option.value=value;select.append(option);});
      const label=make("label","نتیجه رسیدگی");label.append(select);
      const note=make("textarea","");note.name="review_note";note.required=true;note.minLength=3;note.maxLength=3000;note.rows=3;
      const noteLabel=make("label","دلیل تصمیم");noteLabel.append(note);
      const button=make("button","ثبت نتیجه اعتراض");button.type="submit";button.className="btn btn-glow";
      form.append(label,noteLabel,button);card.append(form);root.append(card);
    });
  }

  function renderUserSanctions(sanctions,appeals) {
    const root=$("#accountSanctionUserStatus"), history=$("#accountSanctionUserAppeals");
    if(!root||!history)return;root.replaceChildren();history.replaceChildren();
    sanctions.forEach(item=>{
      const card=make("article","");card.className="moderation-appeal-card";
      card.append(make("b",item.kind==="temporary"?"محدودیت موقت حساب":"مسدودسازی دائمی حساب"));
      card.append(make("p","دلیل ثبت‌شده: "+item.reason));
      card.append(make("small",item.expires_at?"پایان محدودیت: "+new Date(item.expires_at).toLocaleString("fa-IR"):"این محدودیت تاریخ پایان ندارد."));
      const form=make("form","");form.className="account-sanction-appeal-form";form.dataset.sanctionId=item.public_id;
      const textarea=make("textarea","");textarea.name="body";textarea.required=true;textarea.minLength=20;textarea.maxLength=3000;textarea.rows=3;
      const label=make("label","شرح اعتراض (۲۰ تا ۳۰۰۰ نویسه)");label.append(textarea);
      const button=make("button","ثبت اعتراض");button.type="submit";button.className="btn btn-outline";
      form.append(label,button);card.append(form);root.append(card);
    });
    if(!sanctions.length)root.append(make("p","محدودیت فعالی برای حساب ثبت نشده است.","muted"));
    if(appeals.length){
      history.append(make("h3","سوابق اعتراض"));
      appeals.forEach(item=>{
        const card=make("article","");card.className="moderation-appeal-card";
        const label={pending:"در انتظار بررسی",upheld:"محدودیت تأیید شد",overturned:"محدودیت لغو شد"}[item.status]||item.status;
        card.append(make("b",label));card.append(make("p",item.body));
        if(item.review_note)card.append(make("small",item.review_note));
        history.append(card);
      });
    }
  }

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
    if(form.id==="accountSanctionCreateForm") {
      event.preventDefault();const button=form.querySelector('button[type="submit"]');button.disabled=true;
      const message=$("#accountSanctionManagerStatus");
      const payload={target_user_id:form.elements.target_user_id.value.trim(),kind:form.elements.kind.value,reason:form.elements.reason.value.trim()};
      if(payload.kind==="temporary")payload.duration_days=Number(form.elements.duration_days.value);
      try {
        await api("/api/v1/support/moderation/sanctions/",{method:"POST",body:JSON.stringify(payload)});
        if(message)message.textContent="درخواست ثبت شد؛ تا تأیید مدیر دوم محدودیتی اعمال نمی‌شود.";
        form.reset();await loadAccountSanctions();
      } catch(error){if(message)message.textContent=error.message;}
      finally{button.disabled=false;}
      return;
    }
    if(form.matches(".account-sanction-appeal-form")) {
      event.preventDefault();const button=form.querySelector('button[type="submit"]');button.disabled=true;
      try {
        await api("/api/v1/support/moderation/sanctions/appeals/",{method:"POST",body:JSON.stringify({sanction_id:form.dataset.sanctionId,body:form.elements.body.value})});
        const root=$("#accountSanctionUserStatus");if(root)root.prepend(make("p","اعتراض ثبت شد؛ امکان استفاده از سایر بخش‌ها تا تعیین نتیجه همچنان محدود است.","muted"));
        await loadAccountSanctions();
      } catch(error){const root=$("#accountSanctionUserStatus");if(root)root.prepend(make("p",error.message,"form-message"));}
      finally{button.disabled=false;}
      return;
    }
    if(form.matches(".account-sanction-appeal-review-form")) {
      event.preventDefault();const button=form.querySelector('button[type="submit"]');button.disabled=true;
      const message=$("#accountSanctionManagerStatus");
      try {
        await api("/api/v1/support/moderation/sanctions/appeals/"+form.dataset.appealId+"/review/",{method:"PATCH",body:JSON.stringify({outcome:form.elements.outcome.value,review_note:form.elements.review_note.value})});
        if(message)message.textContent="نتیجه اعتراض ثبت شد.";
        await loadAccountSanctions();
      } catch(error){if(message)message.textContent=error.message;}
      finally{button.disabled=false;}
      return;
    }
    if(form.matches(".moderation-appeal-form")) {
      event.preventDefault();const button=form.querySelector('button[type="submit"]');button.disabled=true;
      const message=$("#moderationAppealUserStatus");
      try {
        await api("/api/v1/support/moderation/appeals/",{method:"POST",body:JSON.stringify({ticket_id:form.dataset.ticketId,body:form.elements.body.value})});
        if(message) message.textContent="اعتراض ثبت شد و برای مدیران ارسال شد.";
        await loadAppeals();
      } catch(error) {if(message)message.textContent=error.message;}
      finally {button.disabled=false;}
      return;
    }
    if(form.matches(".moderation-appeal-review-form")) {
      event.preventDefault();const button=form.querySelector('button[type="submit"]');button.disabled=true;
      const message=$("#moderationAppealManagerStatus");
      try {
        await api("/api/v1/support/moderation/appeals/"+form.dataset.appealId+"/review/",{method:"PATCH",body:JSON.stringify({outcome:form.elements.outcome.value,review_note:form.elements.review_note.value})});
        if(message)message.textContent="نتیجه اعتراض ثبت و به طرف‌های مرتبط اعلان شد.";
        await loadAppeals();
      } catch(error) {if(message)message.textContent=error.message;}
      finally {button.disabled=false;}
      return;
    }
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
    if(event.target.closest("#refreshAccountSanctions")){await loadAccountSanctions();return;}
    const sanctionAction=event.target.closest("[data-sanction-action]");
    if(sanctionAction) {
      sanctionAction.disabled=true;
      const message=$("#accountSanctionManagerStatus");
      try {
        const decision=sanctionAction.dataset.sanctionAction;
        await api("/api/v1/support/moderation/sanctions/"+sanctionAction.dataset.sanctionId+"/review/",{method:"POST",body:JSON.stringify({decision})});
        if(message)message.textContent=decision==="approve"?"محدودیت پس از تأیید دوم اعمال شد.":"درخواست محدودسازی رد شد.";
        await loadAccountSanctions();
      } catch(error){if(message)message.textContent=error.message;}
      finally{sanctionAction.disabled=false;}
      return;
    }
    if(event.target.closest("#refreshModerationCases")){await loadQueue();return;}
    if(event.target.closest("#refreshModerationAppeals")){await loadAppeals();return;}
    if(event.target.closest("#loadMoreModerationMessages")&&selectedCase&&evidenceHasMore){
      const button=$("#loadMoreModerationMessages");button.disabled=true;
      try{await loadEvidence(selectedCase.public_id,evidenceOffset,true);}
      catch(error){status(error.message);}
      finally{button.disabled=false;}
    }
  });

  window.addEventListener("ideafarin:authenticated",()=>{loadQueue();loadAppeals();loadAccountSanctions();});
  window.addEventListener("ideafarin:load-messages",()=>{loadQueue();loadAppeals();loadAccountSanctions();});
  document.addEventListener("click",event=>{
    if(event.target.closest('[data-route="messages-page"],[data-route-link="messages-page"]')) {loadQueue();loadAppeals();loadAccountSanctions();}
    if(event.target.closest('[data-route="profile-page"],[data-route-link="profile-page"]')) loadAccountSanctions();
  });
  if(location.hash==="#messages-page") {loadQueue();loadAppeals();loadAccountSanctions();}
  if(location.hash==="#profile-page") loadAccountSanctions();
})();
