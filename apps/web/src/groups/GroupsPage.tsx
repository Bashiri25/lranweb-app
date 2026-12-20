import { useCallback, useEffect, useState } from "react";
import { LoaderCircle, MapPin, RefreshCw, ShieldCheck, Users, UsersRound } from "lucide-react";
import { api } from "../auth/api";
import { Badge, Button, EmptyState, Notice } from "../components/ui";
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
  can_manage: boolean;
}

export function GroupsPage() {
  const [groups, setGroups] = useState<CommunityGroup[]>([]);
  const [loading, setLoading] = useState(true);
  const [workingId, setWorkingId] = useState<string | null>(null);
  const [error, setError] = useState(false);
  const { showToast } = useToast();

  const loadGroups = useCallback(async () => {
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
  }, []);

  useEffect(() => {
    void loadGroups();
  }, [loadGroups]);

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
      await api.post("messaging/community/groups/" + group.public_id + "/join/", {});
      showToast({ tone: "success", title: "عضویت در گروه ثبت شد", description: group.title });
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
      <Button variant="secondary" leadingIcon={<RefreshCw size={16}/>} onClick={() => void loadGroups()} disabled={loading}>
        تازه‌سازی
      </Button>
    </div>

    <Notice tone="info" title="قانون نمایش تاریخچه">
      مدیر گروه مشخص می‌کند اعضایی که از این پس عضو می‌شوند، پیام‌های قبل از عضویت را ببینند یا فقط پیام‌های جدید را. تغییر این گزینه، دسترسی اعضای فعلی را تغییر نمی‌دهد.
    </Notice>

    {loading ? <div className="groups-page__loading"><LoaderCircle size={22} className="groups-page__spin"/> در حال دریافت گروه‌ها...</div>
      : error ? <EmptyState icon={<UsersRound size={25}/>} title="دریافت گروه‌ها ناموفق بود" description="اتصال را بررسی کنید و دوباره تلاش کنید." action={<Button onClick={() => void loadGroups()}>تلاش دوباره</Button>}/>
      : groups.length === 0 ? <EmptyState icon={<UsersRound size={25}/>} title="هنوز گروه عمومی فعالی وجود ندارد" description="وقتی گروهی ایجاد یا فعال شود، در این بخش نمایش داده می‌شود."/>
      : <div className="groups-grid">
        {groups.map(group => <article className="group-card" key={group.public_id}>
          <div className="group-card__top">
            <span className="group-card__icon"><UsersRound size={20}/></span>
            <Badge tone={group.can_manage ? "success" : "neutral"}>{group.can_manage ? "مدیر گروه" : group.group_type_label}</Badge>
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
          </div> : <div className="group-member-note">تنظیم تاریخچه فقط در اختیار مدیر گروه است.</div>}
          <div className="group-card__actions">
            <Button
              variant="secondary"
              size="sm"
              disabled={workingId !== null}
              loading={workingId === group.public_id}
              onClick={() => void joinGroup(group)}
            >عضویت / ورود به گروه</Button>
          </div>
        </article>)}
      </div>}
  </section>;
}
