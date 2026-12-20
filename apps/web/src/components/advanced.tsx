import {
  createContext, createPortal, useCallback, useContext, useEffect, useId, useMemo, useRef, useState,
  type KeyboardEvent, type ReactNode, type SelectHTMLAttributes,
} from "react";
import { CheckCircle2, Info, X, XCircle, AlertTriangle } from "lucide-react";
import { EmptyState } from "./ui";
import "./advanced.css";

interface OverlayProps {
  open: boolean;
  onClose: () => void;
  title: string;
  description?: string;
  children: ReactNode;
  footer?: ReactNode;
  closeLabel?: string;
  closeOnBackdrop?: boolean;
}

function Overlay({ open, onClose, title, description, children, footer, closeLabel = "بستن", closeOnBackdrop = true, panelClass }: OverlayProps & { panelClass: string }) {
  const titleId = useId();
  const descriptionId = useId();
  const panelRef = useRef<HTMLDivElement>(null);
  const closeRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    const previousFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const frame = window.requestAnimationFrame(() => closeRef.current?.focus());

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.stopPropagation();
        onClose();
      }
      if (event.key === "Tab" && panelRef.current) {
        const focusable = panelRef.current.querySelectorAll<HTMLElement>(
          'button:not([disabled]),a[href],input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])'
        );
        if (!focusable.length) {
          event.preventDefault();
          panelRef.current.focus();
          return;
        }
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }
    };
    document.addEventListener("keydown", onKeyDown);
    return () => {
      window.cancelAnimationFrame(frame);
      document.removeEventListener("keydown", onKeyDown);
      document.body.style.overflow = previousOverflow;
      previousFocus?.focus();
    };
  }, [open, onClose]);

  if (!open) return null;
  return createPortal(
    <div className="ui-overlay" onMouseDown={(event) => {
      if (closeOnBackdrop && event.target === event.currentTarget) onClose();
    }}>
      <section
        ref={panelRef}
        className={`ui-overlay__panel ${panelClass}`}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        aria-describedby={description ? descriptionId : undefined}
        tabIndex={-1}
      >
        <header className="ui-overlay__header">
          <div><h2 id={titleId}>{title}</h2>{description && <p id={descriptionId}>{description}</p>}</div>
          <button ref={closeRef} type="button" className="ui-overlay__close" onClick={onClose} aria-label={closeLabel}><X size={18}/></button>
        </header>
        <div className="ui-overlay__body">{children}</div>
        {footer && <footer className="ui-overlay__footer">{footer}</footer>}
      </section>
    </div>,
    document.body
  );
}

export function Modal(props: OverlayProps) {
  return <Overlay {...props} panelClass="ui-modal"/>;
}

export function Drawer({ side = "right", ...props }: OverlayProps & { side?: "right" | "left" }) {
  return <Overlay {...props} panelClass={`ui-drawer ui-drawer--${side}`}/>;
}

export interface TabItem {
  value: string;
  label: string;
  content: ReactNode;
  disabled?: boolean;
  count?: number;
}
export function Tabs({ items, value, defaultValue, onChange, ariaLabel = "بخش‌های صفحه" }: {
  items: TabItem[];
  value?: string;
  defaultValue?: string;
  onChange?: (value: string) => void;
  ariaLabel?: string;
}) {
  const [internalValue, setInternalValue] = useState(defaultValue ?? items[0]?.value ?? "");
  const selected = value ?? internalValue;
  const baseId = useId();
  const activeIndex = Math.max(0, items.findIndex(item => item.value === selected && !item.disabled));
  const select = (next: string) => {
    if (value === undefined) setInternalValue(next);
    onChange?.(next);
  };
  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const enabled = items.map((item, index) => ({ item, index })).filter(entry => !entry.item.disabled);
    if (!enabled.length) return;
    const current = enabled.findIndex(entry => entry.item.value === selected);
    let next = current;
    if (event.key === "Home") next = 0;
    else if (event.key === "End") next = enabled.length - 1;
    else next = (current + (event.key === "ArrowLeft" ? 1 : -1) + enabled.length) % enabled.length;
    const target = enabled[next];
    select(target.item.value);
    document.getElementById(`${baseId}-tab-${target.index}`)?.focus();
  };
  const active = items[activeIndex];
  if (!items.length) return null;
  return (
    <div className="ui-tabs">
      <div className="ui-tabs__list" role="tablist" aria-label={ariaLabel} onKeyDown={onKeyDown}>
        {items.map((item, index) => <button
          key={item.value}
          id={`${baseId}-tab-${index}`}
          type="button"
          role="tab"
          aria-selected={selected === item.value}
          aria-controls={`${baseId}-panel-${index}`}
          tabIndex={selected === item.value ? 0 : -1}
          disabled={item.disabled}
          onClick={() => select(item.value)}
          className="ui-tabs__tab"
        >{item.label}{item.count !== undefined && <span>{item.count}</span>}</button>)}
      </div>
      {active && <div id={`${baseId}-panel-${activeIndex}`} className="ui-tabs__panel" role="tabpanel" aria-labelledby={`${baseId}-tab-${activeIndex}`} tabIndex={0}>{active.content}</div>}
    </div>
  );
}

