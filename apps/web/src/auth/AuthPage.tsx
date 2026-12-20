import { useState, type FormEvent } from "react";
import { ArrowLeft, CheckCircle2, Command, KeyRound, LockKeyhole, Mail, Phone, ShieldCheck, UserRound } from "lucide-react";
import { Button, Notice, TextField } from "../components/ui";
import { confirmLoginCode, confirmPhoneVerification, passwordLogin, registerAccount, requestLoginCode, requestPhoneVerification, requestPasswordReset } from "./api";
import { useAuthStore } from "./session";
import { ApiRequestError } from "@lran/api-client";
import "./auth.css";

type Mode = "login" | "register" | "otp" | "reset";
export function AuthPage() {
  const [mode, setMode] = useState<Mode>("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setNotice("");
    setBusy(true);
    try {
      if (mode === "register") {
        await registerAccount({ username: username.trim(), password, display_name: displayName.trim(), phone_number: phone.trim(), email: email.trim() || undefined });
        await passwordLogin(username.trim(), password);
        setNotice("حساب ساخته شد و وارد شدید. برای فعال‌سازی کامل، شماره موبایل خود را تأیید کنید.");
      } else if (mode === "login") {
        await passwordLogin(username.trim(), password);
      } else if (mode === "reset") {
        await requestPasswordReset(email.trim());
        setNotice("اگر حساب فعالی با این ایمیل وجود داشته باشد، راهنمای بازیابی ارسال می‌شود.");
      } else {
        await confirmLoginCode(phone.trim(), code.trim());
      }
    } catch (cause) {
      setError(readableError(cause));
    } finally {
      setBusy(false);
    }
  }

  async function sendCode() {
    setError("");
    setNotice("");
    setBusy(true);
    try {
      await requestLoginCode(phone.trim());
      setOtpSent(true);
      setNotice("اگر این شماره متعلق به حساب فعال و تأییدشده باشد، کد ورود ارسال می‌شود.");
      setMode("otp");
    } catch (cause) {
      setError(readableError(cause));
    } finally {
      setBusy(false);
    }
  }

  return <main className="auth-page" dir="rtl">
    <section className="auth-brand-panel">
      <div className="auth-brand"><span><Command size={23}/></span><div><strong>ایران‌وب</strong><small>فضای رشد و همکاری</small></div></div>
      <div className="auth-brand-copy">
        <span className="auth-kicker"><ShieldCheck size={15}/> فضای امن همکاری و نوآوری</span>
        <h1>ایده‌ها را به<br/><em>اتفاق‌های بزرگ</em> تبدیل کن.</h1>
        <p>برای ارتباط، ساخت تیم، مدیریت پروژه و پیش‌برد ایده‌ها وارد فضای کاری خودت شو.</p>
      </div>
      <div className="auth-brand-foot"><span/> دسترسی امن و یکپارچه به فضای کاری شما</div>
    </section>
    <section className="auth-form-panel">
      <div className="auth-mobile-brand"><span><Command size={20}/></span><strong>ایران‌وب</strong></div>
      <div className="auth-form-wrap">
        <div className="auth-heading">
          <span className="auth-heading-icon">{mode === "register" ? <UserRound size={20}/> : mode === "otp" ? <Phone size={20}/> : <LockKeyhole size={20}/>}</span>
          <p>{mode === "register" ? "شروع مسیر جدید" : mode === "otp" ? "ورود با کد یک‌بارمصرف" : mode === "reset" ? "بازیابی دسترسی" : "خوش برگشتی"}</p>
          <h2>{mode === "register" ? "ساخت حساب کاربری" : mode === "otp" ? "تأیید شماره موبایل" : mode === "reset" ? "بازیابی رمز عبور" : "ورود به حساب"}</h2>
          <small>{mode === "register" ? "اطلاعات اولیه را وارد کن تا حساب خودت را بسازی." : mode === "otp" ? "شماره موبایل تأییدشده و کد دریافتی را وارد کن." : mode === "reset" ? "ایمیل حساب را وارد کن تا در صورت وجود حساب، راهنمای بازیابی ارسال شود." : "برای ادامه به فضای کاری خود وارد شو."}</small>
        </div>

        {error && <Notice tone="danger">{error}</Notice>}
        {notice && <Notice tone="success">{notice}</Notice>}

        <form className="auth-form" onSubmit={submit}>
          {mode === "reset" ? <TextField label="ایمیل حساب" value={email} onChange={event=>setEmail(event.target.value)} placeholder="name@example.com" type="email" required autoComplete="email" leadingIcon={<Mail size={16}/>}/> : mode === "register" ? <>
            <TextField label="نام نمایشی" value={displayName} onChange={event=>setDisplayName(event.target.value)} placeholder="نامی که دیگران می‌بینند" required autoComplete="name"/>
            <TextField label="نام کاربری" value={username} onChange={event=>setUsername(event.target.value)} placeholder="یک نام کاربری انتخاب کن" required autoComplete="username"/>
            <TextField label="شماره موبایل" value={phone} onChange={event=>setPhone(event.target.value)} placeholder="+989121234567" required inputMode="tel" autoComplete="tel" leadingIcon={<Phone size={16}/>}/>
            <TextField label="ایمیل (اختیاری)" value={email} onChange={event=>setEmail(event.target.value)} placeholder="name@example.com" type="email" autoComplete="email" leadingIcon={<Mail size={16}/>}/>
            <TextField label="رمز عبور" value={password} onChange={event=>setPassword(event.target.value)} placeholder="حداقل ۸ نویسه" type="password" required minLength={8} autoComplete="new-password" leadingIcon={<KeyRound size={16}/>}/>
          </> : mode === "login" ? <>
            <TextField label="نام کاربری" value={username} onChange={event=>setUsername(event.target.value)} placeholder="نام کاربری حساب" required autoComplete="username"/>
            <TextField label="رمز عبور" value={password} onChange={event=>setPassword(event.target.value)} placeholder="رمز عبور" type="password" required autoComplete="current-password" leadingIcon={<KeyRound size={16}/>}/>
          </> : <>
            <TextField label="شماره موبایل" value={phone} onChange={event=>setPhone(event.target.value)} placeholder="+989121234567" required inputMode="tel" autoComplete="tel" leadingIcon={<Phone size={16}/>}/>
            <TextField label="کد شش‌رقمی" value={code} onChange={event=>setCode(event.target.value.replace(/\D/g,"").slice(0,6))} placeholder="------" required inputMode="numeric" autoComplete="one-time-code" maxLength={6}/>
          </>}
          <Button type="submit" loading={busy} size="lg">{mode === "register" ? "ساخت حساب و ورود" : mode === "otp" ? "تأیید و ورود" : mode === "reset" ? "ارسال راهنمای بازیابی" : "ورود به ایران‌وب"} <ArrowLeft size={17}/></Button>
        </form>

        {mode === "login" && <>
          <button className="auth-link auth-otp-link" type="button" onClick={()=>{setError("");setNotice("");setOtpSent(false);setMode("otp");}}>ورود با کد پیامکی</button>
          <button className="auth-link" type="button" onClick={()=>{setError("");setNotice("");setMode("reset");}}>رمز عبور را فراموش کرده‌ام</button>
        </>}
        {mode === "reset" && <button className="auth-link" type="button" onClick={()=>{setMode("login");setError("");setNotice("");}}>بازگشت به ورود</button>}
        {mode === "otp" && <button className="auth-link" type="button" disabled={busy || !phone.trim()} onClick={sendCode}>{otpSent ? "ارسال دوباره کد" : "ارسال کد ورود"}</button>}
        <div className="auth-switch">
          {mode === "register" ? <>قبلاً حساب ساخته‌ای؟ <button type="button" onClick={()=>{setMode("login");setError("");setNotice("");}}>وارد شو</button></> : mode === "reset" ? <>به حساب خود دسترسی داری؟ <button type="button" onClick={()=>{setMode("login");setError("");setNotice("");}}>وارد شو</button></> :
            <>حساب کاربری نداری؟ <button type="button" onClick={()=>{setMode("register");setError("");setNotice("");}}>ثبت‌نام کن</button></>}
        </div>
        <p className="auth-legal"><CheckCircle2 size={13}/> اطلاعات ورود فقط برای احراز هویت استفاده می‌شود.</p>
      </div>
    </section>
  </main>;
}

