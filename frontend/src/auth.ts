import {
  PublicClientApplication,
  type AccountInfo,
  type AuthenticationResult,
} from "@azure/msal-browser";

import type { PublicAppConfig } from "./config";

let msalClient: PublicClientApplication | null = null;

export function isAuthConfigured(config: PublicAppConfig): boolean {
  return Boolean(config.tenantId && config.spaClientId && config.apiScope);
}

export async function getMsal(config: PublicAppConfig): Promise<PublicClientApplication> {
  if (!msalClient) {
    msalClient = new PublicClientApplication({
      auth: {
        clientId: config.spaClientId,
        authority: `https://login.microsoftonline.com/${config.tenantId}`,
        redirectUri: `${window.location.origin}/`,
      },
      cache: {
        cacheLocation: "sessionStorage",
      },
    });
    await msalClient.initialize();
  }
  return msalClient;
}

function requireAccount(result: AuthenticationResult): AccountInfo {
  if (!result.account) {
    throw new Error("Microsoft sign-in returned no account.");
  }
  return result.account;
}

export async function signIn(config: PublicAppConfig): Promise<AccountInfo> {
  const msal = await getMsal(config);
  const result = await msal.loginPopup({ scopes: [config.apiScope] });
  return requireAccount(result);
}

async function acquireApiToken(
  config: PublicAppConfig,
  account: AccountInfo
): Promise<string> {
  const msal = await getMsal(config);
  try {
    const result = await msal.acquireTokenSilent({
      account,
      scopes: [config.apiScope],
    });
    return result.accessToken;
  } catch {
    const result = await msal.acquireTokenPopup({
      account,
      scopes: [config.apiScope],
    });
    return result.accessToken;
  }
}

export interface ApiResult {
  readonly status: number;
  readonly body: string;
}

export async function callDatasetApi(
  config: PublicAppConfig,
  account: AccountInfo
): Promise<ApiResult> {
  const token = await acquireApiToken(config, account);
  const response = await fetch(`${config.apiBaseUrl}/datasets`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  return { status: response.status, body: await response.text() };
}

export async function signOut(config: PublicAppConfig, account: AccountInfo): Promise<void> {
  const msal = await getMsal(config);
  await msal.logoutPopup({ account });
}
