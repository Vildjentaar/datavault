import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import type { AccountInfo } from "@azure/msal-browser";

import {
  getStoredConsent,
  initializeAnalytics,
  storeConsent,
  type AnalyticsConsent as ConsentValue,
} from "./analytics";
import { createApiClient, errorMessage } from "./api";
import { acquireApiToken, initializeAuth, isAuthConfigured, signIn, signOut } from "./auth";
import { AnalyticsConsent } from "./components/AnalyticsConsent";
import { loadPublicConfig } from "./config";
import { useHashRoute } from "./routing";
import { DashboardView } from "./views/DashboardView";
import { DetailView } from "./views/DetailView";
import { LoginView } from "./views/LoginView";

export function App() {
  const config = useMemo(() => loadPublicConfig(), []);
  const configured = isAuthConfigured(config);
  const [account, setAccount] = useState<AccountInfo | null>(null);
  const [authLoading, setAuthLoading] = useState(configured);
  const [authBusy, setAuthBusy] = useState(false);
  const [authError, setAuthError] = useState("");
  const [consent, setConsent] = useState<ConsentValue>(() => getStoredConsent());
  const route = useHashRoute();

  useEffect(() => {
    if (!configured) {
      setAuthLoading(false);
      return;
    }
    let cancelled = false;
    void initializeAuth(config)
      .then((next) => {
        if (!cancelled) {
          setAccount(next);
        }
      })
      .catch((caught) => {
        if (!cancelled) {
          setAuthError(errorMessage(caught));
        }
      })
      .finally(() => {
        if (!cancelled) {
          setAuthLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [config, configured]);

  useEffect(() => {
    if (consent === "granted") {
      initializeAnalytics(config.gaMeasurementId, true);
    }
  }, [consent, config.gaMeasurementId]);

  const getToken = useCallback(async () => {
    if (!account) {
      throw new Error("Not signed in.");
    }
    return acquireApiToken(config, account);
  }, [account, config]);

  const client = useMemo(
    () => (account ? createApiClient(config, getToken) : null),
    [account, config, getToken]
  );

  async function handleSignIn() {
    setAuthBusy(true);
    setAuthError("");
    try {
      setAccount(await signIn(config));
    } catch (caught) {
      setAuthError(errorMessage(caught));
    } finally {
      setAuthBusy(false);
    }
  }

  async function handleSignOut() {
    setAuthBusy(true);
    try {
      if (account) {
        await signOut(config, account);
      }
    } catch (caught) {
      setAuthError(errorMessage(caught));
    } finally {
      setAccount(null);
      route.navigate("#/");
      setAuthBusy(false);
    }
  }

  function grantConsent() {
    storeConsent("granted");
    setConsent("granted");
  }

  function declineConsent() {
    storeConsent("denied");
    setConsent("denied");
  }

  let content: ReactNode;
  if (authLoading) {
    content = (
      <main className="page">
        <p className="muted">Checking sign-in…</p>
      </main>
    );
  } else if (!account || !client) {
    content = (
      <LoginView
        configured={configured}
        busy={authBusy}
        error={authError}
        onSignIn={() => void handleSignIn()}
      />
    );
  } else if (route.datasetId) {
    content = (
      <DetailView
        key={route.datasetId}
        client={client}
        datasetId={route.datasetId}
        onBack={() => route.navigate("#/")}
        onSignOut={() => void handleSignOut()}
        onDeleted={() => route.navigate("#/")}
      />
    );
  } else {
    content = (
      <DashboardView
        client={client}
        accountName={account.name ?? account.username}
        onOpen={(datasetId) => route.navigate(`#/datasets/${encodeURIComponent(datasetId)}`)}
        onSignOut={() => void handleSignOut()}
      />
    );
  }

  return (
    <>
      {content}
      {config.gaMeasurementId && consent === null && (
        <AnalyticsConsent onGrant={grantConsent} onDecline={declineConsent} />
      )}
    </>
  );
}
