import { useEffect, useState } from "react";

import { errorMessage, type ApiClient } from "../api";
import { StatusBadge } from "../components/StatusBadge";
import { downloadDataset } from "../download";
import { formatBytes, formatDate } from "../format";
import type { DatasetDetail } from "../types";

const POLL_INTERVAL_MS = 3000;
const POLL_LIMIT_MS = 60_000;

interface DetailViewProps {
  readonly client: ApiClient;
  readonly datasetId: string;
  readonly onBack: () => void;
  readonly onSignOut: () => void;
  readonly onDeleted: () => void;
}

function missingPercent(value?: number): string {
  return value === undefined ? "—" : `${Number(value).toFixed(2)}%`;
}

export function DetailView({
  client,
  datasetId,
  onBack,
  onSignOut,
  onDeleted,
}: DetailViewProps) {
  const [dataset, setDataset] = useState<DatasetDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [pollExpired, setPollExpired] = useState(false);
  const [reload, setReload] = useState(0);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let timer: number | undefined;
    const deadline = Date.now() + POLL_LIMIT_MS;

    async function load() {
      try {
        const data = await client.getDataset(datasetId);
        if (cancelled) {
          return;
        }
        setDataset(data);
        setError("");
        setLoading(false);
        if (data.status === "PENDING" && Date.now() < deadline) {
          timer = window.setTimeout(() => void load(), POLL_INTERVAL_MS);
        } else if (data.status === "PENDING") {
          setPollExpired(true);
        } else {
          setPollExpired(false);
        }
      } catch (caught) {
        if (cancelled) {
          return;
        }
        setLoading(false);
        setError(errorMessage(caught));
      }
    }

    void load();
    return () => {
      cancelled = true;
      if (timer !== undefined) {
        window.clearTimeout(timer);
      }
    };
  }, [client, datasetId, reload]);

  function refresh() {
    setPollExpired(false);
    setError("");
    setLoading(true);
    setReload((value) => value + 1);
  }

  async function handleDownload() {
    if (!dataset) {
      return;
    }
    setBusy(true);
    setError("");
    try {
      await downloadDataset(client, dataset.dataset_id);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete() {
    if (!dataset || !window.confirm(`Delete ${dataset.filename}? This cannot be undone.`)) {
      return;
    }
    setBusy(true);
    setError("");
    try {
      await client.deleteDataset(dataset.dataset_id);
      onDeleted();
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="page">
      <header className="topbar">
        <div>
          <button className="button secondary" onClick={onBack}>
            ← Back to datasets
          </button>
        </div>
        <button className="button secondary" onClick={onSignOut}>
          Sign out
        </button>
      </header>

      {loading && !dataset ? (
        <section className="card">
          <p className="muted">Loading dataset…</p>
        </section>
      ) : error && !dataset ? (
        <section className="card">
          <p className="error" role="alert">
            {error}
          </p>
        </section>
      ) : dataset ? (
        <section className="card">
          <div className="section-head">
            <div>
              <h1>{dataset.filename}</h1>
              <p className="muted">
                <StatusBadge status={dataset.status} /> · Uploaded {formatDate(dataset.created_at)}
              </p>
            </div>
            <div className="actions">
              <button className="button small" onClick={refresh} disabled={loading}>
                Refresh
              </button>
              <button className="button small" onClick={() => void handleDownload()} disabled={busy}>
                Download
              </button>
              <button
                className="button small danger"
                onClick={() => void handleDelete()}
                disabled={busy}
              >
                Delete
              </button>
            </div>
          </div>

          {dataset.status === "PENDING" && !pollExpired && (
            <p className="notice">Processing… this view refreshes every 3 seconds for up to one minute.</p>
          )}
          {dataset.status === "PENDING" && pollExpired && (
            <p className="notice">
              Processing is taking longer than expected. Use Refresh to check again.
            </p>
          )}
          {dataset.status === "FAILED" && (
            <p className="error" role="alert">
              {dataset.error_message ?? "Processing failed."}
            </p>
          )}
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}

          <dl className="metadata">
            <div>
              <dt>File size</dt>
              <dd>{formatBytes(dataset.size_bytes ?? dataset.profile?.size_bytes)}</dd>
            </div>
            <div>
              <dt>Last updated</dt>
              <dd>{formatDate(dataset.updated_at)}</dd>
            </div>
            <div>
              <dt>Rows</dt>
              <dd>{dataset.profile?.row_count ?? "—"}</dd>
            </div>
            <div>
              <dt>Columns</dt>
              <dd>{dataset.profile?.column_count ?? "—"}</dd>
            </div>
          </dl>

          {dataset.profile?.columns && dataset.profile.columns.length > 0 && (
            <>
              <h2>Column statistics</h2>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Column</th>
                      <th>Missing values</th>
                      <th>Missing %</th>
                    </tr>
                  </thead>
                  <tbody>
                    {dataset.profile.columns.map((column) => (
                      <tr key={column.name}>
                        <td>{column.name}</td>
                        <td>{column.missing_count ?? "—"}</td>
                        <td>{missingPercent(column.missing_pct)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </section>
      ) : null}
    </main>
  );
}
