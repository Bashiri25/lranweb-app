import { useCallback, useEffect, useState } from "react";
import { LoaderCircle, MapPin, RefreshCw, ShieldCheck, Users, UsersRound, UserCog, UserPlus, UserMinus, ClipboardList, Check, X, Ban, UserX, Unlock, History } from "lucide-react";
import { api } from "../auth/api";
import { Badge, Button, EmptyState, Notice } from "../components/ui";
import { Modal } from "../components/advanced";
import { useToast } from "../components/advanced";
import "./groups-page.css";

interface CommunityGroup {
  public_id: string;
  title: string;
  description: string;
  group_type: string;
  group_type_label: string;
  city: string | null;
  member_count: number;
  show_previous_messages_to_new_members: boolean;
  requires_approval: boolean;
  my_membership_status: "member" | "pending" | "not_member";
  can_manage: boolean;
  is_owner: boolean;
}

interface GroupJoinRequest {
  public_id: string;
  user_public_id: string;
  display_name: string;
  message: string;
  created_at: string;
}

interface GroupMember {
  user_public_id: string;
  display_name: string;
  is_owner: boolean;
  is_manager: boolean;
  is_active: boolean;
  is_banned: boolean;
  can_moderate: boolean;
}

interface GroupModerationLog {
  action: string;
  action_label: string;
  actor_name: string;
  target_name: string;
  reason: string;
  created_at: string;
}

