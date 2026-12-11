import { act } from "react";
import { createRoot } from "react-dom/client";
import { beforeAll, describe, expect, it } from "vitest";
import { App } from "./App";
import { CSV_LIMITS, loadPublicConfig } from "./config";

beforeAll(() => {
  (globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
});

describe("DataVault frontend baseline", () => {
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
  });

  it("renders application heading and limits summary", () => {
    const container = document.createElement("div");
    const root = createRoot(container);
    act(() => {
      root.render(<App />);
    });
    expect(container.textContent).toContain("DataVault");
    expect(container.textContent).toContain("5 MiB");
    act(() => {
      root.unmount();
    });
  });
});
