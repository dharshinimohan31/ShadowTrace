import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { App } from "../App";

describe("ShadowTrace Foundation App", () => {
  it("renders the ShadowTrace landing shell and health link", () => {
    render(<App />);
    expect(screen.getByText(/EVERY THREAT/i)).toBeInTheDocument();
    expect(screen.getByText(/Inspect System Health/i)).toBeInTheDocument();
  });
});
