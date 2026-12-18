"use client";

export type TraceEvent = {
  node: string;
  status: string;
  tier_used?: string | null;
  ms?: number;
  ts?: number;
  execution_mode?: string;
  probe_type?: string;
  clause_id?: string;
  step_count?: number;
  probe_count?: number;
  detail?: string;
};

const NODE_LABELS: Record<string, string> = {
  validate_target: "Checked Target URL Safety",
  walk_and_probe_funnel: "Walked Checkout Steps",
  probe_completed: "Flagged Behavioral Issue",
  map_ccpa_clauses: "Matched CCPA Clauses",
  generate_remediation_diffs: "Prepared Code Fixes",
  seal_rule4_dossier: "Sealed Compliance Report",
  run_completed: "Audit Complete",
};

export function TraceRail({
  events,
  isRunning,
  executionMode,
  findingCount,
}: {
  events: TraceEvent[];
  isRunning: boolean;
  executionMode: string | null;
  findingCount: number;
}) {
  const totalMs = events.reduce((acc, ev) => acc + (ev.ms ?? 0), 0);

  return (
    <aside
      aria-label="Live audit activity"
      className="card-lift flex w-[360px] shrink-0 flex-col justify-between gap-3 rounded-3xl border border-[#E2E8F0]/80 bg-white p-5"
    >
      <div className="flex flex-col gap-3">
        <div className="flex items-center justify-between pb-1">
          <h2 className="text-base font-bold text-[#0F172A]">Audit Activity</h2>
          <span className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-full bg-[#D6EBFF] px-3 py-1 font-mono text-[11px] font-semibold text-[#1D4ED8]">
            <span
              className={`h-2 w-2 rounded-full bg-[#1D4ED8] ${isRunning ? "animate-pulse" : ""}`}
            />
            {isRunning ? "LIVE" : "DONE"}
          </span>
        </div>

        <div
          aria-live="polite"
          aria-label="Audit activity stream"
          className="flex flex-col gap-2.5"
        >
          {events.length === 0 ? (
            <div className="rounded-2xl bg-[#EFF3F8] p-4 text-xs text-[#475569]">
              Start an audit to watch live checkout traversal and probe checks stream in.
            </div>
          ) : (
            events.map((ev, idx) => {
              const isViolation = ev.status === "violation" || ev.status === "error";
              const isVerified =
                ev.node === "seal_rule4_dossier" ||
                (ev.node === "run_completed" && findingCount === 0);
              const cardBg = isViolation
                ? "bg-[#FADBD8] text-[#7F1D1D]"
                : isVerified
                  ? "bg-[#CEF3DC] text-[#0F5132]"
                  : "bg-[#EFF3F8] text-[#0F172A]";
              return (
                <div
                  key={`${ev.node}-${idx}`}
                  className={`flex flex-col gap-1 rounded-2xl p-3.5 ${cardBg}`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[13px] font-bold">{NODE_LABELS[ev.node] ?? ev.node}</span>
                    <span className="shrink-0 whitespace-nowrap rounded-full bg-white px-2.5 py-0.5 font-mono text-[11px] font-semibold text-[#334155]">
                      {ev.ms ?? 0}ms
                    </span>
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5 text-xs opacity-90">
                    {ev.clause_id && <span className="font-mono font-bold">{ev.clause_id}</span>}
                    {ev.probe_type && <span>· {ev.probe_type.replaceAll("_", " ")}</span>}
                    {ev.tier_used && <span>· model: {ev.tier_used}</span>}
                    {ev.detail && <span>{ev.detail}</span>}
                    {!ev.clause_id && !ev.probe_type && !ev.detail && (
                      <span>Status: {ev.status}</span>
                    )}
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>

      <div className="flex items-center justify-between rounded-2xl bg-[#EFF3F8] px-4 py-3">
        <span className="font-mono text-xs font-medium text-[#334155]">
          {executionMode ? `Mode: ${executionMode}` : `Total: ${totalMs}ms`}
        </span>
        <span
          className={`font-mono text-xs font-bold ${
            findingCount > 0 ? "text-[#B91C1C]" : "text-[#15803D]"
          }`}
        >
          {findingCount} {findingCount === 1 ? "Issue" : "Issues"}
        </span>
      </div>
    </aside>
  );
}
