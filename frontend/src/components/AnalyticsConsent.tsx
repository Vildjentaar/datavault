interface AnalyticsConsentProps {
  readonly onGrant: () => void;
  readonly onDecline: () => void;
}

export function AnalyticsConsent({ onGrant, onDecline }: AnalyticsConsentProps) {
  return (
    <aside className="consent" aria-label="Analytics consent">
      <p>
        Optional analytics help confirm successful uploads. Only a CSV file type and a coarse size
        bucket are sent — never filenames, dataset IDs, tokens, URLs or CSV contents.
      </p>
      <div className="actions">
        <button className="button small primary" onClick={onGrant}>
          Allow analytics
        </button>
        <button className="button small secondary" onClick={onDecline}>
          Decline
        </button>
      </div>
    </aside>
  );
}
