import {
  PublicClientApplication,
  type AccountInfo,
  type AuthenticationResult,
} from "@azure/msal-browser";

import type { PublicAppConfig } from "./config";

let msalClient: PublicClientApplication | null = null;
let initialization: Promise<AccountInfo | null> | null = null;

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

export function initializeAuth(config: PublicAppConfig): Promise<AccountInfo | null> {
  initialization ??= (async () => {
    const msal = await getMsal(config);
    const redirect = await msal.handleRedirectPromise();
    const account = redirect?.account ?? msal.getAllAccounts()[0] ?? null;
    if (account) {
      msal.setActiveAccount(account);
    }
    return account;
  })();
  return initialization;
}

export async function signIn(config: PublicAppConfig): Promise<AccountInfo> {
  const msal = await getMsal(config);
  const result = await msal.loginPopup({ scopes: [config.apiScope] });
  const account = requireAccount(result);
  msal.setActiveAccount(account);
  return account;
}

export async function acquireApiToken(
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

export async function signOut(config: PublicAppConfig, account: AccountInfo): Promise<void> {
  const msal = await getMsal(config);
  await msal.logoutPopup({ account });
  msal.setActiveAccount(null);
}
