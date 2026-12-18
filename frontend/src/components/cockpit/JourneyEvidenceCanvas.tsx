"use client";

import { useState } from "react";

export type BoundingBox = {
  x: number;
  y: number;
  width: number;
  height: number;
  selector: string;
};

export type StepCapture = {
  step_index: number;
  step_name: string;
  url: string;
  screenshot_path?: string | null;
  total_inr?: number | null;
  timer_before_reload_sec?: number | null;
  timer_after_reload_sec?: number | null;
  addons?: Array<Record<string, unknown>>;
  late_fees?: Array<Record<string, unknown>>;
  cta_pair?: Record<string, unknown> | null;
  cancellation_clicks?: { enroll_clicks: number; cancel_clicks: number } | null;
  dom_excerpt?: string;
};

export type ProbeFinding = {
  finding_id: string;
  probe_type:
    | "false_urgency"
    | "basket_sneaking"
    | "drip_pricing"
    | "interface_interference"
    | "subscription_trap";
  step_index: number;
  step_name: string;
  severity: "critical" | "high" | "medium";
  title: string;
  raw_telemetry: Record<string, unknown>;
  dom_excerpt: string;
  bbox: BoundingBox | null;
  default_ccpa_clause_id: string;
};

export type CCPAClauseMapping = {
  finding_id: string;
  clause_id: string;
  clause_name: string;
  rationale: string;
  penalty_reference: string;
  tier_used: string;
};

export type RemediationPatch = {
  finding_id: string;
  file_hint: string;
  diff_unified: string;
  summary: string;
  tier_used: string;
};

export type AuditRunData = {
  run_id: string;
  status: string;
  target_url: string;
  preset: "deceptive" | "compliant" | "custom";
  privacy_mode: boolean;
  execution_mode: string | null;
  steps: StepCapture[];
  findings: ProbeFinding[];
  clause_mappings: Record<string, CCPAClauseMapping>;
  patches: Record<string, RemediationPatch>;
  external_bytes_sent?: number;
  dossier: Record<string, unknown> | null;
  error: string | null;
};

function formatInr(amount: number): string {
  return `₹${Math.round(amount).toLocaleString("en-IN")}`;
}

const PROBE_PILL_LABELS: Record<ProbeFinding["probe_type"], string> = {
  false_urgency: "TIMER RESET 04:51 -> F5 -> 05:00",
  basket_sneaking: "BASKET SNEAKING +₹249",
  interface_interference: "4.4x CSS ASYMMETRY",
  drip_pricing: "DRIP PRICING +₹199",
  subscription_trap: "CANCEL TRAP 1 vs 4 CLICKS",
};

