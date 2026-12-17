import { fireEvent, render, screen } from "@testing-library/react";
import { beforeAll, describe, expect, it, vi } from "vitest";
import { App } from "../App";

beforeAll(() => {
  Object.defineProperty(window, "matchMedia", {
    writable: true,
    value: vi.fn().mockImplementation((query: string) => ({
      matches: false,
      media: query,
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn(),
    })),
  });
});

describe("ShadowTrace Landing & Design System", () => {
  it("renders the cinematic cyberpunk hero, 3D assets, WebGL fallback, and sections", () => {
    render(<App />);
    expect(screen.getByText(/EVERY THREAT\./i)).toBeInTheDocument();
    expect(screen.getByText(/LEAVES A TRACE\./i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Launch Investigation/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Launch Platform/i })).toBeInTheDocument();
    expect(screen.getByAltText(/ShadowTrace Cyber Guardian/i)).toBeInTheDocument();
    expect(screen.getByAltText(/3D Cyber AI Shield/i)).toBeInTheDocument();
    expect(screen.getByAltText(/3D Hindsight Memory Core/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Holographic threat globe/i)).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: /How ShadowTrace Investigates/i })
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: /Every Investigation Makes Us Smarter/i })
    ).toBeInTheDocument();
  });

  it("toggles responsive mobile navigation menu", () => {
    render(<App />);
    const toggle = screen.getByRole("button", { name: /Open menu/i });
    fireEvent.click(toggle);
    expect(screen.getByRole("button", { name: /Close menu/i })).toBeInTheDocument();
  });
});
