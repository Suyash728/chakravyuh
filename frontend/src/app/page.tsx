export default function HomePage() {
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
            <span className="shrink-0 whitespace-nowrap rounded-full bg-white px-4 py-1 text-xs font-bold text-[#1D4ED8] shadow-sm">
              Overview
            </span>
            <span className="shrink-0 whitespace-nowrap rounded-full px-4 py-1 text-xs font-semibold text-[#475569]">
              Live Audit
            </span>
            <span className="shrink-0 whitespace-nowrap rounded-full px-4 py-1 text-xs font-semibold text-[#475569]">
              Issues &amp; Fixes
            </span>
            <span className="shrink-0 whitespace-nowrap rounded-full px-4 py-1 text-xs font-semibold text-[#475569]">
              Report
            </span>
          </nav>

          <div className="flex shrink-0 items-center gap-2.5 justify-self-end">
            <span className="inline-flex shrink-0 items-center whitespace-nowrap rounded-full bg-[#D1F7E0] px-3 py-1 font-mono text-[11px] font-semibold text-[#0F5132]">
              Rule 4(15) · Jan 2027
            </span>
            <span className="inline-flex shrink-0 items-center gap-2 whitespace-nowrap rounded-full bg-[#F1F5F9] px-3.5 py-1.5 text-xs font-semibold text-[#334155]">
              <span className="h-2 w-2 shrink-0 rounded-full bg-[#16A34A]" />
              <span>Local Mode</span>
            </span>
            <span className="shrink-0 whitespace-nowrap rounded-full bg-[#0F172A] px-4 py-1.5 text-xs font-bold text-white">
              Run Check
            </span>
          </div>
        </header>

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
            <section className="card-lift col-span-7 flex flex-col justify-between gap-4 rounded-3xl border border-[#E2E8F0]/80 bg-white p-6">
              <div className="flex flex-col gap-3.5">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-bold text-[#0F172A]">Try a Sample Storefront</h2>
                  <span className="whitespace-nowrap rounded-full bg-[#F1F5F9] px-2.5 py-1 font-mono text-[11px] font-medium text-[#475569]">
                    2 ready-to-run demos
                  </span>
                </div>

                <div className="rounded-2xl bg-[#FADBD8] p-5">
                  <div className="flex items-center justify-between gap-3">
                    <div className="flex items-center gap-2.5">
                      <span className="whitespace-nowrap text-[15px] font-bold text-[#0F172A]">
                        Test Sample Store (With Issues)
                      </span>
                      <span className="shrink-0 whitespace-nowrap rounded-full bg-white/90 px-2.5 py-0.5 font-mono text-[11px] font-medium text-[#475569]">
                        /sandbox/deceptive
                      </span>
                    </div>
                    <span className="shrink-0 whitespace-nowrap rounded-full bg-white px-3 py-1 font-mono text-[11px] font-bold text-[#B91C1C]">
                      4 Issues Expected
                    </span>
                  </div>
                  <p className="mt-2 text-[13px] leading-relaxed text-[#334155]">
                    Simulates a flight checkout with a pre-ticked insurance add-on, a surprise
                    handling fee on the final step, and a timer that resets on refresh.
                  </p>
                </div>

                <div className="rounded-2xl bg-[#CEF3DC] p-5">
                  <div className="flex items-center justify-between gap-3">
                    <div className="flex items-center gap-2.5">
                      <span className="whitespace-nowrap text-[15px] font-bold text-[#0F172A]">
                        Test Clean Store (Compliant)
                      </span>
                      <span className="shrink-0 whitespace-nowrap rounded-full bg-white/90 px-2.5 py-0.5 font-mono text-[11px] font-medium text-[#475569]">
                        /sandbox/compliant
                      </span>
                    </div>
                    <span className="shrink-0 whitespace-nowrap rounded-full bg-white px-3 py-1 font-mono text-[11px] font-bold text-[#15803D]">
                      0 Issues
                    </span>
                  </div>
                  <p className="mt-2 text-[13px] leading-relaxed text-[#334155]">
                    Shows clear upfront pricing from the first screen, optional unchecked add-ons,
                    and fair, easy-to-read skip buttons.
                  </p>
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

              <div className="card-lift rounded-3xl border border-[#E2E8F0]/80 bg-white p-5">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-bold text-[#0F172A]">Connect Code Editor</h2>
                  <span className="whitespace-nowrap rounded-full bg-[#F1F5F9] px-2.5 py-0.5 font-mono text-[11px] font-medium text-[#475569]">
                    /mcp
                  </span>
                </div>
                <p className="mt-2.5 rounded-2xl bg-[#F1F5F9] px-3.5 py-2.5 font-mono text-xs text-[#0F172A]">
                  http://localhost:8787/mcp
                </p>
              </div>
            </aside>
          </div>
        </main>
      </div>
    </div>
  );
}