function readableError(error: unknown) {
  if (error instanceof ApiRequestError && error.payload) {
    const payload = error.payload as unknown as Record<string, unknown>;
    for (const candidate of [payload.detail, payload.message, ...Object.values(payload)]) {
      if (typeof candidate === "string") return candidate;
      if (Array.isArray(candidate)) {
        const first = candidate.find(item => typeof item === "string");
        if (typeof first === "string") return first;
      }
    }
  }
  if (error instanceof Error) {
    if (error.message.includes("Failed to fetch")) return "ارتباط با سرور برقرار نشد. نشانی API و وضعیت سرور را بررسی کنید.";
    return error.message || "در انجام درخواست مشکلی پیش آمد.";
  }
  return "در انجام درخواست مشکلی پیش آمد. دوباره تلاش کنید.";
}

export function PhoneVerificationPage() {
  const user = useAuthStore(state => state.user);
  const [phone, setPhone] = useState(user?.phone_number ?? "");
  const [code, setCode] = useState("");
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function sendCode() {
    setBusy(true); setError(""); setNotice("");
    try {
      await requestPhoneVerification(phone.trim());
      setSent(true);
      setNotice("اگر درگاه پیامک فعال باشد، کد تأیید برای شماره واردشده ارسال می‌شود.");
    } catch (cause) {
      setError(readableError(cause));
    } finally { setBusy(false); }
  }

  async function verify(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      await confirmPhoneVerification(code.trim());
    } catch (cause) {
      setError(readableError(cause));
    } finally { setBusy(false); }
  }

  return <main className="auth-page" dir="rtl">
    <section className="auth-brand-panel">
      <div className="auth-brand"><span><Command size={23}/></span><div><strong>ایران‌وب</strong><small>فضای رشد و همکاری</small></div></div>
      <div className="auth-brand-copy"><span className="auth-kicker"><ShieldCheck size={15}/> تکمیل امنیت حساب</span><h1>یک قدم تا<br/><em>تکمیل حساب</em></h1><p>برای محافظت از حساب و فعال‌شدن ورود پیامکی، شماره موبایل خود را تأیید کنید.</p></div>
      <div className="auth-brand-foot"><span/> کد یک‌بارمصرف فقط برای تأیید شماره استفاده می‌شود</div>
    </section>
    <section className="auth-form-panel">
      <div className="auth-mobile-brand"><span><Command size={20}/></span><strong>ایران‌وب</strong></div>
      <div className="auth-form-wrap">
        <div className="auth-heading"><span className="auth-heading-icon"><Phone size={20}/></span><p>تأیید هویت</p><h2>تأیید شماره موبایل</h2><small>شماره موبایل برای بازیابی حساب و ورود امن استفاده می‌شود.</small></div>
        {error && <Notice tone="danger">{error}</Notice>}
        {notice && <Notice tone="success">{notice}</Notice>}
        <div className="auth-form">
          <TextField label="شماره موبایل" value={phone} onChange={event=>{setPhone(event.target.value);setSent(false);}} placeholder="+989121234567" required inputMode="tel" autoComplete="tel" leadingIcon={<Phone size={16}/>}/>
          <Button type="button" loading={busy} onClick={sendCode}>ارسال کد تأیید</Button>
          {sent && <form onSubmit={verify} className="auth-form">
            <TextField label="کد شش‌رقمی" value={code} onChange={event=>setCode(event.target.value.replace(/\D/g,"").slice(0,6))} placeholder="------" required inputMode="numeric" autoComplete="one-time-code" maxLength={6}/>
            <Button type="submit" loading={busy} size="lg">تأیید شماره و ادامه <ArrowLeft size={17}/></Button>
          </form>}
        </div>
        <p className="auth-legal"><CheckCircle2 size={13}/> پس از تأیید، وارد فضای کاری خود می‌شوید.</p>
      </div>
    </section>
  </main>;
}
