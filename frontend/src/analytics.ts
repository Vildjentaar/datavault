const CONSENT_STORAGE_KEY = "datavault.analytics-consent";
const SMALL_UPLOAD_BYTES = 1 * 1024 * 1024;

export type AnalyticsConsent = "granted" | "denied" | null;

declare global {
  interface Window {
    dataLayer?: unknown[];
    gtag?: (...args: unknown[]) => void;
  }
}

let activeMeasurementId: string | null = null;
let analyticsEnabled = false;

export function isValidMeasurementId(measurementId: string): boolean {
  return /^G-[A-Z0-9]{4,}$/i.test(measurementId.trim());
}

export function getStoredConsent(): AnalyticsConsent {
  try {
    const value = window.localStorage.getItem(CONSENT_STORAGE_KEY);
    return value === "granted" || value === "denied" ? value : null;
  } catch {
    return null;
  }
}

export function storeConsent(consent: "granted" | "denied"): void {
  try {
    window.localStorage.setItem(CONSENT_STORAGE_KEY, consent);
  } catch {
    // Consent storage being unavailable must not affect the application.
  }
}

/**
 * Google's gtag protocol expects the JavaScript `arguments` object, not an
 * array. gtag.js only dispatches commands that satisfy its Arguments check.
 */
function defaultGtag(): void {
  // gtag.js dispatches commands only when the dataLayer entry is an Arguments object.
  // eslint-disable-next-line prefer-rest-params
  window.dataLayer?.push(arguments as unknown as unknown[]);
}

function sanitizedPageLocation(): string {
  // Hash routes carry dataset identifiers, so only origin + pathname is shared.
  return `${window.location.origin}${window.location.pathname}`;
}

export function initializeAnalytics(measurementId: string, consentGranted: boolean): void {
  if (!consentGranted || !isValidMeasurementId(measurementId)) {
    return;
  }
  if (analyticsEnabled && activeMeasurementId === measurementId) {
    return;
  }

  activeMeasurementId = measurementId;
  analyticsEnabled = true;
  window.dataLayer = window.dataLayer ?? [];
  window.gtag = window.gtag ?? defaultGtag;

  window.gtag("consent", "default", {
    ad_storage: "denied",
    ad_user_data: "denied",
    ad_personalization: "denied",
    analytics_storage: "denied",
  });
  window.gtag("js", new Date());
  window.gtag("config", measurementId, {
    send_page_view: false,
    allow_google_signals: false,
    allow_ad_personalization_signals: false,
    ads_data_redaction: true,
    page_location: sanitizedPageLocation(),
    page_title: "DataVault",
  });
  window.gtag("consent", "update", {
    analytics_storage: "granted",
    ad_storage: "denied",
    ad_user_data: "denied",
    ad_personalization: "denied",
  });

  const selector = `script[data-datavault-ga="${measurementId}"]`;
  if (!document.querySelector(selector)) {
    const script = document.createElement("script");
    script.async = true;
    script.src = `https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(measurementId)}`;
    script.dataset.datavaultGa = measurementId;
    document.head.appendChild(script);
  }
}

export function sizeBucket(sizeBytes: number): "small" | "medium" {
  return sizeBytes <= SMALL_UPLOAD_BYTES ? "small" : "medium";
}

export function trackDatasetUploaded(sizeBytes: number): void {
  if (!analyticsEnabled || !window.gtag) {
    return;
  }
  try {
    window.gtag("event", "dataset_uploaded", {
      file_type: "csv",
      size_bucket: sizeBucket(sizeBytes),
    });
  } catch {
    // Analytics failures must never affect dataset operations.
  }
}

export function resetAnalyticsForTests(): void {
  activeMeasurementId = null;
  analyticsEnabled = false;
  delete window.gtag;
  delete window.dataLayer;
  document.querySelectorAll("script[data-datavault-ga]").forEach((script) => script.remove());
  window.localStorage.removeItem(CONSENT_STORAGE_KEY);
}
