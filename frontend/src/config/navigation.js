import {
  Activity, Bell, Bookmark, BriefcaseBusiness, Building2, CalendarDays,
  GraduationCap, LayoutDashboard, Lightbulb, MessageCircle, ShoppingBag, ClipboardList, FileText,
  Store, Users, WalletCards, Settings2,
} from "lucide-react";

export const primary = [
  ['home','نمای کلی',LayoutDashboard],['ideas','کشف ایده‌ها',Lightbulb],
  ['community','جامعه و شبکه‌سازی',Users],['experts','متخصصان و خدمات',BriefcaseBusiness],
  ['market','بازار محصولات',ShoppingBag],['investment','سرمایه‌گذاری',WalletCards],
  ['learning','مرکز آموزش',GraduationCap],['events','رویدادها و وبینارها',CalendarDays]
];
export const personal = [
  ['workspace','فضای پروژه‌ها',Building2],['messages','گپ‌ها',MessageCircle],
  ['team','پیدا کردن هم‌تیمی',Users],['tasks','وظایف پروژه',ClipboardList],['documents','اسناد و فایل‌ها',FileText],['saved','ذخیره‌شده‌ها',Bookmark],
  ['notifications','اعلان‌ها',Bell],['my-stores','فروشگاه‌های من',Store],['profile','پروفایل من',Activity],['settings','تنظیمات حساب',Settings2]
];
