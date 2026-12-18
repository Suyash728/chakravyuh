"use client";

import { useState } from "react";
import { API, api, postJson } from "@/lib/api";

export type SignedDossierData = {
  schema_version: string;
  regulation: string;
  target_url: string;
  audited_at_utc: string;
  execution_mode: string;
  ccpa_13_matrix: Array<{
    clause_id: string;
    name: string;
    status: "PASS" | "FAIL";
    finding_ids: string[];
  }>;
  probe_logs: Array<Record<string, unknown>>;
  certificate_eligible: boolean;
  external_bytes_sent?: number;
  sha256: string;
};

const MCP_CONFIG_SNIPPET = JSON.stringify(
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

const GITHUB_ACTION_YAML = `name: CCPA Rule 4(15) Compliance Gate
on: [pull_request]
jobs:
  chakravyuh-audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run Chakravyuh Dark-Pattern Gate
        run: |
          python3 scripts/chakravyuh_gate.py \\
            --api http://localhost:8787 \\
            --target http://127.0.0.1:3000/sandbox/compliant \\
            --out dossier.json`;

export function DossierDrawer({
  runId,
  dossier,
  onClose,
}: {
  runId: string;
  dossier: SignedDossierData;
  onClose?: () => void;
}) {
  const [verifyState, setVerifyState] = useState<"idle" | "valid" | "tampered">("idle");
  const [verifyReason, setVerifyReason] = useState<string | null>(null);
  const [busy, setBusy] = useState<boolean>(false);
  const [copiedJson, setCopiedJson] = useState<boolean>(false);
  const [copiedMcp, setCopiedMcp] = useState<boolean>(false);
  const [copiedCi, setCopiedCi] = useState<boolean>(false);
  const [integrationTab, setIntegrationTab] = useState<"badge" | "ci">("badge");

  const manifest: Record<string, unknown> = {
    schema_version: dossier.schema_version,
    regulation: dossier.regulation,
    target_url: dossier.target_url,
    audited_at_utc: dossier.audited_at_utc,
    execution_mode: dossier.execution_mode,
    ccpa_13_matrix: dossier.ccpa_13_matrix,
    probe_logs: dossier.probe_logs,
    certificate_eligible: dossier.certificate_eligible,
  };

  const passCount = dossier.ccpa_13_matrix.filter((row) => row.status === "PASS").length;

  async function runVerification(tamper: boolean) {
    setBusy(true);
    try {
      const payloadManifest = tamper
        ? { ...manifest, certificate_eligible: !dossier.certificate_eligible }
        : manifest;
      const res = await api<{ valid: boolean; reason: string | null }>(
        "/api/dossiers/verify",
        postJson({ manifest: payloadManifest, sha256: dossier.sha256 }),
      );
      setVerifyState(res.valid ? "valid" : "tampered");
      setVerifyReason(res.reason);
    } catch (err) {
      setVerifyState("tampered");
      setVerifyReason(err instanceof Error ? err.message : "Verification failed");
    } finally {
      setBusy(false);
    }
  }

  async function copyText(text: string, setter: (v: boolean) => void) {
    try {
      await navigator.clipboard.writeText(text);
      setter(true);
      window.setTimeout(() => setter(false), 1500);
    } catch {
      setter(false);
    }
  }

  return (
    <div
      data-testid="dossier-drawer"
      className="flex flex-col gap-4"
      role="region"
      aria-label="Signed Rule 4(15) Self-Audit Dossier"
    >
      {/* Top 4-Card Summary Row */}
      <section className="card-lift rounded-3xl border border-[#E2E8F0]/80 bg-white p-4">
        <div className="grid grid-cols-4 gap-3.5">
          <div
            className={`flex flex-col justify-between gap-2 rounded-2xl p-4 ${
              dossier.certificate_eligible ? "bg-[#CEF3DC]" : "bg-[#FADBD8]"
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <span
                className={`whitespace-nowrap text-xs font-bold ${
                  dossier.certificate_eligible ? "text-[#0F5132]" : "text-[#7F1D1D]"
                }`}
              >
                Rule 4(15) Status
              </span>
              <span
                className={`whitespace-nowrap rounded-full bg-white px-2.5 py-0.5 font-mono text-[11px] font-bold ${
                  dossier.certificate_eligible ? "text-[#15803D]" : "text-[#B91C1C]"
                }`}
              >
                {dossier.certificate_eligible ? "Verified" : "Action Needed"}
              </span>
            </div>
            <div className="text-lg font-extrabold text-[#0F172A]">
              {dossier.certificate_eligible ? "Ready for Release" : "Fixes Required"}
            </div>
          </div>

          <div className="flex flex-col justify-between gap-2 rounded-2xl bg-[#EFF3F8] p-4">
            <span className="whitespace-nowrap text-xs font-bold text-[#475569]">
              Checked Storefront
            </span>
            <div className="truncate font-mono text-xs font-semibold text-[#0F172A]">
              {dossier.target_url}
            </div>
          </div>

          <div className="flex flex-col justify-between gap-2 rounded-2xl bg-[#D6EBFF] p-4">
            <span className="whitespace-nowrap text-xs font-bold text-[#1E3A8A]">
              Execution Mode
            </span>
            <div className="font-mono text-sm font-bold text-[#0F172A]">
              {dossier.execution_mode}
            </div>
          </div>

          <div className="flex flex-col justify-between gap-2 rounded-2xl bg-[#CEF3DC] p-4">
            <div className="flex items-center justify-between gap-2">
              <span className="whitespace-nowrap text-xs font-bold text-[#0F5132]">
                Audit Result
              </span>
              {onClose && (
                <button
                  type="button"
                  onClick={onClose}
                  className="whitespace-nowrap rounded-full bg-white px-2.5 py-0.5 text-[11px] font-bold text-[#0F172A] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1D4ED8]"
                >
                  Back to Audit
                </button>
              )}
            </div>
            <div className="text-lg font-extrabold text-[#0F172A]">{passCount} / 13 Passed</div>
          </div>
        </div>
      </section>

      {/* Main Two-Column Bento Body */}
      <div className="grid grid-cols-12 gap-4">
        {/* Left 13-Pattern CCPA Compliance Matrix */}
        <section className="card-lift col-span-7 flex flex-col justify-between rounded-3xl border border-[#E2E8F0]/80 bg-white p-5">
          <div className="flex items-center justify-between border-b border-[#E2E8F0] pb-3">
            <div>
              <h2 className="text-base font-bold text-[#0F172A]">
                India CCPA 13-Pattern Compliance Matrix
              </h2>
              <p className="text-xs text-[#475569]">
                Checked against CCPA 2023 Guidelines &amp; Rule 4(15)
              </p>
            </div>
            <span className="whitespace-nowrap rounded-full bg-[#CEF3DC] px-3 py-1 font-mono text-[11px] font-bold text-[#0F5132]">
              {passCount} / 13 PASSED
            </span>
          </div>

          <table className="mt-2 w-full border-collapse text-left">
            <thead>
              <tr className="border-b border-[#E2E8F0] text-[11px] font-bold uppercase tracking-wider text-[#475569]">
                <th className="py-2 pr-3">Clause</th>
                <th className="py-2 pr-3">Dark Pattern</th>
                <th className="py-2 text-right">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F1F5F9] text-[13px]">
              {dossier.ccpa_13_matrix.map((row) => (
                <tr key={row.clause_id}>
                  <td className="py-1.5 font-mono text-xs text-[#475569]">{row.clause_id}</td>
                  <td className="py-1.5 font-semibold text-[#0F172A]">{row.name}</td>
                  <td className="py-1.5 text-right">
                    <span
                      className={`whitespace-nowrap rounded-full px-2.5 py-0.5 font-mono text-[11px] font-bold ${
                        row.status === "PASS"
                          ? "bg-[#CEF3DC] text-[#0F5132]"
                          : "bg-[#FADBD8] text-[#B91C1C]"
                      }`}
                    >
                      {row.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        {/* Right Canonical JSON, SHA-256 Verifier & Embeddable Badge */}
        <div className="col-span-5 flex flex-col gap-4">
          <section className="card-lift flex flex-col gap-3 rounded-3xl border border-[#E2E8F0]/80 bg-white p-5">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-bold text-[#0F172A]">Signed Audit Summary</h2>
              <button
                type="button"
                onClick={() => void copyText(JSON.stringify(manifest, null, 2), setCopiedJson)}
                className="whitespace-nowrap rounded-full bg-[#EFF3F8] px-3.5 py-1 text-xs font-semibold text-[#0F172A] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1D4ED8]"
              >
                {copiedJson ? "Copied" : "Copy JSON"}
              </button>
            </div>
            <pre className="overflow-x-auto rounded-2xl bg-[#EFF3F8] p-3.5 font-mono text-xs leading-relaxed text-[#0F172A]">
              {JSON.stringify(
                {
                  target_url: dossier.target_url,
                  regulation: dossier.regulation,
                  audited_at_utc: dossier.audited_at_utc,
                  certificate_eligible: dossier.certificate_eligible,
                  violations: dossier.probe_logs.length,
                },
                null,
                2,
              )}
            </pre>
          </section>

          <section className="card-lift flex flex-col gap-3 rounded-3xl border border-[#E2E8F0]/80 bg-white p-5">
            <h2 className="text-base font-bold text-[#0F172A]">Tamper-Proof Verification</h2>
            <div className="rounded-2xl bg-[#EFF3F8] p-3.5">
              <div className="text-[11px] font-bold text-[#475569]">
                SHA-256 Digital Fingerprint
              </div>
              <div
                data-testid="dossier-sha256"
                className="mt-1 break-all font-mono text-xs text-[#0F172A]"
              >
                {dossier.sha256}
              </div>
            </div>

            {verifyState !== "idle" && (
              <div
                role="status"
                data-testid="verify-status-banner"
                className={`rounded-2xl px-4 py-2.5 text-xs font-bold ${
                  verifyState === "valid"
                    ? "bg-[#CEF3DC] text-[#0F5132]"
                    : "bg-[#FADBD8] text-[#991B1B]"
                }`}
              >
                {verifyState === "valid"
                  ? "VALID (SHA-256 Match)"
                  : `INVALID — Manifest Tampered${verifyReason ? ` (${verifyReason})` : ""}`}
              </div>
            )}

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                disabled={busy}
                onClick={() => void runVerification(false)}
                className="whitespace-nowrap rounded-full bg-[#15803D] px-4 py-2 text-xs font-bold text-white hover:bg-[#166534] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0F172A]"
              >
                Verify Signature
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => void runVerification(true)}
                className="whitespace-nowrap rounded-full bg-[#EFF3F8] px-4 py-2 text-xs font-bold text-[#0F172A] hover:bg-[#E2E8F0] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1D4ED8]"
              >
                Simulate Tamper
              </button>
              <a
                href={`${API}/api/runs/${runId}/dossier.html`}
                target="_blank"
                rel="noreferrer"
                className="whitespace-nowrap rounded-full bg-[#EFF3F8] px-4 py-2 text-xs font-bold text-[#0F172A] hover:bg-[#E2E8F0] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1D4ED8]"
              >
                Printable Certificate
              </a>
            </div>
          </section>

          <section className="flex flex-col gap-3 rounded-3xl bg-[#D6EBFF] p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div
                role="tablist"
                aria-label="Integration options"
                className="flex items-center gap-1.5"
              >
                <button
                  type="button"
                  role="tab"
                  aria-selected={integrationTab === "badge"}
                  onClick={() => setIntegrationTab("badge")}
                  className={`whitespace-nowrap rounded-full px-3 py-1 text-xs font-bold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0F172A] ${
                    integrationTab === "badge"
                      ? "bg-[#1D4ED8] text-white"
                      : "bg-white text-[#0F172A]"
                  }`}
                >
                  Badge &amp; IDE /mcp
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={integrationTab === "ci"}
                  onClick={() => setIntegrationTab("ci")}
                  className={`whitespace-nowrap rounded-full px-3 py-1 text-xs font-bold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0F172A] ${
                    integrationTab === "ci" ? "bg-[#1D4ED8] text-white" : "bg-white text-[#0F172A]"
                  }`}
                >
                  CI / GitHub Action
                </button>
              </div>
              {integrationTab === "badge" ? (
                <button
                  type="button"
                  onClick={() => void copyText(MCP_CONFIG_SNIPPET, setCopiedMcp)}
                  className="whitespace-nowrap rounded-full bg-white px-3 py-1 text-[11px] font-bold text-[#1D4ED8] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0F172A]"
                >
                  {copiedMcp ? "Copied /mcp" : "Copy /mcp Config"}
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => void copyText(GITHUB_ACTION_YAML, setCopiedCi)}
                  className="whitespace-nowrap rounded-full bg-[#1D4ED8] px-3 py-1 text-[11px] font-bold text-white hover:bg-[#1E40AF] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0F172A]"
                >
                  {copiedCi ? "Copied CI YAML" : "Copy GitHub Action YAML"}
                </button>
              )}
            </div>

            {integrationTab === "badge" ? (
              <div className="rounded-2xl bg-white px-4 py-2.5 text-center font-mono text-xs font-bold text-[#15803D]">
                {dossier.certificate_eligible
                  ? "Rule 4(15) Compliant · Chakravyuh Verified · 0 Issues"
                  : `Remediation Pending · ${dossier.probe_logs.length} Issues`}
              </div>
            ) : (
              <div className="flex flex-col gap-2">
                <div className="text-[11px] font-bold text-[#1E3A8A]">
                  .github/workflows/ccpa-rule4-audit.yml
                </div>
                <pre className="overflow-x-auto rounded-2xl bg-white p-3 font-mono text-[11px] leading-relaxed text-[#0F172A]">
                  {GITHUB_ACTION_YAML}
                </pre>
              </div>
            )}

            <div aria-live="polite" className="sr-only">
              {copiedCi ? "GitHub Actions compliance gate YAML copied to clipboard." : ""}
              {copiedMcp ? "IDE MCP configuration copied to clipboard." : ""}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
