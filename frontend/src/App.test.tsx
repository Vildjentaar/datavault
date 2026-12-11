import { act } from "react";
import { createRoot } from "react-dom/client";
import { beforeAll, describe, expect, it } from "vitest";
import { App } from "./App";
import { CSV_LIMITS, loadPublicConfig } from "./config";

beforeAll(() => {
  (globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
});

describe("DataVault frontend", () => {
  it("enforces documented CSV limits", () => {
    expect(CSV_LIMITS.maxBytes).toBe(5 * 1024 * 1024);
    expect(CSV_LIMITS.maxColumns).toBe(100);
    expect(CSV_LIMITS.maxDataRows).toBe(100_000);
  });

  it("loads safe public config defaults when build variables are unset", () => {
    const cfg = loadPublicConfig({});
    expect(cfg.apiBaseUrl).toBe("/api");
    expect(cfg.tenantId).toBe("");
    expect(cfg.spaClientId).toBe("");
    expect(cfg.apiScope).toBe("");
  });

  it("reads the public GA4 measurement ID from build configuration", () => {
    const cfg = loadPublicConfig({ VITE_GA_MEASUREMENT_ID: "G-TEST1234" });
    expect(cfg.gaMeasurementId).toBe("G-TEST1234");
  });

  it("keeps the dashboard behind authentication", () => {
    const container = document.createElement("div");
    const root = createRoot(container);
    act(() => {
      root.render(<App />);
    });
    expect(container.textContent).toContain("DataVault");
    expect(container.textContent).toContain("Authentication is not configured for this build.");
    expect(container.textContent).not.toContain("Datasets");
    act(() => {
      root.unmount();
    });
  });
});
