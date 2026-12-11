interface LoginViewProps {
  readonly configured: boolean;
  readonly busy: boolean;
  readonly error: string;
  readonly onSignIn: () => void;
}

export function LoginView({ configured, busy, error, onSignIn }: LoginViewProps) {
  return (
    <main className="login-shell">
      <section className="login-card">
        <h1>DataVault</h1>
        <p className="muted">
          Multi-cloud CSV dataset manager. Sign in to upload, profile, download and delete your
          datasets.
        </p>
        {configured ? (
          <button className="button primary" disabled={busy} onClick={onSignIn}>
            {busy ? "Signing in…" : "Sign in with Microsoft"}
          </button>
        ) : (
          <p className="notice">Authentication is not configured for this build.</p>
        )}
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
      </section>
    </main>
  );
}
