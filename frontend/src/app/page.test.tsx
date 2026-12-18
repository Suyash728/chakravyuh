import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import HomePage from "./page";

describe("HomePage", () => {
  it("renders a labelled main landmark and studio heading", () => {
    render(<HomePage />);
    expect(screen.getByRole("main")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", {
        name: /Chakravyuh — CCPA Rule 4\(15\) Behavioral Dark-Pattern Auditor/i,
      }),
    ).toBeInTheDocument();
  });
});
