import { useCallback, useEffect, useRef, useState, type ChangeEvent } from "react";

import { errorMessage, type ApiClient } from "../api";
import { trackDatasetUploaded } from "../analytics";
import { StatusBadge } from "../components/StatusBadge";
import { downloadDataset } from "../download";
import { formatBytes, formatDate } from "../format";
import type { DatasetSummary } from "../types";

const MAX_UPLOAD_BYTES = 5 * 1024 * 1024;

interface DashboardViewProps {
  readonly client: ApiClient;
  readonly accountName: string;
  readonly onOpen: (datasetId: string) => void;
  readonly onSignOut: () => void;
}

export function DashboardView({ client, accountName, onOpen, onSignOut }: DashboardViewProps) {
  const [items, setItems] = useState<DatasetSummary[]>([]);
  const [nextToken, setNextToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    try {
      const page = await client.listDatasets();
      setItems(page.items);
      setNextToken(page.next_token);
      setError("");
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setLoading(false);
    }
  }, [client]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  async function loadMore() {
    if (!nextToken || loadingMore) {
      return;
    }
    setLoadingMore(true);
    try {
      const page = await client.listDatasets(nextToken);
      setItems((previous) => [...previous, ...page.items]);
      setNextToken(page.next_token);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setLoadingMore(false);
    }
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    setError("");
    setNotice("");
    const selected = event.target.files?.[0] ?? null;
    if (!selected) {
      setFile(null);
      return;
    }
    if (!selected.name.toLowerCase().endsWith(".csv")) {
      setError("Choose a .csv file.");
      setFile(null);
      event.target.value = "";
      return;
    }
    if (selected.size > MAX_UPLOAD_BYTES) {
      setError("CSV exceeds the 5 MiB limit.");
      setFile(null);
      event.target.value = "";
      return;
    }
    setFile(selected);
  }

  async function upload() {
    if (!file || uploading) {
      return;
    }
    setUploading(true);
    setError("");
    setNotice("");
    try {
      const created = await client.uploadDataset(file);
      trackDatasetUploaded(file.size);
      setNotice(`Uploaded ${file.name} — status ${created.status}.`);
      setFile(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
      await refresh();
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setUploading(false);
    }
  }

  async function handleDownload(item: DatasetSummary) {
    setBusyId(item.dataset_id);
    setError("");
    try {
      await downloadDataset(client, item.dataset_id);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusyId(null);
    }
  }

  async function handleDelete(item: DatasetSummary) {
    if (!window.confirm(`Delete ${item.filename}? This cannot be undone.`)) {
      return;
    }
    setBusyId(item.dataset_id);
    setError("");
    try {
      await client.deleteDataset(item.dataset_id);
      setNotice(`Deleted ${item.filename}.`);
      await refresh();
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusyId(null);
    }
  }

  return (
    <main className="page">
      <header className="topbar">
        <div>
          <h1>DataVault</h1>
          <p className="muted">Signed in as {accountName}</p>
        </div>
        <button className="button secondary" onClick={onSignOut}>
          Sign out
        </button>
      </header>

      <section className="card">
        <h2>Upload dataset</h2>
        <div className="upload-row">
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,text/csv"
            onChange={handleFileChange}
            disabled={uploading}
            aria-label="CSV file"
          />
          <button className="button primary" onClick={upload} disabled={!file || uploading}>
            {uploading ? "Uploading…" : "Upload CSV"}
          </button>
        </div>
        <p className="muted">
          Maximum 5 MiB, 100 columns and 100,000 rows. Profiling runs asynchronously after upload.
        </p>
        {notice && <p className="notice">{notice}</p>}
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
      </section>

      <section className="card">
        <div className="section-head">
          <h2>Datasets</h2>
          <button className="button secondary" onClick={() => void refresh()} disabled={loading}>
            Refresh
          </button>
        </div>

        {loading ? (
          <p className="muted">Loading datasets…</p>
        ) : items.length === 0 ? (
          <p className="empty">No datasets yet. Upload a CSV to get started.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Filename</th>
                  <th>Size</th>
                  <th>Uploaded</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.dataset_id}>
                    <td>
                      <button className="link" onClick={() => onOpen(item.dataset_id)}>
                        {item.filename}
                      </button>
                    </td>
                    <td>{formatBytes(item.size_bytes)}</td>
                    <td>{formatDate(item.created_at)}</td>
                    <td>
                      <StatusBadge status={item.status} />
                    </td>
                    <td className="actions">
                      <button className="button small" onClick={() => onOpen(item.dataset_id)}>
                        Open
                      </button>
                      <button
                        className="button small"
                        disabled={busyId === item.dataset_id}
                        onClick={() => void handleDownload(item)}
                      >
                        Download
                      </button>
                      <button
                        className="button small danger"
                        disabled={busyId === item.dataset_id}
                        onClick={() => void handleDelete(item)}
                      >
                        Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {nextToken && (
          <button className="button secondary" onClick={() => void loadMore()} disabled={loadingMore}>
            {loadingMore ? "Loading…" : "Load more"}
          </button>
        )}
      </section>
    </main>
  );
}
