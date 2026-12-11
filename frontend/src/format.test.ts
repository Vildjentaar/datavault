import { describe, expect, it } from "vitest";
import { formatBytes, formatDate } from "./format";

describe("format helpers", () => {
  it("formats byte sizes", () => {
    expect(formatBytes(0)).toBe("0 B");
    expect(formatBytes(512)).toBe("512 B");
    expect(formatBytes(2048)).toBe("2.0 KB");
    expect(formatBytes(5 * 1024 * 1024)).toBe("5.0 MB");
    expect(formatBytes(undefined)).toBe("—");
  });

  it("formats ISO dates and rejects invalid input", () => {
    expect(formatDate("2026-12-11T10:00:00Z")).toContain("2026");
    expect(formatDate("not-a-date")).toBe("—");
    expect(formatDate(undefined)).toBe("—");
  });
});
