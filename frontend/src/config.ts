export interface PublicAppConfig {
  readonly apiBaseUrl: string;
  readonly tenantId: string;
  readonly spaClientId: string;
  readonly apiScope: string;
  readonly gaMeasurementId: string;
}

export const CSV_LIMITS = {
  maxBytes: 5 * 1024 * 1024,
  maxColumns: 100,
  maxDataRows: 100_000,
} as const;

export function loadPublicConfig(
  env: Record<string, string | undefined> = import.meta.env
): PublicAppConfig {
  return {
    apiBaseUrl: env.VITE_API_BASE_URL ?? "/api",
    tenantId: env.VITE_TENANT_ID ?? "",
    spaClientId: env.VITE_SPA_CLIENT_ID ?? "",
    apiScope: env.VITE_API_SCOPE ?? "",
    gaMeasurementId: env.VITE_GA_MEASUREMENT_ID ?? "",
  };
}
