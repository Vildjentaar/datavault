import { CSV_LIMITS, loadPublicConfig } from "./config";

export function App() {
  const config = loadPublicConfig();

  return (
    <main style={{ fontFamily: "system-ui, sans-serif", maxWidth: "48rem", margin: "2rem auto", padding: "0 1rem" }}>
      <h1>DataVault</h1>
      <p>
        Multi-cloud CSV dataset manager (Azure Static Web + Functions API + Entra ID, AWS Private S3 + Lambda Profiler + DynamoDB).
      </p>
      <section aria-label="Dataset contract limits">
        <h2>Upload Limits</h2>
        <ul>
          <li>Maximum file size: {CSV_LIMITS.maxBytes / (1024 * 1024)} MiB</li>
          <li>Maximum columns: {CSV_LIMITS.maxColumns}</li>
          <li>Maximum rows: {CSV_LIMITS.maxDataRows.toLocaleString("en-US")}</li>
          <li>Configured API base: {config.apiBaseUrl}</li>
        </ul>
      </section>
    </main>
  );
}
