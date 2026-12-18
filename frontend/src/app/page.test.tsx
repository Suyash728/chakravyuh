import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import HomePage from "./page";

describe("HomePage", () => {
  it("renders a labelled main landmark and studio heading", () => {
    render(<HomePage />);
    expect(screen.getByRole("main")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", {
        name: /Checkout Fairness & Rule 4\(15\) Checker/i,
      }),
    ).toBeInTheDocument();

    expect(screen.getByTestId("privacy-telemetry-pill")).toHaveTextContent("Rule 4(15) · Jan 2027");
    fireEvent.click(screen.getByRole("switch"));
    expect(screen.getByTestId("privacy-telemetry-pill")).toHaveTextContent(
      "Local GPU Privacy: 0 B External",
    );
  });
});
