export function StatusBadge({ status }: { status: string }) {
  const normalized = (status || "UNKNOWN").toUpperCase();
  return <span className={`badge badge-${normalized.toLowerCase()}`}>{normalized}</span>;
}
