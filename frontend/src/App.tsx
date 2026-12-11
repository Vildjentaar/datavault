import { useEffect, useMemo, useState } from "react";
import type { AccountInfo } from "@azure/msal-browser";

import { callDatasetApi, getMsal, isAuthConfigured, signIn, signOut, type ApiResult } from "./auth";
import { CSV_LIMITS, loadPublicConfig } from "./config";

export function App() {
  const config = useMemo(() => loadPublicConfig(), []);
  const configured = isAuthConfigured(config);
  const [account, setAccount] = useState<AccountInfo | null>(null);
  const [apiResult, setApiResult] = useState<ApiResult | null>(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!configured) {
      return;
    }
    void getMsal(config).then((msal) => {
      const [existing] = msal.getAllAccounts();
      if (existing) {
        setAccount(existing);
      }
    });
  }, [config, configured]);

  async function run(action: () => Promise<void>): Promise<void> {
    setBusy(true);
    setMessage("");
    try {
      await action();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "The operation failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main
      style={{
        fontFamily: "system-ui, sans-serif",
        maxWidth: "48rem",
        margin: "2rem auto",
        padding: "0 1rem",
      }}
    >
      <h1>DataVault</h1>
      <p>
        Multi-cloud CSV dataset manager (Azure Static Web + Functions API + Entra ID, AWS
        Private S3 + Lambda Profiler + DynamoDB).
      </p>

      <section aria-label="Authentication">
        <h2>Microsoft Entra sign-in</h2>
        {!configured && <p>Authentication is not configured for this build.</p>}
        {configured && !account && (
          <button disabled={busy} onClick={() => run(async () => setAccount(await signIn(config)))}>
            Sign in with Microsoft
          </button>
        )}
        {account && (
          <>
            <p>Signed in as {account.name ?? account.username}</p>
            <button
              disabled={busy}
              onClick={() =>
                run(async () => {
                  setApiResult(await callDatasetApi(config, account));
                })
              }
            >
              Call authenticated dataset API
            </button>{" "}
            <button disabled={busy} onClick={() => run(async () => {
              await signOut(config, account);
              setAccount(null);
              setApiResult(null);
            })}>
              Sign out
            </button>
          </>
        )}
        {busy && <p>Working…</p>}
        {message && <p role="alert">{message}</p>}
        {apiResult && (
          <section aria-label="API response">
            <h3>API response ({apiResult.status})</h3>
            <pre style={{ whiteSpace: "pre-wrap", wordBreak: "break-word" }}>{apiResult.body}</pre>
          </section>
        )}
      </section>

      <section aria-label="Dataset contract limits">
        <h2>Upload Limits</h2>
        <ul>
          <li>Maximum file size: {CSV_LIMITS.maxBytes / (1024 * 1024)} MiB</li>
          <li>Maximum columns: {CSV_LIMITS.maxColumns}</li>
          <li>Maximum rows: {CSV_LIMITS.maxDataRows.toLocaleString("en-US")}</li>
        </ul>
      </section>
    </main>
  );
}
