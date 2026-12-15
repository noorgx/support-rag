import "./globals.css";
import type { ReactNode } from "react";

export const metadata = { title: "Help center", description: "Support assistant demo" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (<html lang="en"><body className="bg-zinc-50 text-zinc-900 antialiased">{children}</body></html>);
}
