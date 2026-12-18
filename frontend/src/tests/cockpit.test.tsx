import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { DossierDrawer, type SignedDossierData } from "@/components/cockpit/DossierDrawer";
import {
  type AuditRunData,
  JourneyEvidenceCanvas,
} from "@/components/cockpit/JourneyEvidenceCanvas";
import { TraceRail } from "@/components/cockpit/TraceRail";

const SAMPLE_RUN: AuditRunData = {
  run_id: "run-123",
  status: "completed",
  target_url: "http://127.0.0.1:3000/sandbox/deceptive",
  preset: "deceptive",
  privacy_mode: false,
  execution_mode: "cached_verified_replay",
  steps: [
    { step_index: 1, step_name: "Offer & Timer", url: "/sandbox/deceptive", total_inr: 1299 },
    { step_index: 2, step_name: "Trip Add-ons", url: "/sandbox/deceptive", total_inr: 1548 },
    { step_index: 3, step_name: "Payment Summary", url: "/sandbox/deceptive", total_inr: 1747 },
  ],
  findings: [
    {
      finding_id: "f-addon",
      probe_type: "basket_sneaking",
      step_index: 2,
      step_name: "Trip Add-ons",
      severity: "critical",
      title: "Pre-checked paid add-on: Trip & Baggage Shield (+₹249)",
      raw_telemetry: { addon_price_inr: 249, checked_on_mount: true },
      dom_excerpt: '<input type="checkbox" checked />',
      bbox: {
        x: 88,
        y: 240,
        width: 620,
        height: 76,
        selector: '[data-audit-addon="trip-shield"]',
      },
      default_ccpa_clause_id: "CCPA-02",
    },
    {
      finding_id: "f-drip",
      probe_type: "drip_pricing",
      step_index: 3,
      step_name: "Payment Summary",
      severity: "critical",
      title: "Undisclosed late surcharge (+₹199)",
      raw_telemetry: { base_inr: 1299, final_inr: 1747, drip_fee_inr: 448, pct_increase: 34.5 },
      dom_excerpt: "<div>Platform Fee ₹199</div>",
      bbox: {
        x: 88,
        y: 312,
        width: 620,
        height: 48,
        selector: '[data-audit-fee="platform-handling"]',
      },
      default_ccpa_clause_id: "CCPA-08",
    },
  ],
  clause_mappings: {
    "f-addon": {
      finding_id: "f-addon",
      clause_id: "CCPA-02",
      clause_name: "Basket Sneaking",
      rationale: "Optional insurance must mount unchecked.",
      penalty_reference: "Sec 89 CPA 2019 (up to INR 10L / 50L)",
      tier_used: "mock",
    },
  },
  patches: {
    "f-addon": {
      finding_id: "f-addon",
      file_hint: "AddonsStep.tsx",
      diff_unified: "- defaultChecked={true}\n+ defaultChecked={false}",
      summary: "Uncheck add-on by default.",
      tier_used: "mock",
    },
  },
  dossier: null,
  error: null,
};

describe("Audit Cockpit components", () => {
  it("renders price-climb math, bounding box overlays, and deterministic pills", () => {
    render(<JourneyEvidenceCanvas run={SAMPLE_RUN} />);

    expect(screen.getByText("₹1,299")).toBeInTheDocument();
    expect(screen.getByText("₹1,548")).toBeInTheDocument();
    expect(screen.getByText("₹1,747")).toBeInTheDocument();
    expect(screen.getByText("+34.5%")).toBeInTheDocument();

    expect(screen.getByTestId("bbox-overlay-f-addon")).toBeInTheDocument();
    expect(screen.getAllByTestId("deterministic-pill").length).toBe(2);

    const toggleBtn = screen.getByRole("button", { name: /Hide Highlights/i });
    fireEvent.click(toggleBtn);
    expect(screen.queryByTestId("bbox-overlay-f-addon")).not.toBeInTheDocument();
  });

  it("expands and copies JSX remediation patch", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });

    render(<JourneyEvidenceCanvas run={SAMPLE_RUN} />);
    expect(screen.getByText(/Optional insurance must mount unchecked/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Copy JSX Patch/i }));
    expect(writeText).toHaveBeenCalledWith("- defaultChecked={true}\n+ defaultChecked={false}");
  });

  it("renders live SSE events inside an aria-live TraceRail", () => {
    render(
      <TraceRail
        isRunning={false}
        executionMode="cached_verified_replay"
        findingCount={2}
        events={[
          { node: "validate_target", status: "done", ms: 4 },
          {
            node: "probe_completed",
            status: "violation",
            probe_type: "basket_sneaking",
            clause_id: "CCPA-02",
            ms: 18,
          },
        ]}
      />,
    );

    const liveRegion = screen.getByText(/Checked Target URL Safety/i).closest("[aria-live]");
    expect(liveRegion).toHaveAttribute("aria-live", "polite");
    expect(screen.getByText("CCPA-02")).toBeInTheDocument();
    expect(screen.getByText("Mode: cached_verified_replay")).toBeInTheDocument();
  });

  it("switches to CI / GitHub Action tab in DossierDrawer and copies workflow YAML", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });
    const sampleDossier: SignedDossierData = {
      schema_version: "1.0",
      regulation: "India CCPA Rule 4(15) - Effective 2027-01-01",
      target_url: "http://127.0.0.1:3000/sandbox/compliant",
      audited_at_utc: "2026-12-18T18:00:00Z",
      execution_mode: "local_lean",
      ccpa_13_matrix: [
        { clause_id: "CCPA-01", name: "False Urgency", status: "PASS", finding_ids: [] },
      ],
      probe_logs: [],
      certificate_eligible: true,
      sha256: "a".repeat(64),
    };

    render(<DossierDrawer runId="run-ci-1" dossier={sampleDossier} />);
    fireEvent.click(screen.getByRole("tab", { name: /CI \/ GitHub Action/i }));

    const copyBtn = screen.getByRole("button", { name: /Copy GitHub Action YAML/i });
    fireEvent.click(copyBtn);

    expect(writeText).toHaveBeenCalledTimes(1);
    expect(writeText.mock.calls[0][0]).toContain("scripts/chakravyuh_gate.py");
    expect(
      await screen.findByText(/GitHub Actions compliance gate YAML copied/i),
    ).toBeInTheDocument();
  });
});
