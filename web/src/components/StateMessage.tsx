import type { ReactNode } from "react";

type Props = {
  loading?: boolean;
  error?: string | null;
  empty?: boolean;
  emptyText?: string;
  children?: ReactNode;
};

/** Shared loading / error / empty messaging for CRM list pages. */
export function StateMessage({
  loading,
  error,
  empty,
  emptyText = "Nothing here yet.",
  children,
}: Props) {
  if (error) {
    return <p className="error" role="alert">{error}</p>;
  }
  if (loading) {
    return <p className="muted state-loading">Loading…</p>;
  }
  if (empty) {
    return <p className="muted state-empty">{emptyText}</p>;
  }
  return <>{children}</>;
}
