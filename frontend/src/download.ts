import type { ApiClient } from "./api";

export async function downloadDataset(client: ApiClient, datasetId: string): Promise<void> {
  const info = await client.getDownloadInfo(datasetId);
  window.open(info.download_url, "_blank", "noopener,noreferrer");
}
