"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { clearDemoSession, getDemoEmail } from "@/lib/auth";
import { useEffect, useState } from "react";

const links = [
  { href: "/", label: "Dashboard", soon: false },
  { href: "/inbox", label: "Inbox", soon: false },
  { href: "/contacts", label: "Contacts", soon: false },
  { href: "/duplicates", label: "Duplicates", soon: false },
  { href: "/leads", label: "Leads", soon: false },
  { href: "/deals", label: "Deals", soon: false },
  { href: "/pipeline", label: "Pipeline", soon: false },
  { href: "/tasks", label: "Tasks", soon: false },
  { href: "/reports", label: "Reports", soon: false },
];

export function AppNav() {
  const pathname = usePathname();
  const router = useRouter();
  const [email, setEmail] = useState<string | null>(null);

  useEffect(() => {
    setEmail(getDemoEmail());
  }, []);

  function logout() {
    clearDemoSession();
    router.push("/login");
  }

  return (
    <aside className="sidebar">
      <div className="brand">
        <span className="brand-mark">SC</span>
        <div>
          <strong>Sales CRM</strong>
          <small>Milestone 4</small>
        </div>
      </div>
      <nav>
        {links.map((link) => {
          const active = pathname === link.href;
          return (
            <Link
              key={link.href}
              href={link.href}
              className={active ? "nav-link active" : "nav-link"}
            >
              {link.label}
              {link.soon ? <span className="soon-chip">Soon</span> : null}
            </Link>
          );
        })}
      </nav>
      <div className="sidebar-footer">
        <p className="muted">{email ?? "Not signed in"}</p>
        <button type="button" className="ghost" onClick={logout}>
          Sign out
        </button>
      </div>
    </aside>
  );
}