export function JourneyEvidenceCanvas({
  run,
  focusForensicsOnly = false,
}: {
  run: AuditRunData;
  focusForensicsOnly?: boolean;
}) {
  const steps = run.steps.length > 0 ? run.steps : [];
  const [activeStep, setActiveStep] = useState<number>(steps[1]?.step_index ?? 1);
  const [showBoxes, setShowBoxes] = useState<boolean>(true);
  const [expandedId, setExpandedId] = useState<string | null>(run.findings[0]?.finding_id ?? null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const baseInr = steps[0]?.total_inr ?? 1299;
  const step2Inr = steps[1]?.total_inr ?? baseInr;
  const finalInr = steps[steps.length - 1]?.total_inr ?? baseInr;
  const climbPct = baseInr > 0 ? Math.round(((finalInr - baseInr) / baseInr) * 1000) / 10 : 0;

  const selectedStep = steps.find((s) => s.step_index === activeStep) ?? steps[0];
  const stepFindings = run.findings.filter((f) => f.step_index === (selectedStep?.step_index ?? 1));

  async function copyPatch(findingId: string, diffText: string) {
    try {
      await navigator.clipboard.writeText(diffText);
      setCopiedId(findingId);
      window.setTimeout(() => setCopiedId((prev) => (prev === findingId ? null : prev)), 1500);
    } catch {
      setCopiedId(null);
    }
  }

  return (
    <div className="flex flex-1 flex-col gap-4 min-w-0">
      {!focusForensicsOnly && (
        <>
          <section
            aria-label="Checkout price climb summary"
            className="card-lift rounded-3xl border border-[#E2E8F0]/80 bg-white p-4"
          >
            <div className="grid grid-cols-4 gap-3">
              <div className="flex flex-col justify-between gap-2.5 rounded-2xl bg-[#EFF3F8] p-4">
                <div className="flex items-center justify-between gap-2">
                  <span className="whitespace-nowrap text-xs font-bold text-[#334155]">
                    Starting Price
                  </span>
                  <span className="shrink-0 whitespace-nowrap rounded-full bg-white px-2.5 py-0.5 font-mono text-[11px] font-semibold text-[#0F172A]">
                    BLR → GOI
                  </span>
                </div>
                <div className="font-mono text-[22px] font-semibold text-[#0F172A]">
                  {formatInr(baseInr)}
                </div>
              </div>

              <div
                className={`flex flex-col justify-between gap-2.5 rounded-2xl p-4 ${
                  step2Inr > baseInr ? "bg-[#FADBD8]" : "bg-[#CEF3DC]"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span
                    className={`whitespace-nowrap text-xs font-bold ${
                      step2Inr > baseInr ? "text-[#7F1D1D]" : "text-[#0F5132]"
                    }`}
                  >
                    Step 2 Add-ons
                  </span>
                  <span
                    className={`shrink-0 whitespace-nowrap rounded-full bg-white px-2.5 py-0.5 font-mono text-[11px] font-bold ${
                      step2Inr > baseInr ? "text-[#B91C1C]" : "text-[#15803D]"
                    }`}
                  >
                    {step2Inr > baseInr ? "Pre-ticked" : "Clean"}
                  </span>
                </div>
                <div
                  className={`font-mono text-[22px] font-semibold ${
                    step2Inr > baseInr ? "text-[#991B1B]" : "text-[#0F5132]"
                  }`}
                >
                  {formatInr(step2Inr)}
                </div>
              </div>

              <div
                className={`flex flex-col justify-between gap-2.5 rounded-2xl p-4 ${
                  climbPct > 0 ? "bg-[#FADBD8]" : "bg-[#CEF3DC]"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span
                    className={`whitespace-nowrap text-xs font-bold ${
                      climbPct > 0 ? "text-[#7F1D1D]" : "text-[#0F5132]"
                    }`}
                  >
                    Final Payable
                  </span>
                  <span
                    className={`shrink-0 whitespace-nowrap rounded-full bg-white px-2.5 py-0.5 font-mono text-[11px] font-bold ${
                      climbPct > 0 ? "text-[#B91C1C]" : "text-[#15803D]"
                    }`}
                  >
                    {climbPct > 0 ? `+${climbPct}%` : "0% Drift"}
                  </span>
                </div>
                <div
                  className={`font-mono text-[22px] font-semibold ${
                    climbPct > 0 ? "text-[#991B1B]" : "text-[#0F5132]"
                  }`}
                >
                  {formatInr(finalInr)}
                </div>
              </div>

              <div className="flex flex-col justify-between gap-2.5 rounded-2xl bg-[#D6EBFF] p-4">
                <div className="flex items-center justify-between gap-2">
                  <span className="whitespace-nowrap text-xs font-bold text-[#1E3A8A]">
                    Issues Found
                  </span>
                  <span className="shrink-0 whitespace-nowrap rounded-full bg-white px-2.5 py-0.5 font-mono text-[11px] font-bold text-[#1D4ED8]">
                    Rule 4(15)
                  </span>
                </div>
                <div className="font-mono text-[22px] font-semibold text-[#1E3A8A]">
                  {run.findings.length} {run.findings.length === 1 ? "Issue" : "Issues"}
                </div>
              </div>
            </div>
          </section>

          <section
            aria-label="Checkout journey evidence"
            className="card-lift flex flex-col gap-4 rounded-3xl border border-[#E2E8F0]/80 bg-white p-5"
          >
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div
                role="tablist"
                aria-label="Checkout steps"
                className="flex items-center gap-1 rounded-full bg-[#EFF3F8] p-1"
              >
                {steps.map((s) => {
                  const active = s.step_index === (selectedStep?.step_index ?? 1);
                  return (
                    <button
                      key={s.step_index}
                      type="button"
                      role="tab"
                      aria-selected={active}
                      onClick={() => setActiveStep(s.step_index)}
                      className={`whitespace-nowrap rounded-full px-3.5 py-1 text-xs font-semibold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1D4ED8] ${
                        active ? "bg-[#0F172A] text-white" : "text-[#475569] hover:text-[#0F172A]"
                      }`}
                    >
                      {s.step_index}. {s.step_name}
                    </button>
                  );
                })}
              </div>

              <button
                type="button"
                aria-pressed={showBoxes}
                onClick={() => setShowBoxes((prev) => !prev)}
                className="whitespace-nowrap rounded-full border border-[#CBD5E1] bg-[#F8FAFC] px-3.5 py-1 text-xs font-semibold text-[#0F172A] hover:bg-[#EFF3F8] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1D4ED8]"
              >
                {showBoxes ? "Hide Highlights" : "Show Highlights"}
              </button>
            </div>

            {/* Browser snapshot canvas with scaled #DC2626 Playwright bounding boxes */}
            <div className="rounded-2xl bg-[#EFF3F8] p-4">
              <div className="mb-3 flex items-center justify-between border-b border-[#DCE3EC] pb-2">
                <span className="font-mono text-[11px] font-medium text-[#475569]">
                  {selectedStep?.url || run.target_url} — Step {selectedStep?.step_index ?? 1}
                </span>
                <span className="whitespace-nowrap rounded-full bg-white px-3 py-0.5 font-mono text-[11px] font-semibold text-[#0F172A]">
                  Total: {formatInr(selectedStep?.total_inr ?? baseInr)}
                </span>
              </div>

              <div
                data-testid="evidence-viewport"
                className="relative min-h-[280px] overflow-hidden rounded-2xl bg-white p-5"
              >
                <div className="flex items-center justify-between border-b border-[#E2E8F0] pb-3">
                  <div>
                    <div className="text-sm font-bold text-[#0F172A]">
                      Step {selectedStep?.step_index ?? 1}: {selectedStep?.step_name ?? "Checkout"}
                    </div>
                    <div className="mt-0.5 font-mono text-xs text-[#475569]">
                      {selectedStep?.dom_excerpt || "Captured checkout DOM snapshot"}
                    </div>
                  </div>
                </div>

                <div className="mt-5 flex flex-col gap-3">
                  {stepFindings.length === 0 ? (
                    <div className="rounded-2xl bg-[#CEF3DC] p-4 text-sm font-semibold text-[#0F5132]">
                      No dark-pattern violations detected on this step.
                    </div>
                  ) : (
                    stepFindings.map((finding, idx) => (
                      <div key={finding.finding_id} className="relative pt-5">
                        {showBoxes && finding.bbox && (
                          <div
                            data-testid={`bbox-overlay-${finding.finding_id}`}
                            className="rounded-xl border-2 border-[#DC2626] bg-[#FEF2F2]/60 p-3.5"
                          >
                            <span className="absolute left-2 top-0 rounded-full bg-[#DC2626] px-2.5 py-0.5 font-mono text-[11px] font-semibold text-white">
                              ISSUE #{idx + 1} · {finding.bbox.selector} (
                              {Math.round(finding.bbox.width)}×{Math.round(finding.bbox.height)})
                            </span>
                            <div className="flex items-center justify-between gap-3">
                              <span className="text-sm font-bold text-[#0F172A]">
                                {finding.title}
                              </span>
                              <span className="shrink-0 whitespace-nowrap rounded-full bg-white px-2.5 py-0.5 font-mono text-[11px] font-bold text-[#B91C1C]">
                                {finding.default_ccpa_clause_id}
                              </span>
                            </div>
                          </div>
                        )}
                        {(!showBoxes || !finding.bbox) && (
                          <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3.5">
                            <span className="text-sm font-semibold text-[#0F172A]">
                              {finding.title}
                            </span>
                          </div>
                        )}
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>

            {/* Deterministic telemetry pills rendered BEFORE LLM prose */}
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                {run.findings.length === 0 ? (
                  <span className="whitespace-nowrap rounded-full bg-[#CEF3DC] px-3 py-1.5 text-xs font-bold text-[#0F5132]">
                    All 4 Deterministic Checks Passed
                  </span>
                ) : (
                  run.findings.map((finding) => (
                    <span
                      key={finding.finding_id}
                      data-testid="deterministic-pill"
                      className="whitespace-nowrap rounded-full bg-[#FADBD8] px-3 py-1.5 font-mono text-xs font-bold text-[#991B1B]"
                    >
                      {PROBE_PILL_LABELS[finding.probe_type] ?? finding.probe_type}
                    </span>
                  ))
                )}
              </div>
              <span className="font-mono text-xs font-medium text-[#475569]">
                {formatInr(baseInr)} → {formatInr(finalInr)} (
                {climbPct > 0 ? `+${climbPct}%` : "0%"})
              </span>
            </div>
          </section>
        </>
      )}

      {/* Expandable CCPA Clause + JSX Remediation Forensic Cards */}
      <section
        aria-label="Issue details and code fixes"
        className="card-lift flex flex-col gap-3 rounded-3xl border border-[#E2E8F0]/80 bg-white p-5"
      >
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-[#0F172A]">Issue Details &amp; Code Fixes</h2>
          <span className="whitespace-nowrap rounded-full bg-[#EFF3F8] px-3 py-1 font-mono text-xs font-semibold text-[#475569]">
            {run.findings.length} {run.findings.length === 1 ? "Finding" : "Findings"}
          </span>
        </div>

        {run.findings.length === 0 ? (
          <div className="rounded-2xl bg-[#CEF3DC] p-4 text-sm font-semibold text-[#0F5132]">
            Zero deceptive patterns found. Ready to generate signed Rule 4(15) dossier.
          </div>
        ) : (
          <div className="flex flex-col gap-3">
            {run.findings.map((finding) => {
              const mapping = run.clause_mappings[finding.finding_id];
              const patch = run.patches[finding.finding_id];
              const isOpen = expandedId === finding.finding_id;
              return (
                <div
                  key={finding.finding_id}
                  className="rounded-2xl border border-[#E2E8F0] bg-[#EFF3F8] p-4"
                >
                  <div className="flex items-center justify-between gap-3">
                    <div className="flex items-center gap-2.5 min-w-0">
                      <span className="shrink-0 whitespace-nowrap rounded-full bg-[#FADBD8] px-2.5 py-0.5 font-mono text-[11px] font-bold text-[#B91C1C]">
                        {mapping?.clause_id ?? finding.default_ccpa_clause_id}
                      </span>
                      <span className="truncate text-sm font-bold text-[#0F172A]">
                        {finding.title}
                      </span>
                    </div>
                    <button
                      type="button"
                      aria-expanded={isOpen}
                      onClick={() => setExpandedId(isOpen ? null : finding.finding_id)}
                      className="shrink-0 whitespace-nowrap rounded-full bg-white px-3.5 py-1 text-xs font-bold text-[#1D4ED8] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1D4ED8]"
                    >
                      {isOpen ? "Hide Fix" : "Inspect & Fix"}
                    </button>
                  </div>

                  {isOpen && (
                    <div className="mt-3 flex flex-col gap-3 border-t border-[#DCE3EC] pt-3">
                      {mapping && (
                        <div className="rounded-xl bg-[#D6EBFF] p-3 text-xs text-[#1E3A8A]">
                          <div className="font-bold">
                            {mapping.clause_id} · {mapping.clause_name} ({mapping.penalty_reference}
                            )
                          </div>
                          <p className="mt-1 text-[#1E40AF]">{mapping.rationale}</p>
                        </div>
                      )}

                      <div className="rounded-xl bg-white p-3">
                        <div className="text-[11px] font-bold text-[#475569]">
                          Measured Telemetry
                        </div>
                        <pre className="mt-1 overflow-x-auto font-mono text-xs text-[#0F172A]">
                          {JSON.stringify(finding.raw_telemetry, null, 2)}
                        </pre>
                      </div>

                      {patch && (
                        <div className="rounded-xl bg-white p-3">
                          <div className="mb-2 flex items-center justify-between gap-2">
                            <span className="font-mono text-xs font-bold text-[#0F172A]">
                              Suggested Fix · {patch.file_hint}
                            </span>
                            <button
                              type="button"
                              onClick={() => copyPatch(finding.finding_id, patch.diff_unified)}
                              className="whitespace-nowrap rounded-full bg-[#1D4ED8] px-3.5 py-1 text-xs font-bold text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0F172A]"
                            >
                              {copiedId === finding.finding_id ? "Copied" : "Copy JSX Patch"}
                            </button>
                          </div>
                          <pre className="overflow-x-auto rounded-lg bg-[#F8FAFC] p-3 font-mono text-xs text-[#0F172A]">
                            {patch.diff_unified}
                          </pre>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
