import {
  InteractionRequiredAuthError,
  type AccountInfo,
  type PublicClientApplication,
} from "@azure/msal-browser";
import { describe, expect, it, vi } from "vitest";

import { acquireToken, buildMsalConfig } from "./auth";
import type { PublicAppConfig } from "./config";

const CONFIG: PublicAppConfig = {
  apiBaseUrl: "https://api.example/api",
  tenantId: "tenant",
  spaClientId: "spa",
  apiScope: "api://api/access_as_user",
  gaMeasurementId: "",
};

const ACCOUNT = {
  homeAccountId: "home",
  environment: "login.example",
  tenantId: "tenant",
  username: "user@example.com",
  localAccountId: "local",
  name: "Test User",
} as AccountInfo;


describe("MSAL redirect configuration", () => {
  it("uses the dedicated redirect bridge page for login and logout", () => {
    const config = buildMsalConfig(CONFIG);

    expect(config.auth.redirectUri).toBe(`${window.location.origin}/redirect.html`);
    expect(config.auth.postLogoutRedirectUri).toBe(`${window.location.origin}/redirect.html`);
    expect(config.cache?.cacheLocation).toBe("sessionStorage");
  });
});

describe("interactive token acquisition", () => {
  it("returns a silent token without opening a popup", async () => {
    const silent = vi.fn().mockResolvedValue({ accessToken: "silent-token" });
    const popup = vi.fn();
    const msal = {
      acquireTokenSilent: silent,
      acquireTokenPopup: popup,
    } as unknown as PublicClientApplication;

    await expect(acquireToken(msal, CONFIG, ACCOUNT)).resolves.toBe("silent-token");
    expect(popup).not.toHaveBeenCalled();
  });

  it("opens one popup only when interaction is required", async () => {
    const silent = vi
      .fn()
      .mockRejectedValue(new InteractionRequiredAuthError("interaction_required", "corr"));
    const popup = vi.fn().mockResolvedValue({ accessToken: "popup-token" });
    const msal = {
      acquireTokenSilent: silent,
      acquireTokenPopup: popup,
    } as unknown as PublicClientApplication;

    await expect(acquireToken(msal, CONFIG, ACCOUNT)).resolves.toBe("popup-token");
    expect(popup).toHaveBeenCalledTimes(1);
  });

  it("does not nest a popup for non-interaction failures", async () => {
    const silent = vi.fn().mockRejectedValue(new Error("block_nested_popups"));
    const popup = vi.fn();
    const msal = {
      acquireTokenSilent: silent,
      acquireTokenPopup: popup,
    } as unknown as PublicClientApplication;

    await expect(acquireToken(msal, CONFIG, ACCOUNT)).rejects.toThrow("block_nested_popups");
    expect(popup).not.toHaveBeenCalled();
  });

  it("prevents concurrent interactive operations", async () => {
    const silent = vi
      .fn()
      .mockRejectedValue(new InteractionRequiredAuthError("interaction_required", "corr"));
    let resolvePopup: (value: { accessToken: string }) => void = () => {};
    const popup = vi.fn().mockReturnValue(
      new Promise((resolve) => {
        resolvePopup = resolve;
      })
    );
    const msal = {
      acquireTokenSilent: silent,
      acquireTokenPopup: popup,
    } as unknown as PublicClientApplication;

    const first = acquireToken(msal, CONFIG, ACCOUNT);
    await vi.waitFor(() => expect(popup).toHaveBeenCalledTimes(1));

    const second = acquireToken(msal, CONFIG, ACCOUNT);
    await expect(second).rejects.toThrow(/already in progress/);

    resolvePopup({ accessToken: "first-token" });
    await expect(first).resolves.toBe("first-token");
  });
});
