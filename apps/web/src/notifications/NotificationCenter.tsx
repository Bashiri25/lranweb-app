import { useCallback, useEffect, useState } from "react";
import { Bell, BellRing, CheckCheck, LoaderCircle, RefreshCw } from "lucide-react";
import { api } from "../auth/api";
import { Drawer, useToast } from "../components/advanced";
import "./notification-center.css";

interface NotificationItem {
  public_id: string;
  actor_name: string | null;
  notification_type: string;
  title: string;
  body: string;
  target_type: string;
  target_id: string;
  is_read: boolean;
  created_at: string;
  read_at: string | null;
}

interface PaginatedNotifications {
  count: number;
  next: string | null;
  previous: string | null;
  results: NotificationItem[];
}

interface UnreadCount { unread_count: number; }
interface ReadAllResult { updated_count: number; detail: string; }

function formatDate(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "زمان نامشخص";
  return new Intl.DateTimeFormat("fa-IR", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

export function NotificationCenter({ previewMode = false }: { previewMode?: boolean }) {
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(false);
  const [nextPage, setNextPage] = useState<number | null>(null);
  const [loadingMore, setLoadingMore] = useState(false);
  const [workingId, setWorkingId] = useState<string | null>(null);
  const [markingAll, setMarkingAll] = useState(false);
  const { showToast } = useToast();

  const refreshUnreadCount = useCallback(async () => {
    try {
      const result = await api.get<UnreadCount>("notifications/unread-count/");
      setUnreadCount(result.unread_count);
    } catch {
      // Keep the inbox usable if the badge count request temporarily fails.
    }
  }, []);

  const loadNotifications = useCallback(async () => {
    setLoading(true);
    setNextPage(null);
    try {
      const result = await api.get<PaginatedNotifications>("notifications/");
      setItems(result.results);
      if (result.next) {
        const next = new URL(result.next, window.location.origin);
        const page = Number(next.searchParams.get("page"));
        setNextPage(Number.isInteger(page) && page > 1 ? page : null);
      } else {
        setNextPage(null);
      }
      await refreshUnreadCount();
    } catch {
      showToast({
        tone: "error",
        title: "دریافت اعلان‌ها انجام نشد",
        description: "اتصال را بررسی کنید و دوباره تلاش کنید.",
      });
    } finally {
      setLoading(false);
    }
  }, [refreshUnreadCount, showToast]);

  const loadMore = async () => {
    if (nextPage === null || loadingMore) return;
    setLoadingMore(true);
    try {
      const result = await api.get<PaginatedNotifications>("notifications/?page=" + nextPage);
      setItems(current => {
        const existing = new Set(current.map(item => item.public_id));
        return [...current, ...result.results.filter(item => !existing.has(item.public_id))];
      });
      if (result.next) {
        const next = new URL(result.next, window.location.origin);
        const page = Number(next.searchParams.get("page"));
        setNextPage(Number.isInteger(page) && page > nextPage ? page : null);
      } else {
        setNextPage(null);
      }
    } catch {
      showToast({ tone: "error", title: "دریافت ادامه اعلان‌ها انجام نشد" });
    } finally {
      setLoadingMore(false);
    }
  };

  useEffect(() => {
    if (!previewMode) void refreshUnreadCount();
  }, [refreshUnreadCount, previewMode]);

  useEffect(() => {
    if (open && !previewMode) void loadNotifications();
  }, [open, loadNotifications, previewMode]);

  const markRead = async (item: NotificationItem) => {
    if (item.is_read || workingId) return;
    setWorkingId(item.public_id);
    try {
      const updated = await api.post<NotificationItem>(
        `notifications/${item.public_id}/read/`, {}
      );
      setItems(current => current.map(entry =>
        entry.public_id === updated.public_id ? updated : entry
      ));
      setUnreadCount(current => Math.max(0, current - 1));
    } catch {
      showToast({ tone: "error", title: "خواندن اعلان انجام نشد" });
    } finally {
      setWorkingId(null);
    }
  };

  const markAllRead = async () => {
    if (markingAll || unreadCount === 0) return;
    setMarkingAll(true);
    try {
      const result = await api.post<ReadAllResult>("notifications/read-all/", {});
      setItems(current => current.map(item => ({
        ...item,
        is_read: true,
        read_at: item.read_at ?? new Date().toISOString(),
      })));
      setUnreadCount(0);
      showToast({
        tone: "success",
        title: "اعلان‌ها خوانده شدند",
        description: `${result.updated_count} اعلان به‌روزرسانی شد.`,
      });
    } catch {
      showToast({ tone: "error", title: "به‌روزرسانی اعلان‌ها انجام نشد" });
    } finally {
      setMarkingAll(false);
    }
  };

  return <>
    <button
      type="button"
      className="icon-button notification-button"
      aria-label={unreadCount > 0 ? `اعلان‌ها، ${unreadCount} خوانده‌نشده` : "اعلان‌ها"}
      aria-haspopup="dialog"
      aria-expanded={open}
      onClick={() => setOpen(true)}
    >
      <BellRing size={19} strokeWidth={1.9}/>
      {unreadCount > 0 && <span className="notification-count" aria-hidden="true">{unreadCount > 99 ? "۹۹+" : unreadCount.toLocaleString("fa-IR")}</span>}
    </button>
    <Drawer
      open={open}
      onClose={() => setOpen(false)}
      title="اعلان‌ها"
      description={unreadCount > 0 ? `${unreadCount.toLocaleString("fa-IR")} اعلان خوانده‌نشده` : "همه اعلان‌ها بررسی شده‌اند."}
      side="right"
      footer={<div className="notification-footer">
        <button type="button" className="notification-refresh" onClick={() => void loadNotifications()} disabled={loading || previewMode}>
          <RefreshCw size={16}/> تازه‌سازی
        </button>
        <button type="button" className="notification-read-all" onClick={() => void markAllRead()} disabled={markingAll || unreadCount === 0 || previewMode}>
          {markingAll ? <LoaderCircle size={16} className="notification-spin"/> : <CheckCheck size={16}/>}
          خواندن همه
        </button>
      </div>}
    >
      <div className="notification-list" aria-live="polite">
        {loading && items.length === 0 ? <div className="notification-loading"><LoaderCircle className="notification-spin" size={22}/> در حال دریافت اعلان‌ها...</div>
          : items.length === 0 ? <div className="notification-empty"><Bell size={25}/><strong>{previewMode ? "اعلان‌های نمونه در پیش‌نمایش نمایش داده نمی‌شوند" : "هنوز اعلانی ندارید"}</strong><span>{previewMode ? "برای حفظ صحت اطلاعات، هیچ اعلان ساختگی بارگذاری نشده است." : "وقتی فعالیتی مرتبط با حساب شما رخ دهد، اینجا نمایش داده می‌شود."}</span></div>
          : items.map(item => <article key={item.public_id} className={item.is_read ? "notification-item" : "notification-item notification-item--unread"}>
              <div className="notification-item__dot" aria-hidden="true"/>
              <div className="notification-item__content">
                <strong>{item.title}</strong>
                {item.body && <p>{item.body}</p>}
                <div className="notification-item__meta">
                  {item.actor_name && <span>{item.actor_name}</span>}
                  <time dateTime={item.created_at}>{formatDate(item.created_at)}</time>
                </div>
                {!item.is_read && <button type="button" className="notification-mark-read" onClick={() => void markRead(item)} disabled={workingId !== null}>
                  {workingId === item.public_id ? "در حال ثبت..." : "علامت‌گذاری به‌عنوان خوانده‌شده"}
                </button>}
              </div>
            </article>)}
        {nextPage !== null && <button type="button" className="notification-load-more" onClick={() => void loadMore()} disabled={loadingMore || loading}>
          {loadingMore ? <><LoaderCircle size={16} className="notification-spin"/> در حال دریافت...</> : "نمایش اعلان‌های بیشتر"}
        </button>}
        {!loading && items.length > 0 && nextPage === null && <p className="notification-endnote">همه اعلان‌ها نمایش داده شدند.</p>}
      </div>
    </Drawer>
  </>;
}
