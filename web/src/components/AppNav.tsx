"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { clearDemoSession, getDemoEmail } from "@/lib/auth";
import { useEffect, useState } from "react";

const sections: { label: string; links: { href: string; label: string }[] }[] =
  [
    {
      label: "Focus",
      links: [
        { href: "/", label: "Dashboard" },
        { href: "/inbox", label: "Inbox" },
        { href: "/tasks", label: "Tasks" },
      ],
    },
    {
      label: "Pipeline",
      links: [
        { href: "/pipeline", label: "Pipeline" },
        { href: "/deals", label: "Deals" },
        { href: "/leads", label: "Leads" },
      ],
    },
    {
      label: "Directory",
      links: [
        { href: "/contacts", label: "Contacts" },
        { href: "/duplicates", label: "Duplicates" },
      ],
    },
    {
      label: "Insights",
      links: [
        { href: "/reports", label: "Reports" },
        { href: "/audit", label: "Audit" },
      ],
    },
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
          <small>Close the next action</small>
        </div>
      </div>
      <nav>
        {sections.map((section) => (
          <div key={section.label}>
            <p className="nav-section">{section.label}</p>
            {section.links.map((link) => {
              const active = pathname === link.href;
              return (
                <Link
                  key={link.href}
                  href={link.href}
                  className={active ? "nav-link active" : "nav-link"}
                >
                  {link.label}
                </Link>
              );
            })}
          </div>
        ))}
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
