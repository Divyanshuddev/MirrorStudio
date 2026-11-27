import type { Metadata } from "next";
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/outfit/400.css";
import "@fontsource/outfit/500.css";
import "@fontsource/outfit/600.css";
import "@fontsource/outfit/700.css";
import "./globals.css";

export const metadata: Metadata = {
  title: "Mirror Studio — Virtual Smart Mirror & 100+ Photo Booth Frames",
  description:
    "Interactive virtual smart mirror and digital photo booth with 100 bespoke mirror frames, local browser photo editing, and instant PNG/JPEG downloads.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="h-full antialiased" suppressHydrationWarning>
      <body
        suppressHydrationWarning
        className="min-h-full bg-[#109457] text-[#111312] font-sans selection:bg-[#111312] selection:text-[#F4F7F5]"
      >
        {children}
      </body>
    </html>
  );
}
