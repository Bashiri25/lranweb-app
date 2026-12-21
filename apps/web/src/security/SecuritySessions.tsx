import { useCallback, useEffect, useMemo, useState } from "react";
import { AlertTriangle, Clock3, Laptop, LogOut, RefreshCw, ShieldCheck, Smartphone, XCircle } from "lucide-react";
import { api, logoutAllSessions, logoutCurrentSession } from "../auth/api";
import { useAuthStore } from "../auth/session";
import { Badge, Button, Notice, Skeleton } from "../components/ui";
import "./security-sessions.css";

interface SessionRecord {
  jti: string;
  created_at: string;
  expires_at: string;
  ip_address?: string | null;
  user_agent?: string;
  last_refreshed_at?: string | null;
}
interface SessionResponse { sessions: SessionRecord[]; }
interface SecurityEventRecord {
  event_type: string;
  event_label: string;
  success: boolean;
  ip_address: string | null;
  user_agent: string;
  created_at: string;
}
interface SecurityEventResponse { events: SecurityEventRecord[]; }

function readJti(token: string | null): string | null {
  if (!token) return null;
  try {
    const payload = token.split(".")[1];
    if (!payload) return null;
    const normalized = payload.replace(/-/g, "+").replace(/_/g, "/");
    const claims = JSON.parse(atob(normalized)) as { jti?: string };
    return typeof claims.jti === "string" ? claims.jti : null;
  } catch {
    return null;
  }
}

function describeDevice(userAgent?: string) {
  if (!userAgent) return "دستگاه نامشخص";
  const browser = /Edg\//.test(userAgent) ? "Microsoft Edge" :
    /Firefox\//.test(userAgent) ? "Firefox" :
    /Chrome\//.test(userAgent) ? "Chrome" :
    /Safari\//.test(userAgent) ? "Safari" : "مرورگر دیگر";
  const platform = /Android/.test(userAgent) ? "Android" :
    /iPhone|iPad|iPod/.test(userAgent) ? "iOS" :
    /Windows/.test(userAgent) ? "Windows" :
    /Mac OS/.test(userAgent) ? "macOS" :
    /Linux/.test(userAgent) ? "Linux" : "سیستم‌عامل نامشخص";
  return browser + " · " + platform;
}

function formatDate(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "نامشخص";
  return new Intl.DateTimeFormat("fa-IR", { dateStyle: "medium", timeStyle: "short" }).format(date);
}

