import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, TextareaHTMLAttributes } from "react";
import { AlertCircle, CheckCircle2, Info, LoaderCircle, type LucideIcon } from "lucide-react";
import "./ui.css";

type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";
type ButtonSize = "sm" | "md" | "lg";

export interface ButtonProps extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, "size"> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  leadingIcon?: ReactNode;
  trailingIcon?: ReactNode;
}

export function Button({
  variant = "primary",
  size = "md",
  loading = false,
  leadingIcon,
  trailingIcon,
  disabled,
  children,
  className = "",
  type = "button",
  ...props
}: ButtonProps) {
  return (
    <button
      {...props}
      type={type}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={`ui-button ui-button--${variant} ui-button--${size} ${className}`.trim()}
    >
      {loading ? <LoaderCircle className="ui-spin" size={17} aria-hidden="true" /> : leadingIcon}
      <span>{children}</span>
      {!loading && trailingIcon}
    </button>
  );
}

export interface IconButtonProps extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, "size"> {
  label: string;
  size?: ButtonSize;
  variant?: "subtle" | "outline";
  icon: ReactNode;
}

export function IconButton({ label, size = "md", variant = "subtle", icon, className = "", type = "button", ...props }: IconButtonProps) {
  return (
    <button
      {...props}
      type={type}
      aria-label={label}
      title={label}
      className={`ui-icon-button ui-icon-button--${size} ui-icon-button--${variant} ${className}`.trim()}
    >
      {icon}
    </button>
  );
}

export function Card({ children, className = "", as: Component = "section" }: {
  children: ReactNode;
  className?: string;
  as?: "section" | "article" | "div";
}) {
  return <Component className={`ui-card ${className}`.trim()}>{children}</Component>;
}

export function CardHeader({ title, description, action }: { title: string; description?: string; action?: ReactNode }) {
  return (
    <div className="ui-card-header">
      <div>
        <h2>{title}</h2>
        {description && <p>{description}</p>}
      </div>
      {action && <div className="ui-card-header__action">{action}</div>}
    </div>
  );
}

type BadgeTone = "neutral" | "info" | "success" | "warning" | "danger" | "violet";
export function Badge({ children, tone = "neutral", dot = false }: { children: ReactNode; tone?: BadgeTone; dot?: boolean }) {
  return <span className={`ui-badge ui-badge--${tone}`}>{dot && <i aria-hidden="true" />}{children}</span>;
}

export interface TextFieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  hint?: string;
  error?: string;
  leadingIcon?: ReactNode;
}
export function TextField({ label, hint, error, leadingIcon, id, className = "", ...props }: TextFieldProps) {
  const fieldId = id ?? props.name;
  const helpId = fieldId ? `${fieldId}-help` : undefined;
  return (
    <div className="ui-field">
      <label htmlFor={fieldId}>{label}{props.required && <span className="ui-required"> *</span>}</label>
      <div className={`ui-input-wrap ${error ? "has-error" : ""}`}>
        {leadingIcon && <span className="ui-input-icon">{leadingIcon}</span>}
        <input {...props} id={fieldId} aria-invalid={Boolean(error)} aria-describedby={error || hint ? helpId : undefined} className={className} />
      </div>
      {(error || hint) && <small id={helpId} className={error ? "ui-field-error" : "ui-field-hint"}>{error ?? hint}</small>}
    </div>
  );
}

export interface TextAreaFieldProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label: string;
  hint?: string;
  error?: string;
}
export function TextAreaField({ label, hint, error, id, className = "", ...props }: TextAreaFieldProps) {
  const fieldId = id ?? props.name;
  const helpId = fieldId ? `${fieldId}-help` : undefined;
  return (
    <div className="ui-field">
      <label htmlFor={fieldId}>{label}{props.required && <span className="ui-required"> *</span>}</label>
      <textarea {...props} id={fieldId} aria-invalid={Boolean(error)} aria-describedby={error || hint ? helpId : undefined} className={className} />
      {(error || hint) && <small id={helpId} className={error ? "ui-field-error" : "ui-field-hint"}>{error ?? hint}</small>}
    </div>
  );
}

type NoticeTone = "info" | "success" | "warning" | "danger";
const noticeIcons: Record<NoticeTone, LucideIcon> = {
  info: Info,
  success: CheckCircle2,
  warning: AlertCircle,
  danger: AlertCircle,
};
export function Notice({ tone = "info", title, children }: { tone?: NoticeTone; title?: string; children: ReactNode }) {
  const Icon = noticeIcons[tone];
  return (
    <div className={`ui-notice ui-notice--${tone}`} role={tone === "danger" ? "alert" : "status"}>
      <Icon size={19} aria-hidden="true" />
      <div>{title && <strong>{title}</strong>}<div>{children}</div></div>
    </div>
  );
}

export function EmptyState({ icon, title, description, action }: { icon?: ReactNode; title: string; description: string; action?: ReactNode }) {
  return (
    <div className="ui-empty-state">
      {icon && <div className="ui-empty-state__icon">{icon}</div>}
      <h3>{title}</h3>
      <p>{description}</p>
      {action && <div className="ui-empty-state__action">{action}</div>}
    </div>
  );
}

export function Skeleton({ width = "100%", height = 16, radius = "md", className = "" }: {
  width?: string | number;
  height?: string | number;
  radius?: "sm" | "md" | "lg" | "pill";
  className?: string;
}) {
  return <span aria-hidden="true" className={`ui-skeleton ui-skeleton--${radius} ${className}`.trim()} style={{ width, height }} />;
}

export function Divider({ label }: { label?: string }) {
  return <div className={label ? "ui-divider ui-divider--label" : "ui-divider"}>{label && <span>{label}</span>}</div>;
}
