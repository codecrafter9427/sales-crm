"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppNav } from "@/components/AppNav";
import { isDemoLoggedIn } from "@/lib/auth";

export default function AppLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const router = useRouter();
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!isDemoLoggedIn()) {
      router.replace("/login");
      return;
    }
    setReady(true);
  }, [router]);

  if (!ready) {
    return (
      <main className="login-page">
        <p className="muted">Checking demo session…</p>
      </main>
    );
  }

  return (
    <div className="shell">
      <AppNav />
      <main className="main">{children}</main>
    </div>
  );
}
