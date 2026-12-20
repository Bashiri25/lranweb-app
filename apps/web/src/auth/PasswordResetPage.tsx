import { useEffect, useState, type FormEvent } from "react";
import { ArrowLeft, CheckCircle2, Command, KeyRound, LockKeyhole, ShieldCheck } from "lucide-react";
import { ApiRequestError } from "@lran/api-client";
import { Button, Notice, TextField } from "../components/ui";
import { confirmPasswordReset } from "./api";
import "./auth.css";

export function PasswordResetPage() {
  const params = new URLSearchParams(window.location.search);
  const [uid] = useState(() => params.get("uid") ?? "");
  const [token] = useState(() => params.get("token") ?? "");
  useEffect(() => {
    // Remove the one-time token from the visible URL and subsequent navigation history.
    if (params.has("uid") || params.has("token")) {
      window.history.replaceState({}, document.title, window.location.pathname);
    }
  }, []);
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    if (!uid || !token) {
      setError("پیوند بازیابی ناقص است. از صفحه ورود دوباره درخواست بازیابی بدهید.");
      return;
    }
    if (password !== confirmation) {
      setError("تکرار رمز عبور با رمز جدید یکسان نیست.");
      return;
    }
    setBusy(true);
    try {
      await confirmPasswordReset(uid, token, password);
      setDone(true);
    } catch (cause) {
      if (cause instanceof ApiRequestError && cause.payload) {
        const payload = cause.payload as unknown as Record<string, unknown>;
        const candidate = payload.detail ?? payload.new_password;
        setError(Array.isArray(candidate) ? String(candidate[0]) : typeof candidate === "string" ? candidate : "پیوند بازیابی معتبر نیست یا منقضی شده است.");
      } else {
        setError(cause instanceof Error ? cause.message : "در تغییر رمز عبور مشکلی پیش آمد.");
      }
    } finally {
      setBusy(false);
    }
  }

  return <main className="auth-page" dir="rtl">
    <section className="auth-brand-panel">
      <div className="auth-brand"><span><Command size={23}/></span><div><strong>ایران‌وب</strong><small>فضای رشد و همکاری</small></div></div>
      <div className="auth-brand-copy"><span className="auth-kicker"><ShieldCheck size={15}/> محافظت از حساب</span><h1>دسترسی امن<br/><em>دوباره شروع می‌شود</em></h1><p>یک رمز عبور تازه انتخاب کنید تا دوباره به فضای کاری خود دسترسی داشته باشید.</p></div>
      <div className="auth-brand-foot"><span/> پیوند بازیابی یک‌بارمصرف و زمان‌دار است</div>
    </section>
    <section className="auth-form-panel">
      <div className="auth-mobile-brand"><span><Command size={20}/></span><strong>ایران‌وب</strong></div>
      <div className="auth-form-wrap">
        <div className="auth-heading"><span className="auth-heading-icon"><LockKeyhole size={20}/></span><p>بازیابی حساب</p><h2>{done ? "رمز عبور تغییر کرد" : "انتخاب رمز جدید"}</h2><small>{done ? "اکنون می‌توانید با رمز جدید وارد حساب شوید." : "رمز جدید و تکرار آن را وارد کنید."}</small></div>
        {error && <Notice tone="danger">{error}</Notice>}
        {done ? <Notice tone="success">رمز عبور با موفقیت تغییر کرد و توکن‌های تمدید قبلی باطل شدند. ممکن است توکن‌های دسترسی صادرشده تا پایان اعتبار کوتاه خود همچنان معتبر باشند.</Notice> : <form className="auth-form" onSubmit={submit}>
          <TextField label="رمز عبور جدید" value={password} onChange={event=>setPassword(event.target.value)} placeholder="حداقل ۸ نویسه" type="password" required minLength={8} autoComplete="new-password" leadingIcon={<KeyRound size={16}/>}/>
          <TextField label="تکرار رمز عبور" value={confirmation} onChange={event=>setConfirmation(event.target.value)} placeholder="رمز جدید را دوباره وارد کنید" type="password" required minLength={8} autoComplete="new-password"/>
          <Button type="submit" loading={busy} size="lg">ثبت رمز جدید <ArrowLeft size={17}/></Button>
        </form>}
        <a className="auth-link" href="/">بازگشت به صفحه ورود</a>
        <p className="auth-legal"><CheckCircle2 size={13}/> رمز عبور جدید باید فقط در اختیار شما باشد.</p>
      </div>
    </section>
  </main>;
}
