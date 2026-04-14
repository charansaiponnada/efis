"use client";
import "./globals.css";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  ShieldAlert, LayoutDashboard, FileText, Activity, ChevronRight
} from "lucide-react";
import { clsx } from "clsx";

const navItems = [
  { href: "/", icon: LayoutDashboard, label: "Dashboard" },
  { href: "/reports", icon: FileText, label: "Reports" },
];

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="flex h-screen overflow-hidden">
          {/* Sidebar */}
          <aside className="w-56 flex-shrink-0 bg-slate-950 border-r border-slate-800 flex flex-col">
            {/* Logo */}
            <div className="h-16 flex items-center gap-3 px-5 border-b border-slate-800">
              <div className="w-8 h-8 rounded-lg bg-indigo-600 flex items-center justify-center">
                <ShieldAlert size={16} className="text-white" />
              </div>
              <div>
                <p className="text-sm font-bold text-white tracking-tight">EFIS</p>
                <p className="text-[10px] text-slate-500 leading-none">Fraud Intelligence</p>
              </div>
            </div>

            {/* Nav */}
            <nav className="flex-1 px-3 py-4 space-y-1">
              {navItems.map(({ href, icon: Icon, label }) => (
                <NavLink key={href} href={href} icon={Icon} label={label} />
              ))}
            </nav>

            {/* Footer */}
            <div className="px-5 py-4 border-t border-slate-800">
              <div className="flex items-center gap-2">
                <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                <span className="text-xs text-slate-500">System online</span>
              </div>
            </div>
          </aside>

          {/* Main */}
          <main className="flex-1 overflow-y-auto bg-slate-950">
            {children}
          </main>
        </div>
      </body>
    </html>
  );
}

function NavLink({
  href, icon: Icon, label
}: { href: string; icon: any; label: string }) {
  const pathname = usePathname();
  const active = pathname === href || (href !== "/" && pathname.startsWith(href));
  return (
    <Link
      href={href}
      className={clsx(
        "flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors group",
        active
          ? "bg-indigo-600/20 text-indigo-400 font-medium"
          : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/60"
      )}
    >
      <Icon size={16} />
      <span className="flex-1">{label}</span>
      {active && <ChevronRight size={12} className="text-indigo-400" />}
    </Link>
  );
}
