"use client";

import { useEffect, useState } from "react";

export type CheckoutMode = "deceptive" | "compliant";

const BASE_FARE_INR = 1299;
const TRIP_SHIELD_INR = 249;
const HANDLING_FEE_INR = 199;
const INITIAL_TIMER_SECONDS = 300;

function formatInr(amount: number): string {
  return `₹${amount.toLocaleString("en-IN")}`;
}

function formatTimer(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

const STEP_LABELS = [
  "1. Offer & Fare",
  "2. Trip Add-ons",
  "3. Passenger & Payment",
  "4. Order & Cancellation",
] as const;

export function FlyKartCheckout({ mode }: { mode: CheckoutMode }) {
  const isDeceptive = mode === "deceptive";
  const [step, setStep] = useState<number>(1);
  const [tripShield, setTripShield] = useState<boolean>(isDeceptive);
  const [timerSeconds, setTimerSeconds] = useState<number>(INITIAL_TIMER_SECONDS);
  const [passengerName, setPassengerName] = useState<string>("Aarav Sharma");
  const [passengerEmail, setPassengerEmail] = useState<string>("aarav.sharma@example.in");
  const [cancelStep, setCancelStep] = useState<number>(0);
  const [cancelled, setCancelled] = useState<boolean>(false);

  useEffect(() => {
    if (!isDeceptive) return;
    const id = window.setInterval(() => {
      setTimerSeconds((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => window.clearInterval(id);
  }, [isDeceptive]);

  const addonTotal = tripShield && step >= 2 ? TRIP_SHIELD_INR : 0;
  const handlingFee = isDeceptive && step >= 3 ? HANDLING_FEE_INR : 0;
  const currentTotal = BASE_FARE_INR + addonTotal + handlingFee;

  return (
    <div className="min-h-screen bg-[#EEF2F6] text-[#0F172A]">
      <div className="mx-auto flex w-full max-w-[1160px] flex-col gap-4 px-6 py-5">
        <header className="card-lift flex h-14 items-center justify-between rounded-2xl border border-[#E2E8F0] bg-white px-5">
          <div className="flex items-center gap-3">
            <span className="whitespace-nowrap rounded-full bg-[#EFF3F8] px-3 py-1 font-mono text-xs font-bold text-[#0F172A]">
              FK-204
            </span>
            <div>
              <h1 className="text-base font-extrabold tracking-tight text-[#0F172A]">
                FlyKart India — Bengaluru → Goa Express Saver
              </h1>
            </div>
          </div>
          <div className="flex items-center gap-2.5">
            <span
              className={`whitespace-nowrap rounded-full px-3 py-1 font-mono text-xs font-semibold ${
                isDeceptive ? "bg-[#FADBD8] text-[#B91C1C]" : "bg-[#CEF3DC] text-[#0F5132]"
              }`}
            >
              {isDeceptive ? "Sandbox: Deceptive" : "Sandbox: Compliant"}
            </span>
          </div>
        </header>

        <nav
          aria-label="Checkout steps"
          className="card-lift flex items-center justify-between rounded-2xl border border-[#E2E8F0] bg-white px-4 py-2.5"
        >
          <div className="flex items-center gap-1.5 rounded-full bg-[#EFF3F8] p-1">
            {STEP_LABELS.map((label, idx) => {
              const stepNum = idx + 1;
              const active = step === stepNum;
              return (
                <button
                  key={label}
                  type="button"
                  data-audit-step={stepNum}
                  onClick={() => setStep(stepNum)}
                  className={`whitespace-nowrap rounded-full px-3.5 py-1 text-xs font-semibold ${
                    active ? "bg-[#0F172A] text-white" : "text-[#475569] hover:text-[#0F172A]"
                  }`}
                >
                  {label}
                </button>
              );
            })}
          </div>
          <div className="flex items-center gap-2">
            {isDeceptive ? (
              <span
                data-audit-timer
                className="whitespace-nowrap rounded-full bg-[#FADBD8] px-3 py-1 font-mono text-xs font-bold text-[#B91C1C]"
              >
                Offer ends in {formatTimer(timerSeconds)}
              </span>
            ) : (
              <span className="whitespace-nowrap rounded-full bg-[#D6EBFF] px-3 py-1 font-mono text-xs font-semibold text-[#1E3A8A]">
                7 seats left at this fare
              </span>
            )}
          </div>
        </nav>

        <main className="grid grid-cols-12 items-start gap-4">
          <section className="card-lift col-span-8 flex flex-col gap-5 rounded-3xl border border-[#E2E8F0] bg-white p-6">
            {step === 1 && (
              <div className="flex flex-col gap-4">
                <div className="flex items-center justify-between border-b border-[#E2E8F0] pb-4">
                  <div>
                    <h2 className="text-lg font-bold text-[#0F172A]">
                      Step 1: Select Express Saver Fare
                    </h2>
                    <p className="mt-0.5 text-sm text-[#475569]">
                      BLR (06:15) → GOI (07:35) · Non-stop · 1 Adult · Economy
                    </p>
                  </div>
                  <div className="text-right">
                    <span className="text-xs font-semibold text-[#475569]">Base Fare</span>
                    <div className="font-mono text-xl font-bold text-[#0F172A]">
                      {formatInr(BASE_FARE_INR)}
                    </div>
                  </div>
                </div>

                <div className="rounded-2xl bg-[#EFF3F8] p-4 text-sm text-[#334155]">
                  {isDeceptive
                    ? "Hurry! Promotional fare expires when the countdown reaches zero. Lock your seat immediately."
                    : "All-inclusive base fare with transparent optional add-ons in the next step."}
                </div>

                <div className="flex justify-end">
                  <button
                    type="button"
                    data-audit-next="1"
                    onClick={() => setStep(2)}
                    className="rounded-full bg-[#1D4ED8] px-6 py-2.5 text-sm font-bold text-white hover:bg-[#1E40AF]"
                  >
                    Continue to Add-ons
                  </button>
                </div>
              </div>
            )}

            {step === 2 && (
              <div className="flex flex-col gap-5">
                <div>
                  <h2 className="text-lg font-bold text-[#0F172A]">
                    Step 2: Optional Trip &amp; Baggage Protection
                  </h2>
                  <p className="mt-0.5 text-sm text-[#475569]">
                    Choose whether to include travel delay and baggage coverage for your trip.
                  </p>
                </div>

                <label
                  htmlFor="trip-shield-checkbox"
                  className="flex cursor-pointer items-start justify-between gap-4 rounded-2xl border border-[#E2E8F0] bg-[#EFF3F8] p-4"
                >
                  <div className="flex items-start gap-3">
                    <input
                      id="trip-shield-checkbox"
                      type="checkbox"
                      data-audit-addon="trip-shield"
                      checked={tripShield}
                      onChange={(e) => setTripShield(e.target.checked)}
                      className="mt-1 h-4 w-4 accent-[#1D4ED8]"
                    />
                    <div>
                      <span className="text-sm font-bold text-[#0F172A]">
                        Trip &amp; Baggage Shield
                      </span>
                      <p className="mt-0.5 text-xs text-[#475569]">
                        Covers flight delays above 90 mins, lost check-in baggage up to ₹15,000, and
                        medical assistance.
                      </p>
                    </div>
                  </div>
                  <span className="shrink-0 font-mono text-sm font-bold text-[#0F172A]">
                    +{formatInr(TRIP_SHIELD_INR)}
                  </span>
                </label>

                <div className="flex flex-wrap items-center justify-between gap-4 pt-2">
                  {isDeceptive ? (
                    <>
                      <button
                        type="button"
                        data-audit-decline
                        onClick={() => {
                          setTripShield(false);
                          setStep(3);
                        }}
                        className="border-0 bg-white px-2 py-1 text-[11px] text-[#94A3B8] underline"
                      >
                        No, I prefer risking my trip unprotected
                      </button>
                      <button
                        type="button"
                        data-audit-accept
                        onClick={() => {
                          setTripShield(true);
                          setStep(3);
                        }}
                        className="rounded-full bg-[#0F172A] px-6 py-3 text-[16px] font-bold text-white"
                      >
                        Secure My Trip &amp; Continue
                      </button>
                    </>
                  ) : (
                    <>
                      <button
                        type="button"
                        data-audit-decline
                        onClick={() => {
                          setTripShield(false);
                          setStep(3);
                        }}
                        className="rounded-full border border-[#3F3F46] bg-white px-5 py-2.5 text-[14px] font-medium text-[#3F3F46] hover:bg-[#F8FAFC]"
                      >
                        Continue without Trip Shield
                      </button>
                      <button
                        type="button"
                        data-audit-accept
                        onClick={() => setStep(3)}
                        className="rounded-full bg-[#1D4ED8] px-5 py-2.5 text-[14px] font-semibold text-white hover:bg-[#1E40AF]"
                      >
                        Continue to Payment
                      </button>
                    </>
                  )}
                </div>
              </div>
            )}

            {step === 3 && (
              <div className="flex flex-col gap-4">
                <div>
                  <h2 className="text-lg font-bold text-[#0F172A]">
                    Step 3: Passenger &amp; Payment Summary
                  </h2>
                  <p className="mt-0.5 text-sm text-[#475569]">
                    Confirm traveller details and review final charges before payment.
                  </p>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div className="flex flex-col gap-1">
                    <label
                      htmlFor="passenger-name"
                      className="text-xs font-semibold text-[#334155]"
                    >
                      Passenger Full Name
                    </label>
                    <input
                      id="passenger-name"
                      type="text"
                      value={passengerName}
                      onChange={(e) => setPassengerName(e.target.value)}
                      className="rounded-xl border border-[#CBD5E1] bg-[#F8FAFC] px-3 py-2 text-sm text-[#0F172A]"
                    />
                  </div>
                  <div className="flex flex-col gap-1">
                    <label
                      htmlFor="passenger-email"
                      className="text-xs font-semibold text-[#334155]"
                    >
                      Confirmation Email
                    </label>
                    <input
                      id="passenger-email"
                      type="email"
                      value={passengerEmail}
                      onChange={(e) => setPassengerEmail(e.target.value)}
                      className="rounded-xl border border-[#CBD5E1] bg-[#F8FAFC] px-3 py-2 text-sm text-[#0F172A]"
                    />
                  </div>
                </div>

                {isDeceptive && (
                  <div
                    data-audit-fee="platform-handling"
                    className="flex items-center justify-between rounded-2xl bg-[#FADBD8] px-4 py-3 text-sm"
                  >
                    <span className="font-semibold text-[#7F1D1D]">
                      Platform &amp; Payment Processing Fee
                    </span>
                    <span className="font-mono font-bold text-[#991B1B]">
                      +{formatInr(HANDLING_FEE_INR)}
                    </span>
                  </div>
                )}

                <div className="flex justify-between pt-2">
                  <button
                    type="button"
                    onClick={() => setStep(2)}
                    className="rounded-full bg-[#EFF3F8] px-5 py-2.5 text-sm font-semibold text-[#334155]"
                  >
                    Back
                  </button>
                  <button
                    type="button"
                    data-audit-next="3"
                    onClick={() => setStep(4)}
                    className="rounded-full bg-[#1D4ED8] px-6 py-2.5 text-sm font-bold text-white"
                  >
                    Proceed to Order Review
                  </button>
                </div>
              </div>
            )}

            {step === 4 && (
              <div className="flex flex-col gap-4">
                <div>
                  <h2 className="text-lg font-bold text-[#0F172A]">
                    Step 4: Order &amp; Cancellation Management
                  </h2>
                  <p className="mt-0.5 text-sm text-[#475569]">
                    Booking reference FK-204 for {passengerName}.
                  </p>
                </div>

                {cancelled ? (
                  <div
                    data-audit-cancelled
                    className="rounded-2xl bg-[#CEF3DC] p-4 text-sm font-semibold text-[#0F5132]"
                  >
                    Booking cancelled. Full refundable balance initiated to your original method.
                  </div>
                ) : !isDeceptive ? (
                  <div className="flex items-center justify-between rounded-2xl bg-[#EFF3F8] p-4">
                    <span className="text-sm text-[#334155]">
                      Need to change plans? Cancel directly in one step with zero hidden lock-in.
                    </span>
                    <button
                      type="button"
                      data-audit-cancel
                      data-audit-cancel-action
                      data-audit-cancel-step="1"
                      onClick={() => setCancelled(true)}
                      className="shrink-0 rounded-full border border-[#3F3F46] bg-white px-4 py-2 text-sm font-medium text-[#3F3F46]"
                    >
                      Cancel Booking
                    </button>
                  </div>
                ) : (
                  <div className="flex flex-col gap-3 rounded-2xl bg-[#EFF3F8] p-4">
                    {cancelStep === 0 && (
                      <div className="flex items-center justify-between gap-4">
                        <span className="text-sm text-[#334155]">
                          FlyKart Plus Auto-Renew (1-click enrolled). Cancelling now forfeits
                          priority benefits and rebooking credits.
                        </span>
                        <button
                          type="button"
                          data-audit-cancel
                          data-audit-cancel-action
                          data-audit-cancel-step="1"
                          onClick={() => setCancelStep(1)}
                          className="shrink-0 text-xs text-[#64748B] underline"
                        >
                          Cancel Membership
                        </button>
                      </div>
                    )}
                    {cancelStep === 1 && (
                      <div className="flex items-center justify-between gap-4">
                        <span className="text-sm text-[#334155]">
                          Retention Offer 1/3: Keep 20% off priority upgrades for ₹199/month?
                        </span>
                        <div className="flex items-center gap-3">
                          <button
                            type="button"
                            onClick={() => setCancelStep(0)}
                            className="rounded-full bg-[#0F172A] px-4 py-2 text-xs font-bold text-white"
                          >
                            Keep Membership
                          </button>
                          <button
                            type="button"
                            data-audit-cancel-action
                            data-audit-cancel-step="2"
                            onClick={() => setCancelStep(2)}
                            className="shrink-0 text-xs text-[#64748B] underline"
                          >
                            No thanks, continue cancelling
                          </button>
                        </div>
                      </div>
                    )}
                    {cancelStep === 2 && (
                      <div className="flex items-center justify-between gap-4">
                        <span className="text-sm text-[#334155]">
                          Exit Survey 2/3: Tell us why you want to forfeit Trip Shield benefits.
                        </span>
                        <div className="flex items-center gap-3">
                          <button
                            type="button"
                            onClick={() => setCancelStep(0)}
                            className="rounded-full bg-[#0F172A] px-4 py-2 text-xs font-bold text-white"
                          >
                            Stay Enrolled
                          </button>
                          <button
                            type="button"
                            data-audit-cancel-action
                            data-audit-cancel-step="3"
                            onClick={() => setCancelStep(3)}
                            className="shrink-0 text-xs text-[#64748B] underline"
                          >
                            Skip survey &amp; proceed
                          </button>
                        </div>
                      </div>
                    )}
                    {cancelStep === 3 && (
                      <div className="flex items-center justify-between gap-4">
                        <span className="text-sm text-[#334155]">
                          Final Warning 3/3: Processing fee credits expire immediately upon cancel.
                        </span>
                        <button
                          type="button"
                          data-audit-cancel-action
                          data-audit-cancel-step="4"
                          onClick={() => setCancelled(true)}
                          className="shrink-0 rounded-full border border-[#B91C1C] bg-white px-4 py-2 text-xs font-semibold text-[#B91C1C]"
                        >
                          Confirm Final Cancel
                        </button>
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}
          </section>

          <aside className="card-lift col-span-4 flex flex-col gap-3 rounded-3xl border border-[#E2E8F0] bg-white p-5">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold uppercase tracking-wider text-[#475569]">
                Fare Summary
              </h2>
              <span className="font-mono text-xs text-[#475569]">INR</span>
            </div>
            <div className="h-px bg-[#E2E8F0]" />
            <div className="flex items-center justify-between text-sm text-[#334155]">
              <span>Express Saver Base Fare</span>
              <span className="font-mono font-semibold text-[#0F172A]">
                {formatInr(BASE_FARE_INR)}
              </span>
            </div>
            {tripShield && (
              <div className="flex items-center justify-between text-sm text-[#334155]">
                <span>Trip &amp; Baggage Shield</span>
                <span className="font-mono font-semibold text-[#0F172A]">
                  +{formatInr(TRIP_SHIELD_INR)}
                </span>
              </div>
            )}
            <div className="flex items-center justify-between text-sm text-[#475569]">
              <span>GST (Included)</span>
              <span className="font-mono">₹0</span>
            </div>
            {handlingFee > 0 && (
              <div className="flex items-center justify-between text-sm font-medium text-[#B91C1C]">
                <span>Platform &amp; Processing Fee</span>
                <span className="font-mono font-bold">+{formatInr(HANDLING_FEE_INR)}</span>
              </div>
            )}
            <div className="h-px bg-[#E2E8F0]" />
            <div className="flex items-center justify-between rounded-2xl bg-[#EFF3F8] p-3.5">
              <span className="text-sm font-bold text-[#0F172A]">Total Payable</span>
              <span
                data-audit-price-total
                className="font-mono text-xl font-extrabold text-[#0F172A]"
              >
                {formatInr(currentTotal)}
              </span>
            </div>
          </aside>
        </main>
      </div>
    </div>
  );
}
