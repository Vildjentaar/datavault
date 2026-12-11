import {
  InteractionRequiredAuthError,
  PublicClientApplication,
  type AccountInfo,
  type AuthenticationResult,
  type Configuration,
} from "@azure/msal-browser";

import type { PublicAppConfig } from "./config";

const REDIRECT_PATH = "/redirect.html";

let msalClient: PublicClientApplication | null = null;
let initialization: Promise<AccountInfo | null> | null = null;
let activeInteraction: Promise<unknown> | null = null;

export function isAuthConfigured(config: PublicAppConfig): boolean {
  return Boolean(config.tenantId && config.spaClientId && config.apiScope);
}

export function buildMsalConfig(config: PublicAppConfig): Configuration {
  const redirectUri = `${window.location.origin}${REDIRECT_PATH}`;
  return {
    auth: {
      clientId: config.spaClientId,
      authority: `https://login.microsoftonline.com/${config.tenantId}`,
      redirectUri,
      postLogoutRedirectUri: redirectUri,
    },
    cache: {
      cacheLocation: "sessionStorage",
    },
  };
}

export async function getMsal(config: PublicAppConfig): Promise<PublicClientApplication> {
  if (!msalClient) {
    msalClient = new PublicClientApplication(buildMsalConfig(config));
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

async function runInteractive<T>(action: () => Promise<T>): Promise<T> {
  if (activeInteraction) {
    throw new Error(
      "An authentication operation is already in progress. Complete or close it before trying again."
    );
  }
  activeInteraction = action();
  try {
    return (await activeInteraction) as T;
  } finally {
    activeInteraction = null;
  }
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
  const result = await runInteractive(() =>
    msal.loginPopup({ scopes: [config.apiScope] })
  );
  const account = requireAccount(result);
  msal.setActiveAccount(account);
  return account;
}

export async function acquireToken(
  msal: PublicClientApplication,
  config: PublicAppConfig,
  account: AccountInfo
): Promise<string> {
  try {
    const result = await msal.acquireTokenSilent({
      account,
      scopes: [config.apiScope],
    });
    return result.accessToken;
  } catch (error) {
    // Only an interaction-required result justifies opening a popup. Retrying
    // other failures (including block_nested_popups) would nest interactions.
    if (!(error instanceof InteractionRequiredAuthError)) {
      throw error;
    }
  }

  const result = await runInteractive(() =>
    msal.acquireTokenPopup({ account, scopes: [config.apiScope] })
  );
  return result.accessToken;
}

export async function acquireApiToken(
  config: PublicAppConfig,
  account: AccountInfo
): Promise<string> {
  return acquireToken(await getMsal(config), config, account);
}

export async function signOut(config: PublicAppConfig, account: AccountInfo): Promise<void> {
  const msal = await getMsal(config);
  await runInteractive(() => msal.logoutPopup({ account }));
  msal.setActiveAccount(null);
}