export function GroupsPage({ previewMode = false }: { previewMode?: boolean }) {
  const [groups, setGroups] = useState<CommunityGroup[]>([]);
  const [loading, setLoading] = useState(true);
  const [workingId, setWorkingId] = useState<string | null>(null);
  const [error, setError] = useState(false);
  const [manageGroup, setManageGroup] = useState<CommunityGroup | null>(null);
  const [members, setMembers] = useState<GroupMember[]>([]);
  const [membersLoading, setMembersLoading] = useState(false);
  const [moderationLogs, setModerationLogs] = useState<GroupModerationLog[]>([]);
  const [moderationReason, setModerationReason] = useState("");
  const [requestsGroup, setRequestsGroup] = useState<CommunityGroup | null>(null);
  const [joinRequests, setJoinRequests] = useState<GroupJoinRequest[]>([]);
  const [requestsLoading, setRequestsLoading] = useState(false);
  const { showToast } = useToast();

  const loadGroups = useCallback(async () => {
    if (previewMode) { setGroups([]); setError(false); setLoading(false); return; }
    setLoading(true);
    setError(false);
    try {
      const result = await api.get<CommunityGroup[]>("messaging/community/groups/");
      setGroups(result);
    } catch {
      setError(true);
    } finally {
      setLoading(false);
    }
  }, [previewMode]);

  useEffect(() => {
    void loadGroups();
  }, [loadGroups]);

  const openManagerPanel = async (group: CommunityGroup) => {
    if (!group.can_manage) return;
    setManageGroup(group);
    setMembersLoading(true);
    try {
      const [memberResult, logResult] = await Promise.all([
        api.get<GroupMember[]>(`messaging/community/groups/${group.public_id}/members/`),
        api.get<GroupModerationLog[]>(`messaging/community/groups/${group.public_id}/moderation/`),
      ]);
      setMembers(memberResult);
      setModerationLogs(logResult);
    } catch {
      showToast({ tone: "error", title: "دریافت اعضای گروه انجام نشد" });
      setManageGroup(null);
    } finally {
      setMembersLoading(false);
    }
  };

  const openRequests = async (group: CommunityGroup) => {
    if (!group.can_manage) return;
    setRequestsGroup(group);
    setRequestsLoading(true);
    try {
      const result = await api.get<GroupJoinRequest[]>(`messaging/community/groups/${group.public_id}/join-requests/`);
      setJoinRequests(result);
    } catch {
      showToast({ tone: "error", title: "دریافت درخواست‌ها انجام نشد" });
      setRequestsGroup(null);
    } finally {
      setRequestsLoading(false);
    }
  };

  const reviewRequest = async (request: GroupJoinRequest, action: "approve" | "reject") => {
    if (!requestsGroup || workingId) return;
    setWorkingId(request.public_id);
    try {
      await api.post(
        `messaging/community/groups/${requestsGroup.public_id}/join-requests/${request.public_id}/decision/`,
        { action },
      );
      setJoinRequests(current => current.filter(item => item.public_id !== request.public_id));
      showToast({
        tone: "success",
        title: action === "approve" ? "درخواست تأیید شد" : "درخواست رد شد",
        description: request.display_name,
      });
      if (action === "approve") await loadGroups();
    } catch {
      showToast({ tone: "error", title: "بررسی درخواست انجام نشد", description: "ممکن است درخواست قبلاً بررسی شده باشد." });
    } finally {
      setWorkingId(null);
    }
  };

  const updateJoinPolicy = async (group: CommunityGroup) => {
    if (!group.can_manage || workingId) return;
    const nextValue = !group.requires_approval;
    setWorkingId(group.public_id);
    try {
      await api.patch(`messaging/community/groups/${group.public_id}/history-settings/`, {
        requires_approval: nextValue,
      });
      setGroups(current => current.map(item => item.public_id === group.public_id
        ? { ...item, requires_approval: nextValue }
        : item
      ));
      showToast({
        tone: "success",
        title: "تنظیم عضویت ذخیره شد",
        description: nextValue ? "عضویت‌های جدید نیازمند تأیید مدیر هستند." : "اعضای جدید می‌توانند بدون تأیید وارد شوند.",
      });
    } catch {
      showToast({ tone: "error", title: "ذخیره تنظیم انجام نشد" });
    } finally {
      setWorkingId(null);
    }
  };

  const changeManager = async (member: GroupMember) => {
    if (!manageGroup || member.is_owner || workingId) return;
    setWorkingId(member.user_public_id);
    const base = `messaging/community/groups/${manageGroup.public_id}/managers/`;
    try {
      if (member.is_manager) {
        await api.delete(base + member.user_public_id + "/");
      } else {
        await api.post(base, { user_public_id: member.user_public_id });
      }
      setMembers(current => current.map(item => item.user_public_id === member.user_public_id
        ? { ...item, is_manager: !item.is_manager }
        : item
      ));
      showToast({
        tone: "success",
        title: member.is_manager ? "دسترسی مدیریتی لغو شد" : "مدیر گروه تعیین شد",
        description: member.display_name,
      });
    } catch {
      showToast({ tone: "error", title: "تغییر نقش انجام نشد", description: "فقط مالک گروه می‌تواند مدیران را تعیین کند." });
    } finally {
      setWorkingId(null);
    }
  };

  const moderateMember = async (member: GroupMember, action: "remove" | "ban" | "unban") => {
    if (!manageGroup || !member.can_moderate || workingId) return;
    setWorkingId(member.user_public_id);
    try {
      await api.post(`messaging/community/groups/${manageGroup.public_id}/moderation/`, {
        user_public_id: member.user_public_id,
        action,
        reason: moderationReason,
      });
      const [memberResult, logResult] = await Promise.all([
        api.get<GroupMember[]>(`messaging/community/groups/${manageGroup.public_id}/members/`),
        api.get<GroupModerationLog[]>(`messaging/community/groups/${manageGroup.public_id}/moderation/`),
      ]);
      setMembers(memberResult);
      setModerationLogs(logResult);
      setModerationReason("");
      showToast({
        tone: "success",
        title: action === "remove" ? "عضو از گروه حذف شد" : action === "ban" ? "کاربر مسدود شد" : "مسدودسازی لغو شد",
        description: member.display_name,
      });
      await loadGroups();
    } catch {
      showToast({ tone: "error", title: "اقدام مدیریتی انجام نشد", description: "مجوز یا وضعیت عضویت را بررسی کنید." });
    } finally {
      setWorkingId(null);
    }
  };

  const updateHistoryPolicy = async (group: CommunityGroup) => {
    if (!group.can_manage || workingId) return;
    const nextValue = !group.show_previous_messages_to_new_members;
    setWorkingId(group.public_id);
    try {
      const result = await api.patch<{
        show_previous_messages_to_new_members: boolean;
        detail: string;
      }>(`messaging/community/groups/${group.public_id}/history-settings/`, {
        show_previous_messages_to_new_members: nextValue,
      });
      setGroups(current => current.map(item => item.public_id === group.public_id
        ? { ...item, show_previous_messages_to_new_members: result.show_previous_messages_to_new_members }
        : item
      ));
      showToast({
        tone: "success",
        title: "تنظیم گروه ذخیره شد",
        description: result.detail,
      });
    } catch {
      showToast({
        tone: "error",
        title: "ذخیره تنظیم انجام نشد",
        description: "مجوز مدیریت گروه یا اتصال به سرور را بررسی کنید.",
      });
    } finally {
      setWorkingId(null);
    }
  };

  const joinGroup = async (group: CommunityGroup) => {
    if (workingId) return;
    setWorkingId(group.public_id);
    try {
      const result = await api.post<{ joined: boolean; request_pending?: boolean }>("messaging/community/groups/" + group.public_id + "/join/", {});
      showToast({
        tone: "success",
        title: result.request_pending ? "درخواست عضویت ارسال شد" : "عضویت در گروه ثبت شد",
        description: result.request_pending ? "پس از بررسی مدیران، نتیجه به شما اطلاع داده می‌شود." : group.title,
      });
      await loadGroups();
    } catch {
      showToast({ tone: "error", title: "عضویت انجام نشد", description: "لطفاً دوباره تلاش کنید." });
    } finally {
      setWorkingId(null);
    }
  };

  return <section className="groups-page">
    <div className="groups-page__intro">
      <div>
        <p className="groups-page__eyebrow">شبکه و همکاری</p>
        <h2>گروه‌های عمومی</h2>
        <p>گروه‌ها را پیدا کنید و تنظیمات مدیریتی گروه خودتان را کنترل کنید.</p>
      </div>
      <Button variant="secondary" leadingIcon={<RefreshCw size={16}/>} onClick={() => void loadGroups()} disabled={loading || previewMode}>
        تازه‌سازی
      </Button>
    </div>

    {previewMode && <Notice tone="info" title="پیش‌نمایش طراحی">این صفحه بدون اتصال به سرور نمایش داده می‌شود؛ برای جلوگیری از نمایش اطلاعات ساختگی، فهرست گروه‌ها خالی است.</Notice>}
    <Notice tone="info" title="قانون نمایش تاریخچه">
      مدیر گروه مشخص می‌کند اعضایی که از این پس عضو می‌شوند، پیام‌های قبل از عضویت را ببینند یا فقط پیام‌های جدید را. تغییر این گزینه، دسترسی اعضای فعلی را تغییر نمی‌دهد.
    </Notice>

    {loading ? <div className="groups-page__loading"><LoaderCircle size={22} className="groups-page__spin"/> در حال دریافت گروه‌ها...</div>
      : error ? <EmptyState icon={<UsersRound size={25}/>} title="دریافت گروه‌ها ناموفق بود" description="اتصال را بررسی کنید و دوباره تلاش کنید." action={<Button onClick={() => void loadGroups()}>تلاش دوباره</Button>}/>
      : groups.length === 0 ? <EmptyState icon={<UsersRound size={25}/>} title={previewMode ? "فهرست گروه‌ها در پیش‌نمایش خالی است" : "هنوز گروه عمومی فعالی وجود ندارد"} description={previewMode ? "پس از ورود واقعی و اتصال به API، گروه‌هایی که مجاز به مشاهده آن‌ها هستید نمایش داده می‌شوند." : "وقتی گروهی ایجاد یا فعال شود، در این بخش نمایش داده می‌شود."}/>
      : <div className="groups-grid">
        {groups.map(group => <article className="group-card" key={group.public_id}>
          <div className="group-card__top">
            <span className="group-card__icon"><UsersRound size={20}/></span>
            <div className="group-card__badges">
              <Badge tone={group.can_manage ? "success" : "neutral"}>{group.can_manage ? "مدیر گروه" : group.group_type_label}</Badge>
              {group.my_membership_status === "pending" && <Badge tone="neutral">در انتظار تأیید</Badge>}
              {group.my_membership_status === "member" && <Badge tone="info">عضو هستید</Badge>}
            </div>
          </div>
          <h3>{group.title}</h3>
          <p className="group-card__description">{group.description || "برای این گروه توضیحی ثبت نشده است."}</p>
          <div className="group-card__meta">
            <span><Users size={15}/> {group.member_count.toLocaleString("fa-IR")} عضو</span>
            {group.city && <span><MapPin size={15}/> {group.city}</span>}
          </div>
          {group.can_manage ? <div className="group-history-setting">
            <div className="group-history-setting__copy">
              <strong><ShieldCheck size={16}/> تاریخچه برای اعضای جدید</strong>
              <span>{group.show_previous_messages_to_new_members
                ? "اعضای جدید پیام‌های قبلی گروه را هم می‌بینند."
                : "اعضای جدید فقط پیام‌های پس از عضویت را می‌بینند."}</span>
            </div>
            <button
              type="button"
              className={group.show_previous_messages_to_new_members ? "group-history-toggle is-on" : "group-history-toggle"}
              role="switch"
              aria-checked={group.show_previous_messages_to_new_members}
              aria-label={`نمایش تاریخچه برای اعضای جدید گروه ${group.title}`}
              disabled={workingId !== null}
              onClick={() => void updateHistoryPolicy(group)}
            >
              <span/>
            </button>
          </div> : <div className="group-member-note">تنظیمات مدیریتی فقط در اختیار مدیر گروه است.</div>}
          {group.can_manage && <div className="group-history-setting">
            <div className="group-history-setting__copy">
              <strong><Users size={16}/> تأیید درخواست عضویت</strong>
              <span>{group.requires_approval ? "ورود اعضای جدید پس از تأیید مدیران انجام می‌شود." : "کاربران می‌توانند بدون تأیید مدیر عضو شوند."}</span>
            </div>
            <button type="button"
              className={group.requires_approval ? "group-history-toggle is-on" : "group-history-toggle"}
              role="switch" aria-checked={group.requires_approval}
              aria-label={`نیاز به تأیید عضویت در گروه ${group.title}`}
              disabled={workingId !== null}
              onClick={() => void updateJoinPolicy(group)}
            ><span/></button>
          </div>}
          <div className="group-card__actions">
            {group.can_manage && <Button variant="secondary" size="sm" leadingIcon={<UserCog size={15}/>} onClick={() => void openManagerPanel(group)} disabled={workingId !== null}>مدیریت اعضا</Button>}
            {group.can_manage && <Button variant="secondary" size="sm" leadingIcon={<ClipboardList size={15}/>} onClick={() => void openRequests(group)} disabled={workingId !== null}>درخواست‌ها</Button>}
            <Button
              variant="secondary"
              size="sm"
              disabled={workingId !== null || group.my_membership_status !== "not_member"}
              loading={workingId === group.public_id}
              onClick={() => void joinGroup(group)}
            >{group.my_membership_status === "member" ? "عضو هستید" : group.my_membership_status === "pending" ? "در انتظار تأیید" : "درخواست عضویت"}</Button>
          </div>
        </article>)}
      </div>}
    <Modal
      open={manageGroup !== null}
      onClose={() => setManageGroup(null)}
      title="مدیریت اعضای گروه"
      description={manageGroup ? `اعضا و سوابق مدیریتی گروه «${manageGroup.title}»` : undefined}
      footer={<Button variant="secondary" onClick={() => setManageGroup(null)}>بستن</Button>}
    >
      <label className="group-moderation-reason">
        <span>دلیل اقدام (اختیاری)</span>
        <textarea value={moderationReason} maxLength={500} rows={2} placeholder="در صورت نیاز، دلیل حذف یا مسدودسازی را بنویسید..." onChange={event => setModerationReason(event.target.value)} />
      </label>
      {membersLoading ? <div className="groups-page__loading"><LoaderCircle size={20} className="groups-page__spin"/> در حال دریافت اعضا...</div>
        : members.length === 0 ? <EmptyState title="عضو فعالی وجود ندارد" description="اعضای فعال گروه در این بخش نمایش داده می‌شوند."/>
        : <div className="group-manager-list">
          {members.map(member => <div className="group-manager-row" key={member.user_public_id}>
            <div className="group-manager-row__identity">
              <strong>{member.display_name}</strong>
              <span>{member.is_owner ? "مالک گروه" : member.is_manager ? "مدیر گروه" : "عضو گروه"}</span>
            </div>
            <div className="group-manager-row__actions">
              {member.is_owner ? <Badge tone="info">مالک</Badge> : <>
                {manageGroup?.is_owner && member.is_active && <Button
                  size="sm" variant={member.is_manager ? "danger" : "secondary"}
                  leadingIcon={member.is_manager ? <UserMinus size={14}/> : <UserPlus size={14}/>}
                  loading={workingId === member.user_public_id} disabled={workingId !== null}
                  onClick={() => void changeManager(member)}
                >{member.is_manager ? "لغو مدیریت" : "تعیین مدیر"}</Button>}
                {member.can_moderate && (member.is_banned
                  ? <Button size="sm" variant="secondary" leadingIcon={<Unlock size={14}/>} disabled={workingId !== null} onClick={() => void moderateMember(member, "unban")}>رفع مسدودسازی</Button>
                  : member.is_active && <><Button size="sm" variant="secondary" leadingIcon={<UserX size={14}/>} disabled={workingId !== null} onClick={() => void moderateMember(member, "remove")}>حذف</Button><Button size="sm" variant="danger" leadingIcon={<Ban size={14}/>} disabled={workingId !== null} onClick={() => void moderateMember(member, "ban")}>مسدودسازی</Button></>)}
              </>}
            </div>
          </div>)}
        </div>}
      <div className="group-moderation-history">
        <h4><History size={15}/> سوابق اقدامات مدیریتی</h4>
        {moderationLogs.length === 0 ? <p>هنوز اقدامی ثبت نشده است.</p> : moderationLogs.map((log, index) => <div className="group-moderation-log" key={index}>
          <strong>{log.action_label}: {log.target_name}</strong>
          <span>{log.actor_name} · {new Date(log.created_at).toLocaleString("fa-IR")}</span>
          {log.reason && <p>{log.reason}</p>}
        </div>)}
      </div>
    </Modal>
    <Modal
      open={requestsGroup !== null}
      onClose={() => setRequestsGroup(null)}
      title="درخواست‌های عضویت"
      description={requestsGroup ? `درخواست‌های در انتظار بررسی گروه «${requestsGroup.title}»` : undefined}
      footer={<Button variant="secondary" onClick={() => setRequestsGroup(null)}>بستن</Button>}
    >
      {requestsLoading ? <div className="groups-page__loading"><LoaderCircle size={20} className="groups-page__spin"/> در حال دریافت درخواست‌ها...</div>
        : joinRequests.length === 0 ? <EmptyState icon={<ClipboardList size={24}/>} title="درخواست در انتظاری وجود ندارد" description="درخواست‌های جدید عضویت در این قسمت نمایش داده می‌شوند."/>
        : <div className="group-manager-list">
          {joinRequests.map(request => <div className="group-request-row" key={request.public_id}>
            <div className="group-manager-row__identity">
              <strong>{request.display_name}</strong>
              <span>{new Date(request.created_at).toLocaleString("fa-IR")}</span>
              {request.message && <p>{request.message}</p>}
            </div>
            <div className="group-request-row__actions">
              <Button size="sm" leadingIcon={<Check size={14}/>} loading={workingId === request.public_id} disabled={workingId !== null} onClick={() => void reviewRequest(request, "approve")}>تأیید</Button>
              <Button size="sm" variant="danger" leadingIcon={<X size={14}/>} disabled={workingId !== null} onClick={() => void reviewRequest(request, "reject")}>رد</Button>
            </div>
          </div>)}
        </div>}
    </Modal>
  </section>;
}