export function SecuritySessions({ previewMode = false }: { previewMode?: boolean }) {
  const refreshToken = useAuthStore(state => state.refreshToken);
  const currentJti = useMemo(() => readJti(refreshToken), [refreshToken]);
  const [sessions, setSessions] = useState<SessionRecord[]>([]);
  const [events, setEvents] = useState<SecurityEventRecord[]>([]);
  const [loading, setLoading] = useState(!previewMode);
  const [busyJti, setBusyJti] = useState<string | null>(null);
  const [allBusy, setAllBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadSessions = useCallback(async () => {
    if (previewMode) { setSessions([]); setEvents([]); setError(""); setLoading(false); return; }
    setLoading(true);
    setError("");
    try {
      const [response, eventResponse] = await Promise.all([
        api.get<SessionResponse>("accounts/sessions/"),
        api.get<SecurityEventResponse>("accounts/security/events/"),
      ]);
      setSessions(response.sessions);
      setEvents(eventResponse.events);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "دریافت نشست‌ها انجام نشد.");
    } finally {
      setLoading(false);
    }
  }, [previewMode]);

  useEffect(() => { void loadSessions(); }, [loadSessions]);

  async function revoke(jti: string) {
    if (jti === currentJti) {
      await logoutCurrentSession();
      return;
    }
    setBusyJti(jti);
    setError("");
    setNotice("");
    try {
      await api.post("accounts/sessions/" + encodeURIComponent(jti) + "/revoke/", {});
      setSessions(current => current.filter(session => session.jti !== jti));
      setNotice("نشست انتخاب‌شده باطل شد.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "ابطال نشست انجام نشد.");
    } finally {
      setBusyJti(null);
    }
  }

  async function revokeAll() {
    setAllBusy(true);
    setError("");
    try {
      await logoutAllSessions();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "خروج از همه نشست‌ها انجام نشد.");
      setAllBusy(false);
    }
  }

  return <section className="security-sessions" dir="rtl">
    <div className="security-sessions__intro">
      <div>
        <span className="security-sessions__eyebrow"><ShieldCheck size={15}/> کنترل دسترسی حساب</span>
        <h2>نشست‌های فعال</h2>
        <p>نشست‌هایی را که با حساب شما توکن ورود دریافت کرده‌اند بررسی و در صورت نیاز باطل کنید.</p>
      </div>
      <Button variant="secondary" onClick={()=>void loadSessions()} disabled={loading || previewMode}><RefreshCw size={16}/> تازه‌سازی</Button>
    </div>

    {previewMode && <Notice tone="info">پیش‌نمایش طراحی است؛ برای حفظ امنیت، هیچ نشست یا رویداد امنیتی واقعی در این حالت بارگذاری نمی‌شود.</Notice>}
    <Notice tone="info">اطلاعات دستگاه از User-Agent مرورگر و IP از اتصال ثبت می‌شود؛ این اطلاعات ممکن است دقیق نباشند و پشت پراکسی، IP پراکسی نمایش داده شود.</Notice>
    {error && <Notice tone="danger">{error}</Notice>}
    {notice && <Notice tone="success">{notice}</Notice>}

    <div className="security-sessions__toolbar">
      <div><strong>{loading ? "…" : sessions.length.toLocaleString("fa-IR")}</strong><span>نشست معتبر</span></div>
      <Button variant="danger" size="sm" loading={allBusy} disabled={loading || sessions.length === 0} onClick={()=>void revokeAll()}><LogOut size={15}/> خروج از همه نشست‌ها</Button>
    </div>

    <div className="security-sessions__list">
      {loading ? <>{[1,2].map(item=><div className="security-session-card" key={item}><Skeleton width="44px" height="44px" radius="lg"/><div className="security-session-card__body"><Skeleton width="150px"/><Skeleton width="220px"/></div></div>)}</> :
        sessions.length === 0 ? <div className="security-sessions__empty"><ShieldCheck size={27}/><strong>{previewMode ? "اطلاعات نشست در پیش‌نمایش نمایش داده نمی‌شود" : "نشست فعالی پیدا نشد"}</strong><span>{previewMode ? "برای مشاهده دستگاه‌ها و رویدادهای واقعی، با حساب خود وارد شوید." : "پس از ورود مجدد، نشست فعلی اینجا نمایش داده می‌شود."}</span></div> :
        sessions.map(session => {
          const isCurrent = session.jti === currentJti;
          return <article className="security-session-card" key={session.jti}>
            <span className="security-session-card__icon">{isCurrent ? <Laptop size={21}/> : <Smartphone size={21}/>}</span>
            <div className="security-session-card__body">
              <div className="security-session-card__title"><strong>{isCurrent ? "نشست فعلی شما" : "نشست حساب کاربری"}</strong>{isCurrent && <Badge tone="success" dot>این دستگاه</Badge>}</div>
              <span><Clock3 size={14}/> ایجاد: {formatDate(session.created_at)}</span>
              <span><Clock3 size={14}/> انقضا: {formatDate(session.expires_at)}</span>
              <span><Laptop size={14}/> {describeDevice(session.user_agent)}</span>
              {session.ip_address && <span>IP: {session.ip_address}</span>}
              {session.last_refreshed_at && <span><Clock3 size={14}/> آخرین تمدید نشست: {formatDate(session.last_refreshed_at)}</span>}
            </div>
            <Button size="sm" variant={isCurrent ? "secondary" : "danger"} loading={busyJti === session.jti} disabled={allBusy} onClick={()=>void revoke(session.jti)}>{isCurrent ? <><LogOut size={15}/> خروج</> : <><XCircle size={15}/> لغو نشست</>}</Button>
          </article>;
        })}
    </div>
    <section className="security-events" aria-labelledby="security-events-title">
      <div className="security-events__heading">
        <div><h3 id="security-events-title">تاریخچه رویدادهای امنیتی</h3><p>آخرین ۵۰ رویداد ثبت‌شده برای حساب شما</p></div>
        <Badge tone="info">{events.length.toLocaleString("fa-IR")} رویداد</Badge>
      </div>
      {events.length === 0 ? <p className="security-events__empty">{previewMode ? "رویدادهای امنیتی در حالت پیش‌نمایش بارگذاری نمی‌شوند." : "هنوز رویداد امنیتی ثبت نشده است."}</p> :
        <div className="security-events__list">{events.map((event,index)=><article className="security-event" key={event.event_type+"-"+event.created_at+"-"+index}>
          <span className={event.success ? "security-event__status success" : "security-event__status failed"}>{event.success ? <ShieldCheck size={16}/> : <AlertTriangle size={16}/>}</span>
          <div className="security-event__main"><strong>{event.event_label}</strong><span>{formatDate(event.created_at)} · {event.success ? "موفق" : "ناموفق"}</span><small>{event.ip_address ? "IP ثبت‌شده: "+event.ip_address : "نشانی IP در دسترس نیست"}{event.user_agent ? " · "+event.user_agent : ""}</small></div>
        </article>)}</div>}
    </section>
    <p className="security-sessions__footnote"><AlertTriangle size={14}/> باطل‌کردن نشست، توکن تمدید آن را از کار می‌اندازد. توکن‌های دسترسی کوتاه‌مدت ممکن است تا زمان انقضا معتبر بمانند.</p>
  </section>;
}
