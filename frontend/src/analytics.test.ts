import { beforeEach, describe, expect, it } from "vitest";
import {
  getStoredConsent,
  initializeAnalytics,
  isValidMeasurementId,
  resetAnalyticsForTests,
  sizeBucket,
  storeConsent,
  trackDatasetUploaded,
} from "./analytics";

const MEASUREMENT_ID = "G-TEST1234";

function events(): unknown[][] {
  return (window.dataLayer ?? []).filter(
    (entry): entry is unknown[] => Array.isArray(entry) && entry[0] === "event"
  );
}

beforeEach(() => {
  resetAnalyticsForTests();
});

describe("GA4 analytics utility", () => {
  it("validates measurement IDs", () => {
    expect(isValidMeasurementId(MEASUREMENT_ID)).toBe(true);
    expect(isValidMeasurementId("")).toBe(false);
    expect(isValidMeasurementId("UA-123")).toBe(false);
  });

  it("is disabled when no measurement ID is configured", () => {
    initializeAnalytics("", true);
    trackDatasetUploaded(50);

    expect(document.querySelector("script[data-datavault-ga]")).toBeNull();
    expect(window.dataLayer).toBeUndefined();
  });

  it("respects declined consent", () => {
    initializeAnalytics(MEASUREMENT_ID, false);
    trackDatasetUploaded(50);

    expect(document.querySelector("script[data-datavault-ga]")).toBeNull();
    expect(window.dataLayer).toBeUndefined();
  });

  it("initializes gtag without automatic page views after consent", () => {
    initializeAnalytics(MEASUREMENT_ID, true);

    expect(document.querySelector("script[data-datavault-ga]")).not.toBeNull();
    const config = (window.dataLayer ?? []).find(
      (entry) => Array.isArray(entry) && entry[0] === "config"
    );
    expect(config).toEqual(["config", MEASUREMENT_ID, { send_page_view: false }]);
  });

  it("emits exactly one non-identifying dataset_uploaded event", () => {
    initializeAnalytics(MEASUREMENT_ID, true);

    trackDatasetUploaded(50);

    expect(events()).toHaveLength(1);
    expect(events()[0]).toEqual([
      "event",
      "dataset_uploaded",
      { file_type: "csv", size_bucket: "small" },
    ]);
  });

  it("classifies upload sizes into coarse buckets", () => {
    expect(sizeBucket(50)).toBe("small");
    expect(sizeBucket(2 * 1024 * 1024)).toBe("medium");
  });

  it("does not break when analytics is unavailable", () => {
    initializeAnalytics(MEASUREMENT_ID, true);
    window.gtag = () => {
      throw new Error("blocked by the browser");
    };

    expect(() => trackDatasetUploaded(50)).not.toThrow();
  });

  it("persists the consent choice", () => {
    storeConsent("granted");
    expect(getStoredConsent()).toBe("granted");
    storeConsent("denied");
    expect(getStoredConsent()).toBe("denied");
  });
});
