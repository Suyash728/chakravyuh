"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { DossierDrawer, type SignedDossierData } from "@/components/cockpit/DossierDrawer";
import {
  type AuditRunData,
  JourneyEvidenceCanvas,
} from "@/components/cockpit/JourneyEvidenceCanvas";
import { TraceRail, type TraceEvent } from "@/components/cockpit/TraceRail";
import { api, postJson } from "@/lib/api";
import { streamEvents } from "@/lib/sse";

type ViewTab = "overview" | "cockpit" | "forensics" | "dossier";

const MCP_SNIPPET = JSON.stringify(
  {
    mcpServers: {
      chakravyuh: {
        url: "http://localhost:8787/mcp",
        tools: ["audit_checkout_funnel", "verify_rule4_dossier", "list_ccpa_rule4_clauses"],
      },
    },
  },
  null,
  2,
);

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<ViewTab>("overview");
  const [preset, setPreset] = useState<"deceptive" | "compliant" | "custom">("deceptive");
  const [customUrl, setCustomUrl] = useState<string>(
    "https://www.sugarcosmetics.com/products/ace-of-face-dewy-foundation",
  );
  const [privacyMode, setPrivacyMode] = useState<boolean>(false);
  const [isRunning, setIsRunning] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [events, setEvents] = useState<TraceEvent[]>([]);
  const [runData, setRunData] = useState<AuditRunData | null>(null);
  const [copiedMcp, setCopiedMcp] = useState<boolean>(false);
  const stopStreamRef = useRef<(() => void) | null>(null);

  useEffect(() => {
    return () => {
      stopStreamRef.current?.();
    };
  }, []);

  const launchAudit = useCallback(
    async (chosenPreset: "deceptive" | "compliant" | "custom", explicitUrl?: string) => {
      stopStreamRef.current?.();
      setPreset(chosenPreset);
      setActiveTab("cockpit");
      setIsRunning(true);
      setErrorMsg(null);
      setEvents([]);
      setRunData(null);

      try {
        const startRes = await api<{ run_id: string; target_url: string }>(
          "/api/runs",
          postJson({
            preset: chosenPreset,
            target_url: chosenPreset === "custom" ? (explicitUrl ?? customUrl) : null,
            privacy_mode: privacyMode,
          }),
        );

        stopStreamRef.current = streamEvents(`/api/runs/${startRes.run_id}/events`, {
          onMessage: (raw) => {
            try {
              const ev = JSON.parse(raw) as TraceEvent;
              setEvents((prev) => [...prev, ev]);
            } catch {
              // ignore malformed keepalive payload
            }
          },
          onEnd: async () => {
            try {
              const finalRun = await api<AuditRunData>(`/api/runs/${startRes.run_id}`);
              setRunData(finalRun);
              if (finalRun.error) setErrorMsg(finalRun.error);
            } catch (err) {
              setErrorMsg(err instanceof Error ? err.message : "Failed to fetch run result");
            } finally {
              setIsRunning(false);
            }
          },
          onError: (err) => {
            setErrorMsg(err.message);
            setIsRunning(false);
          },
        });
      } catch (err) {
        setErrorMsg(err instanceof Error ? err.message : "Failed to start audit");
        setIsRunning(false);
      }
    },
    [customUrl, privacyMode],
  );

  async function copyMcpConfig() {
    try {
      await navigator.clipboard.writeText(MCP_SNIPPET);
      setCopiedMcp(true);
      window.setTimeout(() => setCopiedMcp(false), 1500);
    } catch {
      setCopiedMcp(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#EEF2F6] text-[#0F172A]">
      <div className="mx-auto flex w-full max-w-[1440px] flex-col gap-4 px-6 py-4">
        <header className="card-lift grid h-14 shrink-0 grid-cols-[1fr_auto_1fr] items-center rounded-2xl border border-[#E2E8F0]/90 bg-white px-4">
          <div className="flex shrink-0 items-center gap-2.5 justify-self-start">
            <svg
              aria-hidden="true"
              className="h-7 w-7 shrink-0"
              fill="none"
              viewBox="0 0 32 32"
              xmlns="http://www.w3.org/2000/svg"
            >
              <path
                d="M16 2L28 7V15.5C28 22.8 22.9 28.9 16 30.5C9.1 28.9 4 22.8 4 15.5V7L16 2Z"
                fill="#001551"
              />
              <path
                d="M16 2L28 7V15.5C28 22.8 22.9 28.9 16 30.5V2Z"
                fill="#1D4ED8"
                fillOpacity="0.6"
              />
              <circle
                cx="16"
                cy="15.5"
                r="8.5"
                stroke="#93C5FD"
                strokeDasharray="18 4"
                strokeWidth="1.25"
              />
              <circle
                cx="16"
                cy="15.5"
                r="5.25"
                stroke="#DBEAFE"
                strokeDasharray="11 3.5"
                strokeWidth="1.25"
              />
              <path d="M16 12.2L19.3 15.5L16 18.8L12.7 15.5L16 12.2Z" fill="#FFFFFF" />
            </svg>
            <span className="whitespace-nowrap text-[18px] font-extrabold leading-[26px] tracking-tight text-[#0F172A]">
              Chakravyuh
            </span>
          </div>

          <nav
            aria-label="Workspace views"
            className="flex shrink-0 items-center gap-1 justify-self-center rounded-full bg-[#EFF3F8] p-1"
          >
            {(
              [
                ["overview", "Overview"],
                ["cockpit", "Live Audit"],
                ["forensics", "Issues & Fixes"],
                ["dossier", "Report"],
              ] as const
            ).map(([tabId, label]) => {
              const active = activeTab === tabId;
              return (
                <button
                  key={tabId}
                  type="button"
                  onClick={() => setActiveTab(tabId)}
                  className={`shrink-0 whitespace-nowrap rounded-full px-4 py-1 text-xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1D4ED8] ${
                    active
                      ? "bg-white font-bold text-[#1D4ED8] shadow-sm"
                      : "font-semibold text-[#475569] hover:text-[#0F172A]"
                  }`}
                >
                  {label}
                </button>
              );
            })}
          </nav>

          <div className="flex shrink-0 items-center gap-2.5 justify-self-end">
            {privacyMode || runData?.privacy_mode ? (
              <span
                data-testid="privacy-telemetry-pill"
                className="inline-flex shrink-0 items-center whitespace-nowrap rounded-full bg-[#CEF3DC] px-3 py-1 font-mono text-[11px] font-bold text-[#0F5132]"
              >
                Local GPU Privacy: 0 B External
              </span>
            ) : runData && (runData.external_bytes_sent ?? 0) > 0 ? (
              <span
                data-testid="privacy-telemetry-pill"
                className="inline-flex shrink-0 items-center whitespace-nowrap rounded-full bg-[#D6EBFF] px-3 py-1 font-mono text-[11px] font-bold text-[#1E3A8A]"
              >
                Cloud AI: {runData.external_bytes_sent} B External
              </span>
            ) : (
              <span
                data-testid="privacy-telemetry-pill"
                className="inline-flex shrink-0 items-center whitespace-nowrap rounded-full bg-[#D1F7E0] px-3 py-1 font-mono text-[11px] font-semibold text-[#0F5132]"
              >
                Rule 4(15) · Jan 2027
              </span>
            )}
            <button
              type="button"
              role="switch"
              aria-checked={privacyMode}
              onClick={() => setPrivacyMode((prev) => !prev)}
              className="inline-flex shrink-0 items-center gap-2 whitespace-nowrap rounded-full bg-[#F1F5F9] px-3.5 py-1.5 text-xs font-semibold text-[#334155] hover:bg-[#E2E8F0] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1D4ED8]"
            >
              <span
                className={`h-2 w-2 shrink-0 rounded-full ${
                  privacyMode ? "bg-[#16A34A]" : "bg-[#64748B]"
                }`}
              />
              <span>Local Mode</span>
            </button>
            <button
              type="button"
              disabled={isRunning}
              onClick={() => void launchAudit(preset)}
              className="shrink-0 whitespace-nowrap rounded-full bg-[#0F172A] px-4 py-1.5 text-xs font-bold text-white hover:bg-[#1E293B] disabled:opacity-60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1D4ED8]"
            >
              {isRunning ? "Running..." : "Run Check"}
            </button>
          </div>
        </header>

        {errorMsg && (
          <div
            role="alert"
            className="rounded-2xl border border-[#DC2626] bg-[#FADBD8] px-4 py-3 text-sm font-semibold text-[#7F1D1D]"
          >
            {errorMsg}
          </div>
        )}

        {activeTab === "overview" && (
          <main className="flex w-full flex-col gap-4">
            <div className="flex items-end justify-between px-1 pt-1">
              <div>
                <h1 className="text-2xl font-extrabold tracking-tight text-[#0F172A]">
                  Checkout Fairness &amp; Rule 4(15) Checker
                </h1>
                <p className="mt-0.5 text-sm text-[#475569]">
                  Spot hidden checkout fees, pre-ticked add-ons, and fake countdown timers before
                  launch.
                </p>
              </div>
              <span className="whitespace-nowrap rounded-full border border-[#E2E8F0] bg-white px-3.5 py-1.5 text-xs font-semibold text-[#334155]">
                India Consumer Protection Rules
              </span>
            </div>

            <div className="grid grid-cols-12 items-stretch gap-4">
              <section className="card-lift col-span-7 flex flex-col justify-between gap-5 rounded-3xl border border-[#E2E8F0]/80 bg-white p-6">
                <div className="flex flex-col gap-3.5">
                  <div className="flex items-center justify-between">
                    <h2 className="text-base font-bold text-[#0F172A]">Try a Sample Storefront</h2>
                    <span className="whitespace-nowrap rounded-full bg-[#F1F5F9] px-2.5 py-1 font-mono text-[11px] font-medium text-[#475569]">
                      2 ready-to-run demos
                    </span>
                  </div>

                  <button
                    type="button"
                    onClick={() => void launchAudit("deceptive")}
                    className="flex w-full flex-col gap-2 rounded-2xl bg-[#FADBD8] p-5 text-left hover:bg-[#F7CECA] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1D4ED8]"
                  >
                    <div className="flex items-center justify-between gap-3">
                      <div className="flex items-center gap-2.5">
                        <span className="whitespace-nowrap text-[15px] font-bold text-[#0F172A]">
                          Audit Deceptive FlyKart Checkout
                        </span>
                        <span className="shrink-0 whitespace-nowrap rounded-full bg-white/90 px-2.5 py-0.5 font-mono text-[11px] font-medium text-[#475569]">
                          /sandbox/deceptive
                        </span>
                      </div>
                      <span className="shrink-0 whitespace-nowrap rounded-full bg-white px-3 py-1 font-mono text-[11px] font-bold text-[#B91C1C]">
                        4 Issues Expected
                      </span>
                    </div>
                    <p className="text-[13px] leading-relaxed text-[#334155]">
                      Simulates a flight checkout with a pre-ticked insurance add-on, a surprise
                      handling fee on the final step, and a timer that resets on refresh.
                    </p>
                  </button>

                  <button
                    type="button"
                    onClick={() => void launchAudit("compliant")}
                    className="flex w-full flex-col gap-2 rounded-2xl bg-[#CEF3DC] p-5 text-left hover:bg-[#BFECCF] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1D4ED8]"
                  >
                    <div className="flex items-center justify-between gap-3">
                      <div className="flex items-center gap-2.5">
                        <span className="whitespace-nowrap text-[15px] font-bold text-[#0F172A]">
                          Verify Remediated Checkout
                        </span>
                        <span className="shrink-0 whitespace-nowrap rounded-full bg-white/90 px-2.5 py-0.5 font-mono text-[11px] font-medium text-[#475569]">
                          /sandbox/compliant
                        </span>
                      </div>
                      <span className="shrink-0 whitespace-nowrap rounded-full bg-white px-3 py-1 font-mono text-[11px] font-bold text-[#15803D]">
                        0 Issues
                      </span>
                    </div>
                    <p className="text-[13px] leading-relaxed text-[#334155]">
                      Shows clear upfront pricing from the first screen, optional unchecked add-ons,
                      and fair, easy-to-read skip buttons.
                    </p>
                  </button>
                </div>

                <div className="flex flex-col gap-2 border-t border-[#E2E8F0] pt-4">
                  <label htmlFor="staging-url" className="text-xs font-bold text-[#0F172A]">
                    Or Check Your Own Staging URL
                  </label>
                  <div className="flex items-center gap-2 rounded-full bg-[#F1F5F9] p-1.5 pl-4">
                    <input
                      id="staging-url"
                      type="url"
                      value={customUrl}
                      onChange={(e) => setCustomUrl(e.target.value)}
                      className="w-full bg-transparent font-mono text-xs text-[#0F172A] focus:outline-none"
                    />
                    <button
                      type="button"
                      onClick={() => void launchAudit("custom", customUrl)}
                      className="shrink-0 whitespace-nowrap rounded-full bg-[#1D4ED8] px-5 py-2 text-xs font-bold text-white hover:bg-[#1E40AF] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0F172A]"
                    >
                      Run Check
                    </button>
                  </div>
                  <div className="flex flex-wrap items-center gap-2 pt-1 text-xs text-[#475569]">
                    <span className="font-semibold">Live examples:</span>
                    {(
                      [
                        [
                          "SUGAR Cosmetics",
                          "https://www.sugarcosmetics.com/products/ace-of-face-dewy-foundation",
                        ],
                        ["Minimalist", "https://beminimalist.co/products/salicylic-lha-2-cleanser"],
                        [
                          "The Moms Co.",
                          "https://themomsco.com/products/natural-baby-lotion-200ml",
                        ],
                        [
                          "Sirona",
                          "https://thesirona.com/products/ovurx-midstream-urine-testing-pack-of-5",
                        ],
                      ] as const
                    ).map(([label, url]) => (
                      <button
                        key={label}
                        type="button"
                        onClick={() => setCustomUrl(url)}
                        className="rounded-full bg-[#EFF3F8] px-3 py-1 font-medium text-[#0F172A] hover:bg-[#E2E8F0] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1D4ED8]"
                      >
                        {label}
                      </button>
                    ))}
                  </div>
                </div>
              </section>

              <aside className="col-span-5 flex flex-col gap-4">
                <div className="card-lift rounded-3xl border border-[#E2E8F0]/80 bg-white p-5">
                  <div className="flex items-center justify-between">
                    <h2 className="text-base font-bold text-[#0F172A]">What Chakravyuh Checks</h2>
                    <span className="whitespace-nowrap rounded-full bg-[#D1F7E0] px-2.5 py-1 font-mono text-[11px] font-semibold text-[#0F5132]">
                      4 Automated Checks
                    </span>
                  </div>
                  <div className="mt-3.5 grid grid-cols-2 gap-3">
                    <div className="rounded-2xl bg-[#D6EBFF] p-3.5">
                      <p className="text-[13px] font-bold text-[#0F172A]">Price Breakdown</p>
                      <p className="mt-0.5 text-xs text-[#334155]">
                        Catches surprise fees added late
                      </p>
                    </div>
                    <div className="rounded-2xl bg-[#FEF0C7] p-3.5">
                      <p className="text-[13px] font-bold text-[#0F172A]">Timer Accuracy</p>
                      <p className="mt-0.5 text-xs text-[#334155]">
                        Spots timers resetting on refresh
                      </p>
                    </div>
                    <div className="rounded-2xl bg-[#FADBD8] p-3.5">
                      <p className="text-[13px] font-bold text-[#0F172A]">Pre-Ticked Extras</p>
                      <p className="mt-0.5 text-xs text-[#334155]">
                        Flags add-ons selected by default
                      </p>
                    </div>
                    <div className="rounded-2xl bg-[#E2E8F0]/80 p-3.5">
                      <p className="text-[13px] font-bold text-[#0F172A]">Button Fairness</p>
                      <p className="mt-0.5 text-xs text-[#334155]">
                        Flags faded or hidden skip links
                      </p>
                    </div>
                  </div>
                </div>

                <div className="card-lift flex flex-1 flex-col gap-3 rounded-3xl border border-[#E2E8F0]/80 bg-white p-5">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <h2 className="text-base font-bold text-[#0F172A]">Connect Code Editor</h2>
                      <span className="whitespace-nowrap rounded-full bg-[#F1F5F9] px-2.5 py-0.5 font-mono text-[11px] font-medium text-[#475569]">
                        /mcp
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={copyMcpConfig}
                      className="whitespace-nowrap rounded-full bg-[#F1F5F9] px-3.5 py-1 text-xs font-semibold text-[#0F172A] hover:bg-[#E2E8F0] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1D4ED8]"
                    >
                      {copiedMcp ? "Copied" : "Copy Config"}
                    </button>
                  </div>
                  <pre className="flex-1 overflow-x-auto rounded-2xl bg-[#F1F5F9] p-4 font-mono text-xs leading-relaxed text-[#0F172A]">
                    {MCP_SNIPPET}
                  </pre>
                </div>
              </aside>
            </div>
          </main>
        )}

        {(activeTab === "cockpit" || activeTab === "forensics") && (
          <main className="flex flex-col gap-4">
            <div className="card-lift flex items-center justify-between gap-4 rounded-2xl border border-[#E2E8F0]/80 bg-white px-4 py-2">
              <div className="flex items-center gap-1 rounded-full bg-[#EFF3F8] p-1">
                <button
                  type="button"
                  onClick={() => void launchAudit("deceptive")}
                  className={`whitespace-nowrap rounded-full px-3.5 py-1 text-xs font-bold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1D4ED8] ${
                    preset === "deceptive"
                      ? "bg-[#0F172A] text-white"
                      : "text-[#475569] hover:text-[#0F172A]"
                  }`}
                >
                  Sample Store (Issues)
                </button>
                <button
                  type="button"
                  onClick={() => void launchAudit("compliant")}
                  className={`whitespace-nowrap rounded-full px-3.5 py-1 text-xs font-bold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1D4ED8] ${
                    preset === "compliant"
                      ? "bg-[#0F172A] text-white"
                      : "text-[#475569] hover:text-[#0F172A]"
                  }`}
                >
                  Clean Store (Compliant)
                </button>
              </div>
              <div className="flex items-center gap-2 rounded-full bg-[#F1F5F9] px-3.5 py-1.5">
                <span className="h-2 w-2 rounded-full bg-[#16A34A]" />
                <span className="font-mono text-xs text-[#334155]">
                  {runData?.target_url ??
                    (preset === "compliant"
                      ? "/sandbox/compliant"
                      : preset === "deceptive"
                        ? "/sandbox/deceptive"
                        : customUrl)}
                </span>
              </div>
            </div>

            <div className="flex items-start gap-4">
              {runData ? (
                <div className="flex flex-1 flex-col gap-4 min-w-0">
                  {runData.findings.length === 0 && runData.dossier && (
                    <div className="flex items-center justify-between gap-3 rounded-2xl bg-[#CEF3DC] px-5 py-3">
                      <span className="text-sm font-bold text-[#0F5132]">
                        Zero deceptive patterns detected under India CCPA Rule 4(15).
                      </span>
                      <button
                        type="button"
                        onClick={() => setActiveTab("dossier")}
                        className="shrink-0 whitespace-nowrap rounded-full bg-[#15803D] px-4 py-1.5 text-xs font-bold text-white hover:bg-[#166534] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0F172A]"
                      >
                        Rule 4(15) Compliant — Export Signed Dossier
                      </button>
                    </div>
                  )}
                  <JourneyEvidenceCanvas
                    run={runData}
                    focusForensicsOnly={activeTab === "forensics"}
                  />
                </div>
              ) : (
                <section className="card-lift flex flex-1 flex-col gap-3 rounded-3xl border border-[#E2E8F0]/80 bg-white p-6">
                  <h1 className="text-lg font-bold text-[#0F172A]">
                    {isRunning ? "Running Checkout Audit..." : "No Audit Loaded Yet"}
                  </h1>
                  <p className="text-sm text-[#475569]">
                    {isRunning
                      ? "Traversing checkout steps, checking timers, pricing, and button contrast."
                      : "Click Sample Store (Issues) or Clean Store (Compliant) above to start."}
                  </p>
                </section>
              )}

              <TraceRail
                events={events}
                isRunning={isRunning}
                executionMode={runData?.execution_mode ?? null}
                findingCount={runData?.findings.length ?? 0}
              />
            </div>
          </main>
        )}

        {activeTab === "dossier" && (
          <main className="flex flex-col gap-4">
            {runData && runData.dossier ? (
              <DossierDrawer
                runId={runData.run_id}
                dossier={runData.dossier as unknown as SignedDossierData}
                onClose={() => setActiveTab("cockpit")}
              />
            ) : (
              <section className="card-lift flex flex-col gap-3 rounded-3xl border border-[#E2E8F0]/80 bg-white p-6">
                <h1 className="text-lg font-bold text-[#0F172A]">Compliance Report</h1>
                <p className="text-sm text-[#475569]">
                  Run an audit on a sample or staging checkout first to inspect its signed
                  compliance report.
                </p>
              </section>
            )}
          </main>
        )}
      </div>
    </div>
  );
}
