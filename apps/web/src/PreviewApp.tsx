import App from "./App";

export default function PreviewApp() {
  return <div className="preview-mode">
    <div className="preview-mode__notice" role="status">
      <strong>پیش‌نمایش آزمایشی رابط کاربری</strong>
      <span>این نسخه فقط برای مشاهده ظاهر و مسیرهای ناوبری است؛ اطلاعات نمونه است و به حساب یا داده واقعی متصل نیست.</span>
    </div>
    <App />
  </div>;
}
