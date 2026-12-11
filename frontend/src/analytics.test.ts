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

function entries(): unknown[][] {
  return (window.dataLayer ?? []).map((entry) => Array.from(entry as ArrayLike<unknown>));
}

function command(name: string): unknown[] | undefined {
  return entries().find((entry) => entry[0] === name);
}

function events(): unknown[][] {
  return entries().filter((entry) => entry[0] === "event");
}

beforeEach(() => {
  resetAnalyticsForTests();
  window.history.replaceState({}, "", "/");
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

  it("queues protocol-compatible commands in order with consent state", () => {
    initializeAnalytics(MEASUREMENT_ID, true);

    expect(document.querySelector("script[data-datavault-ga]")).not.toBeNull();
    const queued = entries();
    expect(Object.prototype.toString.call(window.dataLayer?.[0])).toBe("[object Arguments]");
    expect(queued.map((entry) => entry[0])).toEqual(["consent", "js", "config", "consent"]);

    expect(queued[0]).toEqual([
      "consent",
      "default",
      {
        ad_storage: "denied",
        ad_user_data: "denied",
        ad_personalization: "denied",
        analytics_storage: "denied",
      },
    ]);
    expect(queued[2][1]).toBe(MEASUREMENT_ID);
    expect(queued[2][2]).toMatchObject({
      send_page_view: false,
      allow_google_signals: false,
      allow_ad_personalization_signals: false,
      ads_data_redaction: true,
      page_location: `${window.location.origin}/`,
      page_title: "DataVault",
    });
    expect(queued[3]).toEqual([
      "consent",
      "update",
      {
        analytics_storage: "granted",
        ad_storage: "denied",
        ad_user_data: "denied",
        ad_personalization: "denied",
      },
    ]);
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

  it("does not initialize analytics twice for the same measurement ID", () => {
    initializeAnalytics(MEASUREMENT_ID, true);
    const count = window.dataLayer?.length;
    initializeAnalytics(MEASUREMENT_ID, true);

    expect(window.dataLayer).toHaveLength(count ?? 0);
    expect(document.querySelectorAll("script[data-datavault-ga]")).toHaveLength(1);
  });

  it("excludes hash-routed dataset identifiers from page metadata", () => {
    window.history.replaceState({}, "", "/#/datasets/secret-dataset-id");

    initializeAnalytics(MEASUREMENT_ID, true);

    const config = command("config");
    expect(config?.[2]).toMatchObject({ page_location: `${window.location.origin}/` });
    expect(JSON.stringify(config)).not.toContain("secret-dataset-id");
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
