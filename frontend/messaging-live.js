(() => {
  "use strict";
  const base=(window.IDEAFARIN_API_BASE||"http://localhost:8000").replace(/\/$/,"");
  const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s));
  const token=()=>sessionStorage.getItem("ideafarin_access");
  const node=(tag,value,className)=>{const el=document.createElement(tag);if(className)el.className=className;el.textContent=value??"";return el;};
  const api=async(path,options={})=>{
    if(!token()||token()==="local-demo-session")throw new Error("برای استفاده از گپ‌های واقعی، ابتدا با حساب سرور وارد شو.");
    const send=()=>fetch(base+path,{...options,headers:{"Content-Type":"application/json",Authorization:"Bearer "+token(),...(options.headers||{})}});
    let response=await send();
    if(response.status===401&&sessionStorage.getItem("ideafarin_refresh")){
      const refreshed=await fetch(base+"/api/v1/auth/token/refresh/",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({refresh:sessionStorage.getItem("ideafarin_refresh")})});
      const tokens=await refreshed.json().catch(()=>({}));
      if(refreshed.ok&&tokens.access){sessionStorage.setItem("ideafarin_access",tokens.access);if(tokens.refresh)sessionStorage.setItem("ideafarin_refresh",tokens.refresh);response=await send();}
    }
    const data=response.status===204?null:await response.json().catch(()=>({}));
    if(!response.ok){const error=new Error(data?.detail||data?.non_field_errors?.[0]||Object.values(data||{}).flat().join(" ")||"عملیات ناموفق بود.");error.status=response.status;throw error;}
    return data;
  };
  window.IdeafarinMessagingApi = { api };
  let conversations=[],activeId=null,currentUserId=null,activeConversation=null;
  const status=message=>{const el=$("#liveMessagingStatus");if(el)el.textContent=message||"";};
  const listOf=data=>Array.isArray(data)?data:(data?.results||[]);
  const isGroup=c=>c.conversation_type==="group";
  const displayTitle=c=>{
    if(c.title)return c.title;
    const other=(c.participants||[]).find(p=>p.user_id!==currentUserId);
    return other?.display_name||"گفتگوی خصوصی";
  };
  function renderCommunityGroups(items){
    const root=$("#communityGroupDirectory");if(!root)return;
    root.replaceChildren();
    if(!items.length){root.append(node("p","فعلاً گروه قابل عضویتی وجود ندارد.","muted"));return;}
    items.forEach(group=>{
      const row=node("article","");row.className="community-directory-item";
      const title=node("b",group.title||"گروه بدون عنوان");
      const policy=({open:"عضویت آزاد",approval:"با تأیید مالک",invite_only:"فقط با دعوت"})[group.join_policy]||"";
      const meta=node("small",(group.group_type_label||group.group_type||"گروه")+(group.city?" · "+group.city:"")+" · "+Number(group.member_count||0)+" عضو · "+policy,"muted");
      row.append(title,meta);
      if(group.is_member){
        row.append(node("small","عضو این گروه هستی.","status status-open"));
      }else{
        const join=node("button",group.join_policy==="approval"?"درخواست عضویت":"عضویت در گروه","community-join-button");
        join.type="button";
        join.addEventListener("click",async()=>{
          join.disabled=true;
          try{
            const result=await api("/api/v1/messaging/community/groups/"+group.public_id+"/join/",{method:"POST",body:JSON.stringify({})});
            status(result.joined?"به گروه پیوستی.":"درخواست عضویت برای بررسی مالک ارسال شد.");
            await loadCommunityGroups();
            await loadAll();
          }catch(error){status(error.message);join.disabled=false;}
        });
        row.append(join);
      }
      root.append(row);
    });
  }
  async function loadCommunityGroups(){
    const root=$("#communityGroupDirectory");if(!root)return;
    try{
      const data=await api("/api/v1/messaging/community/groups/");
      renderCommunityGroups(listOf(data));
    }catch(error){root.replaceChildren(node("small",error.message,"form-message"));}
  }
  async function loadAll(){
    if(!token()||token()==="local-demo-session"){status("برای دیدن گفتگوهای واقعی، از حساب کاربری سرور وارد شو.");$("#liveConversationList").replaceChildren(node("p","ورود به حساب واقعی لازم است.","muted"));return;}
    try{
      const [me,rows,invitations,groups]=await Promise.all([api("/api/v1/accounts/me/"),api("/api/v1/messaging/conversations/"),api("/api/v1/messaging/community/invitations/mine/"),api("/api/v1/messaging/community/groups/")]);
      currentUserId=me.public_id;conversations=listOf(rows);renderList();renderInvitations(listOf(invitations));renderCommunityGroups(listOf(groups));
      if(activeId&&conversations.some(c=>c.public_id===activeId))await openConversation(activeId);
      else if(activeId){activeId=null;showEmpty();}
      status("");
    }catch(error){status(error.message);if(error.status===401){sessionStorage.removeItem("ideafarin_access");sessionStorage.removeItem("ideafarin_refresh");}}
  }
  function renderList(){
    const root=$("#liveConversationList");root.replaceChildren();
    if(!conversations.length){root.append(node("p","هنوز گفتگویی نداری.","muted"));return;}
    conversations.forEach(c=>{
      const b=node("button","","demo-conversation-item");b.type="button";b.dataset.liveConversation=c.public_id;
      const avatar=node("span",isGroup(c)?"گ":(displayTitle(c).trim()[0]||"؟"),"chat-list-avatar"+(isGroup(c)?" group":""));
      const details=node("span","");details.className="chat-list-details";
      const top=node("span","");top.className="chat-list-top";
      top.append(node("b",displayTitle(c)));
      if(c.last_message?.created_at){const time=new Date(c.last_message.created_at);top.append(node("time",time.toLocaleTimeString("fa-IR",{hour:"2-digit",minute:"2-digit"})));}
      const preview=c.last_message?.body||"هنوز پیامی ارسال نشده";
      details.append(top,node("small",preview));
      if(Number(c.unread_count||0)>0)details.append(node("i",String(c.unread_count),"chat-unread"));
      b.append(avatar,details);if(c.public_id===activeId)b.classList.add("active");root.append(b);
    });
  }
  function renderInvitations(items){
    const root=$("#myGroupInvitations");root.replaceChildren();
    if(!items.length){root.append(node("small","دعوت تازه‌ای نداری.","muted"));return;}
    items.filter(x=>x.status==="pending").forEach(item=>{
      const row=node("div","");row.className="demo-group-request-row";
      row.append(node("span",item.group_title+" · "+item.invited_by));
      for(const [label,decision] of [["پذیرفتن","accept"],["رد","decline"]]){
        const b=node("button",label);b.type="button";b.addEventListener("click",async()=>{b.disabled=true;try{await api("/api/v1/messaging/community/invitations/"+item.public_id+"/respond/",{method:"POST",body:JSON.stringify({decision})});await loadAll();}catch(e){status(e.message);b.disabled=false;}});row.append(b);
      }root.append(row);
    });
  }
  function setupUserPicker(formId,searchName,targetName,resultsId){
    const form=$("#"+formId);if(!form)return;
    const input=form.elements.namedItem(searchName),target=form.elements.namedItem(targetName),results=$("#"+resultsId);
    if(!input||!target||!results)return;
    let timer=null,sequence=0;
    input.addEventListener("input",()=>{
      target.value="";const query=input.value.trim();const current=++sequence;
      clearTimeout(timer);results.replaceChildren();
      if(query.length<2)return;
      results.append(node("small","در حال جست‌وجو...","muted"));
      timer=setTimeout(async()=>{
        try{
          const users=await api("/api/v1/messaging/users/search/?q="+encodeURIComponent(query));
          if(current!==sequence)return;
          results.replaceChildren();
          if(!users.length){results.append(node("small","کاربری با این مشخصات پیدا نشد.","muted"));return;}
          users.forEach(user=>{
            const choice=node("button",user.display_name+" · @"+user.username,"user-search-choice");
            choice.type="button";
            choice.addEventListener("click",()=>{
              target.value=user.public_id;
              input.value=user.display_name+" · @"+user.username;
              results.replaceChildren(node("small","انتخاب شد: "+user.display_name,"muted"));
            });
            results.append(choice);
          });
        }catch(error){if(current===sequence)results.replaceChildren(node("small",error.message,"form-message"));}
      },250);
    });
  }
  setupUserPicker("newConversationForm","participant_search","participant_id","privateUserSearchResults");
  setupUserPicker("inviteGroupMemberForm","user_search","user_id","inviteUserSearchResults");
  setupUserPicker("transferGroupOwnerForm","user_search","user_id","transferUserSearchResults");
  function showEmpty(){activeConversation=null;$("#liveChatEmpty").hidden=false;$("#liveChatActive").hidden=true;$(".chat-layout")?.classList.remove("conversation-open");}
  async function openConversation(id){
    activeId=id;activeConversation=conversations.find(c=>c.public_id===id);if(!activeConversation)return;$(".chat-layout")?.classList.add("conversation-open");
    $("#liveChatEmpty").hidden=true;$("#liveChatActive").hidden=false;
    $("#conversationReportFormMount")?.replaceChildren();
    $("#liveChatTitle").textContent=displayTitle(activeConversation);$("#liveChatAvatar").textContent=(displayTitle(activeConversation).trim()[0]||"گ");
    $("#liveChatSubtitle").textContent=(isGroup(activeConversation)?"گپ گروهی":"گفتگوی خصوصی")+" · "+(activeConversation.participants||[]).length+" عضو";
    $("#liveGroupManage").hidden=!isGroup(activeConversation);if(isGroup(activeConversation))$("#liveGroupManage").textContent=activeConversation.group?.is_owner?"مدیریت گروه":"اعضای گروه";renderList();
    try{
      const messages=await api("/api/v1/messaging/conversations/"+id+"/messages/");
      renderMessages(listOf(messages));
      await api("/api/v1/messaging/conversations/"+id+"/read/",{method:"POST",body:"{}"});
      activeConversation.unread_count=0;renderList();
      if(isGroup(activeConversation))await loadGroupManagement();
    }catch(error){status(error.message);}
  }
  function createReportForm(conversationId,messageId=null){
    const form=node("form","");
    form.className="message-report-form";
    const categoryLabel=node("label","دسته‌بندی گزارش");
    const category=document.createElement("select");
    category.name="category";
    [
      ["harassment","آزار و مزاحمت"],["spam","هرزنامه و تبلیغات ناخواسته"],
      ["scam","کلاهبرداری"],["threat","تهدید"],["privacy","نقض حریم خصوصی"],
      ["inappropriate","محتوای نامناسب"],["impersonation","جعل هویت"],["other","سایر موارد"]
    ].forEach(([value,label])=>{
      const option=node("option",label);option.value=value;category.append(option);
    });
    categoryLabel.append(category);
    const reasonLabel=node("label","شرح دلیل گزارش");
    const reason=document.createElement("textarea");
    reason.name="reason";reason.minLength=10;reason.maxLength=3000;
    reason.required=true;reason.rows=3;reason.placeholder="توضیح بده چه اتفاقی افتاده است…";
    reasonLabel.append(reason);
    const submit=node("button","ارسال گزارش");
    submit.type="submit";submit.className="btn btn-outline";
    const cancel=node("button","انصراف");
    cancel.type="button";cancel.className="btn btn-outline";
    cancel.addEventListener("click",()=>form.remove());
    const actions=node("div","");actions.className="message-report-actions";
    actions.append(cancel,submit);
    form.append(categoryLabel,reasonLabel,actions);
    form.addEventListener("submit",async event=>{
      event.preventDefault();submit.disabled=true;
      try{
        const payload={
          conversation_id:conversationId,
          category:category.value,
          reason:reason.value
        };
        if(messageId)payload.message_id=messageId;
        const result=await api(
          "/api/v1/support/reports/conversations/",
          {method:"POST",body:JSON.stringify(payload)}
        );
        status(result.additional_information_added
          ?"توضیح تکمیلی به پرونده قبلی اضافه و برای مدیران ارسال شد."
          :result.reused
            ?"این گزارش قبلاً ثبت شده و در حال بررسی است."
            :"گزارش با موفقیت برای بررسی مدیران ارسال شد.");
        form.remove();
      }catch(error){status(error.message);submit.disabled=false;}
    });
    return form;
  }

  function renderMessages(items){
    const root=$("#liveChatMessages");root.replaceChildren();
    if(!items.length){root.append(node("p","هنوز پیامی در این گفتگو نیست.","muted"));return;}
    items.forEach(message=>{
      const mine=message.sender_id===currentUserId;
      const bubble=node("article","demo-chat-bubble"+(mine?" mine":""));bubble.dataset.messageId=message.public_id;
      bubble.append(node("b",message.sender_name),node("p",message.body),node("small",new Date(message.created_at).toLocaleString("fa-IR")+(message.edited_at?" · ویرایش‌شده":"")));
      const actions=node("div","");actions.className="demo-chat-message-actions";
      if(!mine){
        const report=node("button","گزارش تخلف");report.type="button";
        report.addEventListener("click",()=>{
          const existing=bubble.querySelector(".message-report-form");
          if(existing){existing.remove();return;}
          bubble.append(createReportForm(activeId,message.public_id));
        });
        actions.append(report);
      }
      if(mine){
        const edit=node("button","ویرایش");edit.type="button";edit.addEventListener("click",async()=>{const body=prompt("متن ویرایش‌شده پیام:",message.body);if(body===null)return;try{await api("/api/v1/messaging/messages/"+message.public_id+"/",{method:"POST",body:JSON.stringify({body})});await openConversation(activeId);}catch(e){status(e.message);}});actions.append(edit);
        const del=node("button","حذف");del.type="button";del.addEventListener("click",async()=>{if(!confirm("پیام حذف شود؟"))return;try{await api("/api/v1/messaging/messages/"+message.public_id+"/",{method:"DELETE"});await openConversation(activeId);}catch(e){status(e.message);}});actions.append(del);
      }
      bubble.append(actions);root.append(bubble);
    });
    root.scrollTop=root.scrollHeight;
  }
  async function loadGroupManagement(){
    const panel=$("#liveGroupPanel"),group=activeConversation?.group||{};
    panel.hidden=false;
    const owner=group.is_owner===true;
    const inviteForm=$("#inviteGroupMemberForm"),transferForm=$("#transferGroupOwnerForm");
    const requests=$("#liveJoinRequests"),members=$("#liveGroupMembers"),invitations=$("#liveGroupInvitations");
    const requestHeading=$("#liveGroupRequestsHeading"),invitationHeading=$("#liveGroupInvitationsHeading");
    const leave=$("#leaveLiveGroup");
    inviteForm.hidden=!owner;transferForm.hidden=!owner;
    requests.hidden=!owner;invitations.hidden=!owner;
    requestHeading.hidden=!owner;invitationHeading.hidden=!owner;
    leave.hidden=owner;
    requests.replaceChildren();members.replaceChildren();invitations.replaceChildren();
    const ownerLabel=group.owner_name?("مالک گروه: "+group.owner_name):"مالک گروه";
    const policyLabel=({open:"عضویت آزاد",approval:"عضویت با تأیید مالک",invite_only:"فقط با دعوت"})[group.join_policy]||"";
    $("#liveChatSubtitle").textContent="گپ گروهی · "+(activeConversation.participants||[]).length+" عضو · "+ownerLabel+(policyLabel?" · "+policyLabel:"");
    (activeConversation.participants||[]).forEach(p=>{
      const row=node("div",p.display_name+(p.user_id===group.owner_id?" · مالک":""));
      row.className="demo-group-member-row";
      if(owner&&p.user_id!==currentUserId){
        const remove=node("button","حذف عضو");remove.type="button";
        remove.addEventListener("click",async()=>{
          if(!confirm("این عضو از گروه حذف شود؟"))return;
          remove.disabled=true;
          try{await api("/api/v1/messaging/community/groups/"+activeId+"/members/remove/",{method:"POST",body:JSON.stringify({user_id:p.user_id})});await loadAll();}
          catch(e){status(e.message);remove.disabled=false;}
        });
        row.append(remove);
      }
      members.append(row);
    });
    if(!owner)return;
    try{
      const data=await api("/api/v1/messaging/community/groups/"+activeId+"/join-requests/");
      listOf(data).filter(x=>x.status==="pending").forEach(item=>{
        const row=node("div",item.display_name+" · "+(item.message||"درخواست عضویت"));row.className="demo-group-request-row";
        for(const [label,decision] of [["تأیید","approve"],["رد","reject"]]){
          const b=node("button",label);b.type="button";
          b.addEventListener("click",async()=>{
            b.disabled=true;
            try{await api("/api/v1/messaging/community/join-requests/"+item.public_id+"/respond/",{method:"POST",body:JSON.stringify({decision})});await loadAll();}
            catch(e){status(e.message);b.disabled=false;}
          });
          row.append(b);
        }
        requests.append(row);
      });
      if(!requests.children.length)requests.append(node("small","درخواست در انتظاری وجود ندارد.","muted"));
    }catch(error){requests.append(node("small",error.message,"form-message"));}
    try{
      const sent=await api("/api/v1/messaging/community/groups/"+activeId+"/invitations/");
      listOf(sent).filter(x=>x.status==="pending").forEach(item=>{
        const row=node("div",item.display_name+" · دعوت در انتظار");row.className="demo-group-request-row";
        const cancel=node("button","لغو دعوت");cancel.type="button";
        cancel.addEventListener("click",async()=>{
          cancel.disabled=true;
          try{await api("/api/v1/messaging/community/invitations/"+item.public_id+"/cancel/",{method:"POST",body:"{}"});await loadGroupManagement();}
          catch(e){status(e.message);cancel.disabled=false;}
        });
        row.append(cancel);invitations.append(row);
      });
      if(!invitations.children.length)invitations.append(node("small","دعوت در انتظاری وجود ندارد.","muted"));
    }catch(error){invitations.append(node("small",error.message,"form-message"));}
  }
  document.addEventListener("submit",async event=>{
    const form=event.target;const ids=["newConversationForm","newGroupForm","joinGroupForm","liveChatForm","inviteGroupMemberForm","transferGroupOwnerForm"];
    if(!ids.includes(form.id))return;event.preventDefault();event.stopImmediatePropagation();
    const d=new FormData(form),button=form.querySelector("button[type=submit]");if(button)button.disabled=true;
    try{
      if(form.id==="newConversationForm"){
        const id=String(d.get("participant_id")||"").trim();if(!id)throw new Error("ابتدا یک کاربر را از نتایج جست‌وجو انتخاب کن.");
        const c=await api("/api/v1/messaging/conversations/",{method:"POST",body:JSON.stringify({participant_ids:[id]})});form.reset();await loadAll();await openConversation(c.public_id);
      }else if(form.id==="newGroupForm"){
        const c=await api("/api/v1/messaging/community/groups/create/",{method:"POST",body:JSON.stringify({title:d.get("title"),description:d.get("description"),join_policy:d.get("join_policy"),group_type:"topic"})});form.reset();await loadAll();await openConversation(c.public_id);
      }else if(form.id==="joinGroupForm"){
        const id=String(d.get("group_id")||"").trim();
        const result=await api("/api/v1/messaging/community/groups/"+id+"/join/",{method:"POST",body:JSON.stringify({message:d.get("message")||""})});form.reset();status(result.joined?"عضویت در گروه انجام شد.":"درخواست عضویت برای تأیید مالک ثبت شد.");
      }else if(form.id==="liveChatForm"){
        if(!activeId)throw new Error("ابتدا یک گفتگو انتخاب کن.");
        await api("/api/v1/messaging/conversations/"+activeId+"/messages/",{method:"POST",body:JSON.stringify({body:d.get("body")})});form.reset();await openConversation(activeId);await loadAll();
      }else if(form.id==="inviteGroupMemberForm"){
        if(!d.get("user_id"))throw new Error("ابتدا یک کاربر را از نتایج جست‌وجو انتخاب کن.");
        await api("/api/v1/messaging/community/groups/"+activeId+"/invitations/",{method:"POST",body:JSON.stringify({user_id:d.get("user_id"),message:d.get("message")||""})});form.reset();status("دعوت‌نامه ارسال شد.");
      }else if(form.id==="transferGroupOwnerForm"){
        if(!d.get("user_id"))throw new Error("ابتدا یک عضو فعال را انتخاب کن.");
        await api("/api/v1/messaging/community/groups/"+activeId+"/members/transfer-owner/",{method:"POST",body:JSON.stringify({user_id:d.get("user_id")})});form.reset();status("درخواست انتقال مالکیت انجام شد.");await loadAll();
      }
    }catch(error){status(error.message);}finally{if(button)button.disabled=false;}
  },true);
  document.addEventListener("click",async event=>{
    const item=event.target.closest("[data-live-conversation]");
    if(item){event.preventDefault();event.stopImmediatePropagation();await openConversation(item.dataset.liveConversation);return;}
    if(event.target.closest("#refreshConversations")){event.preventDefault();event.stopImmediatePropagation();await loadAll();return;}
    if(event.target.closest("#refreshCommunityGroups")){event.preventDefault();event.stopImmediatePropagation();await loadCommunityGroups();return;}
    if(event.target.closest("#liveChatClose")||event.target.closest("#liveChatBack")){activeId=null;showEmpty();return;}
    if(event.target.closest("#liveGroupManage")){$("#liveGroupPanel").hidden=!$("#liveGroupPanel").hidden;return;}
    if(event.target.closest("#liveReportConversation")){
      const mount=$("#conversationReportFormMount");
      if(!activeId||!mount)return;
      if(mount.firstElementChild){mount.replaceChildren();return;}
      mount.replaceChildren(createReportForm(activeId));
      return;
    }
    if(event.target.closest("#leaveLiveGroup")&&activeId){if(!confirm("از این گروه خارج شوی؟"))return;try{await api("/api/v1/messaging/community/groups/"+activeId+"/members/leave/",{method:"POST",body:"{}"});activeId=null;showEmpty();await loadAll();}catch(e){status(e.message);}}
  },true);
  window.addEventListener("ideafarin:authenticated",loadAll);

  $("#chatConversationSearch")?.addEventListener("input",event=>{
    const q=event.target.value.trim().toLocaleLowerCase();
    $("#liveConversationList [data-live-conversation]").forEach(item=>{
      item.hidden=!item.textContent.toLocaleLowerCase().includes(q);
    });
  });
  window.addEventListener("ideafarin:load-messages",loadAll);
  document.addEventListener("click",event=>{const route=event.target.closest('[data-route="messages-page"]');if(route)loadAll();});
  if(location.hash==="#messages-page")loadAll();
})();