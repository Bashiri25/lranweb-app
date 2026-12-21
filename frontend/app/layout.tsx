import type { Metadata, Viewport } from "next";
import "../src/styles.css";

export const metadata: Metadata = {
  title: {
    default: "ایده‌آفرین | فضای خلق، همکاری و رشد",
    template: "%s | ایده‌آفرین",
  },
  description:
    "ایده‌آفرین؛ فضای یکپارچه خلق ایده، همکاری، بازار و سرمایه‌گذاری",
  applicationName: "ایده‌آفرین",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#f5f7fa",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="fa" dir="rtl">
      <body>{children}</body>
    </html>
  );
}