export interface SelectOption { value: string; label: string; disabled?: boolean; }
export function SelectField({ label, options, hint, error, id, ...props }: SelectHTMLAttributes<HTMLSelectElement> & {
  label: string;
  options: SelectOption[];
  hint?: string;
  error?: string;
}) {
  const fieldId = id ?? props.name;
  const helpId = fieldId ? `${fieldId}-help` : undefined;
  return (
    <div className="ui-field">
      <label htmlFor={fieldId}>{label}{props.required && <span className="ui-required"> *</span>}</label>
      <select {...props} id={fieldId} aria-invalid={Boolean(error)} aria-describedby={error || hint ? helpId : undefined} className={`ui-select ${props.className ?? ""}`.trim()}>
        {options.map(option => <option key={option.value} value={option.value} disabled={option.disabled}>{option.label}</option>)}
      </select>
      {(error || hint) && <small id={helpId} className={error ? "ui-field-error" : "ui-field-hint"}>{error ?? hint}</small>}
    </div>
  );
}

export interface TableColumn<T> {
  key: string;
  header: string;
  render: (row: T) => ReactNode;
  align?: "right" | "center" | "left";
  width?: string;
}
export function DataTable<T>({ columns, rows, getRowKey, emptyTitle = "داده‌ای برای نمایش نیست", emptyDescription = "با ایجاد یا تغییر فیلترها، اطلاعات این بخش نمایش داده می‌شود.", caption, rowLabel }: {
  columns: TableColumn<T>[];
  rows: T[];
  getRowKey: (row: T) => string;
  emptyTitle?: string;
  emptyDescription?: string;
  caption?: string;
  rowLabel?: string;
}) {
  return <div className="ui-table-wrap">
    <table className="ui-table">
      {caption && <caption>{caption}</caption>}
      <thead><tr>{columns.map(column => <th key={column.key} scope="col" style={{ width: column.width }} className={`is-${column.align ?? "right"}`}>{column.header}</th>)}</tr></thead>
      <tbody>
        {rows.map(row => <tr key={getRowKey(row)}>{columns.map(column => <td key={column.key} className={`is-${column.align ?? "right"}`}>{column.render(row)}</td>)}</tr>)}
      </tbody>
    </table>
    {rows.length === 0 && <EmptyState title={emptyTitle} description={emptyDescription}/>}
    {rowLabel && rows.length > 0 && <span className="ui-table-sr-only">{rowLabel}: {rows.length}</span>}
  </div>;
}

type ToastTone = "success" | "error" | "info" | "warning";
interface ToastMessage { id: number; tone: ToastTone; title: string; description?: string; }
interface ToastContextValue { showToast: (message: Omit<ToastMessage, "id">) => void; dismissToast: (id: number) => void; }
const ToastContext = createContext<ToastContextValue | null>(null);
let toastSequence = 0;
const toastIcons = { success: CheckCircle2, error: XCircle, info: Info, warning: AlertTriangle };

export function ToastProvider({ children, duration = 5000 }: { children: ReactNode; duration?: number }) {
  const [messages, setMessages] = useState<ToastMessage[]>([]);
  const timers = useRef<Map<number, number>>(new Map());
  const dismissToast = useCallback((id: number) => {
    const timer = timers.current.get(id);
    if (timer !== undefined) window.clearTimeout(timer);
    timers.current.delete(id);
    setMessages(current => current.filter(message => message.id !== id));
  }, []);
  const showToast = useCallback((message: Omit<ToastMessage, "id">) => {
    const id = ++toastSequence;
    setMessages(current => [...current.slice(-3), { ...message, id }]);
    const timer = window.setTimeout(() => dismissToast(id), duration);
    timers.current.set(id, timer);
  }, [dismissToast, duration]);
  useEffect(() => () => timers.current.forEach(timer => window.clearTimeout(timer)), []);
  const context = useMemo(() => ({ showToast, dismissToast }), [showToast, dismissToast]);
  return <ToastContext.Provider value={context}>
    {children}
    <div className="ui-toast-region" aria-live="polite" aria-relevant="additions removals">
      {messages.map(message => {
        const Icon = toastIcons[message.tone];
        return <div key={message.id} className={`ui-toast ui-toast--${message.tone}`} role={message.tone === "error" ? "alert" : "status"}>
          <Icon size={19} aria-hidden="true"/>
          <div className="ui-toast__copy"><strong>{message.title}</strong>{message.description && <p>{message.description}</p>}</div>
          <button type="button" onClick={() => dismissToast(message.id)} aria-label="بستن پیام"><X size={16}/></button>
        </div>;
      })}
    </div>
  </ToastContext.Provider>;
}

export function useToast() {
  const context = useContext(ToastContext);
  if (!context) throw new Error("useToast باید داخل ToastProvider استفاده شود.");
  return context;
}
