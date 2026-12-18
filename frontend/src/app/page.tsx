export default function HomePage() {
  return (
    <div className="min-h-screen bg-[#F0F4F8] text-[#0F172A]">
      <div className="mx-auto flex w-full max-w-[1440px] flex-col gap-4 px-6 py-4">
        <header className="grid h-14 shrink-0 grid-cols-[1fr_auto_1fr] items-center rounded-2xl border border-[#E2E8F0] bg-white px-4">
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
                fillOpacity="0.55"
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
            <span className="whitespace-nowrap text-[18px] font-bold leading-[26px] tracking-tight text-[#0F172A]">
              Chakravyuh
            </span>
          </div>

          <nav
            aria-label="Workspace views"
            className="flex shrink-0 items-center gap-1 justify-self-center rounded-full border border-[#E2E8F0]/80 bg-[#F0F4F8] p-1"
          >
            <span className="shrink-0 whitespace-nowrap rounded-full border border-[#E2E8F0] bg-white px-3.5 py-1 text-xs font-semibold text-[#1D4ED8]">
              Overview
            </span>
            <span className="shrink-0 whitespace-nowrap rounded-full px-3.5 py-1 text-xs font-medium text-[#475569]">
              Audit Cockpit
            </span>
            <span className="shrink-0 whitespace-nowrap rounded-full px-3.5 py-1 text-xs font-medium text-[#475569]">
              Forensics
            </span>
            <span className="shrink-0 whitespace-nowrap rounded-full px-3.5 py-1 text-xs font-medium text-[#475569]">
              Dossier
            </span>
          </nav>

          <div className="flex shrink-0 items-center gap-2.5 justify-self-end">
            <span className="inline-flex shrink-0 items-center whitespace-nowrap rounded-full border border-[#BBF7D0] bg-[#ECFDF5] px-3 py-1 font-mono text-[11px] font-semibold text-[#15803D]">
              Rule 4(15) · 1 Jan 2027
            </span>
            <span className="inline-flex shrink-0 items-center gap-2 whitespace-nowrap rounded-full border border-[#E2E8F0] bg-[#F8FAFC] px-3.5 py-1.5 text-xs font-medium text-[#475569]">
              <span className="h-2 w-2 shrink-0 rounded-full bg-[#15803D]" />
              <span>Privacy Mode</span>
            </span>
            <span className="shrink-0 whitespace-nowrap rounded-full bg-[#1D4ED8] px-4 py-1.5 text-xs font-semibold text-white">
              Run Audit
            </span>
          </div>
        </header>

        <main className="flex w-full flex-col gap-4">
          <div className="flex flex-col gap-1 px-1">
            <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">
              Chakravyuh — CCPA Rule 4(15) Behavioral Dark-Pattern Auditor
            </h1>
            <p className="text-sm text-[#475569]">
              Deterministic Playwright DOM mutation, price-delta ledger, and visual contrast
              verification for checkout funnels.
            </p>
          </div>

          <div className="grid grid-cols-12 items-stretch gap-4">
            <section className="col-span-7 flex flex-col justify-between gap-4 rounded-2xl border border-[#E2E8F0] bg-white p-6">
              <div className="flex flex-col gap-3">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-semibold text-[#0F172A]">
                    Target Checkout Presets
                  </h2>
                  <span className="whitespace-nowrap font-mono text-xs text-[#475569]">
                    2 local sandboxes
                  </span>
                </div>
                <div className="rounded-xl border border-[#FECACA] bg-[#FEF2F2] p-4">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="whitespace-nowrap text-sm font-semibold text-[#0F172A]">
                        Audit Deceptive FlyKart Checkout
                      </span>
                      <span className="whitespace-nowrap rounded-full border border-[#E2E8F0] bg-white/80 px-2 py-0.5 font-mono text-[11px] text-[#475569]">
                        /sandbox/deceptive
                      </span>
                    </div>
                    <span className="shrink-0 whitespace-nowrap rounded-full border border-[#FECACA] bg-white px-2.5 py-0.5 font-mono text-xs font-medium text-[#DC2626]">
                      4 Violations Expected
                    </span>
                  </div>
                  <p className="mt-1.5 text-xs text-[#475569]">
                    Pre-checked travel shield add-on, hidden step-3 handling fee, and
                    reload-resetting urgency countdown timer.
                  </p>
                </div>
                <div className="rounded-xl border border-[#BBF7D0] bg-[#ECFDF5] p-4">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="whitespace-nowrap text-sm font-semibold text-[#0F172A]">
                        Verify Remediated Checkout
                      </span>
                      <span className="whitespace-nowrap rounded-full border border-[#E2E8F0] bg-white/80 px-2 py-0.5 font-mono text-[11px] text-[#475569]">
                        /sandbox/compliant
                      </span>
                    </div>
                    <span className="shrink-0 whitespace-nowrap rounded-full border border-[#BBF7D0] bg-white px-2.5 py-0.5 font-mono text-xs font-medium text-[#15803D]">
                      0 Violations
                    </span>
                  </div>
                  <p className="mt-1.5 text-xs text-[#475569]">
                    Transparent all-in pricing, explicit opt-in toggles, and symmetric opt-out UI.
                  </p>
                </div>
              </div>
            </section>

            <aside className="col-span-5 flex flex-col gap-4">
              <div className="rounded-2xl border border-[#E2E8F0] bg-white p-5">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-semibold text-[#0F172A]">IDE FastMCP Endpoint</h2>
                  <span className="whitespace-nowrap rounded-full border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-0.5 font-mono text-xs text-[#475569]">
                    /mcp
                  </span>
                </div>
                <p className="mt-2 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2 font-mono text-xs text-[#0F172A]">
                  http://localhost:8787/mcp
                </p>
              </div>
              <div className="rounded-2xl border border-[#E2E8F0] bg-white p-5">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-semibold text-[#0F172A]">
                    Deterministic Probe Engine
                  </h2>
                  <span className="whitespace-nowrap font-mono text-xs font-medium text-[#15803D]">
                    4 probes ready
                  </span>
                </div>
                <div className="mt-3 grid grid-cols-2 gap-2.5">
                  <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                    <span className="font-mono text-[11px] text-[#475569]">DOM-01</span>
                    <p className="mt-0.5 text-xs font-medium text-[#0F172A]">Price-Delta Ledger</p>
                  </div>
                  <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                    <span className="font-mono text-[11px] text-[#475569]">CLK-02</span>
                    <p className="mt-0.5 text-xs font-medium text-[#0F172A]">Timer Reload Reset</p>
                  </div>
                  <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                    <span className="font-mono text-[11px] text-[#475569]">MUT-03</span>
                    <p className="mt-0.5 text-xs font-medium text-[#0F172A]">
                      Pre-Checked Mutation
                    </p>
                  </div>
                  <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                    <span className="font-mono text-[11px] text-[#475569]">VIS-04</span>
                    <p className="mt-0.5 text-xs font-medium text-[#0F172A]">
                      CSS Contrast Asymmetry
                    </p>
                  </div>
                </div>
              </div>
            </aside>
          </div>
        </main>
      </div>
    </div>
  );
}
