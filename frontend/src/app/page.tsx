export default function HomePage() {
  return (
    <div className="min-h-screen bg-[#F1F5F9] p-4 text-[#0F172A]">
      <div className="mx-auto flex max-w-[1440px] flex-col gap-4">
        <header className="flex h-16 items-center justify-between rounded-2xl border border-[#E2E8F0] bg-white px-5">
          <div className="flex items-center gap-3">
            <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-[#0F172A] font-mono text-xs font-semibold text-white">
              CK
            </span>
            <div>
              <h1 className="text-base font-semibold tracking-tight text-[#0F172A]">
                Chakravyuh — CCPA Rule 4(15) Behavioral Dark-Pattern Auditor
              </h1>
            </div>
          </div>
          <span className="rounded-full border border-[#BBF7D0] bg-[#ECFDF5] px-3 py-1 font-mono text-xs font-medium text-[#15803D]">
            Rule 4(15) Enforcement: 1 Jan 2027
          </span>
        </header>

        <main className="grid grid-cols-12 gap-4">
          <section className="col-span-8 rounded-2xl border border-[#E2E8F0] bg-white p-6">
            <h2 className="text-lg font-semibold tracking-tight text-[#0F172A]">
              Audit Workspace Ready
            </h2>
            <p className="mt-1 text-sm text-[#475569]">
              Deterministic Playwright checkout traversal, price-delta ledger, and Rule 4(15)
              dossier verification.
            </p>
            <div className="mt-5 grid grid-cols-3 gap-3">
              <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4">
                <p className="text-xs font-medium text-[#475569]">Target Presets</p>
                <p className="mt-1 font-mono text-sm font-semibold text-[#0F172A]">
                  /sandbox/deceptive · /compliant
                </p>
              </div>
              <div className="rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] p-4">
                <p className="text-xs font-medium text-[#1D4ED8]">Behavioral Probes</p>
                <p className="mt-1 font-mono text-sm font-semibold text-[#0F172A]">
                  4 Deterministic Checks
                </p>
              </div>
              <div className="rounded-xl border border-[#BBF7D0] bg-[#ECFDF5] p-4">
                <p className="text-xs font-medium text-[#15803D]">Dossier Seal</p>
                <p className="mt-1 font-mono text-sm font-semibold text-[#0F172A]">
                  SHA-256 Canonical JSON
                </p>
              </div>
            </div>
          </section>

          <aside className="col-span-4 rounded-2xl border border-[#E2E8F0] bg-white p-6">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-[#0F172A]">SSE Probe Trace</h2>
              <span className="rounded-full border border-[#BFDBFE] bg-[#EFF6FF] px-2.5 py-0.5 font-mono text-xs font-medium text-[#1D4ED8]">
                READY
              </span>
            </div>
            <div className="mt-4 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4 text-xs text-[#475569]">
              Select a FlyKart checkout preset or staging URL to stream live probe telemetry.
            </div>
          </aside>
        </main>
      </div>
    </div>
  );
}
