import type { PublicAppConfig } from "./config";
import type { DatasetDetail, DatasetList, DownloadInfo } from "./types";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export type TokenProvider = () => Promise<string>;

async function parseBody(response: Response): Promise<unknown> {
  const text = await response.text();
  if (!text) {
    return null;
  }
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

export function createApiClient(config: PublicAppConfig, getToken: TokenProvider) {
  async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const token = await getToken();
    const headers = new Headers(init.headers);
    headers.set("Authorization", `Bearer ${token}`);
    const response = await fetch(`${config.apiBaseUrl}${path}`, { ...init, headers });
    const body = await parseBody(response);
    if (!response.ok) {
      const error = body as { error?: string; message?: string } | null;
      throw new ApiError(
        response.status,
        error?.error ?? "request_failed",
        error?.message ?? `Request failed (${response.status}).`
      );
    }
    return body as T;
  }

  return {
    listDatasets(nextToken?: string | null): Promise<DatasetList> {
      const query = new URLSearchParams({ limit: "20" });
      if (nextToken) {
        query.set("next_token", nextToken);
      }
      return request<DatasetList>(`/datasets?${query.toString()}`);
    },
    uploadDataset(file: File): Promise<{ dataset_id: string; status: string }> {
      const form = new FormData();
      form.append("file", file, file.name);
      return request("/datasets", { method: "POST", body: form });
    },
    getDataset(datasetId: string): Promise<DatasetDetail> {
      return request<DatasetDetail>(`/datasets/${encodeURIComponent(datasetId)}`);
    },
    getDownloadInfo(datasetId: string): Promise<DownloadInfo> {
      return request<DownloadInfo>(`/datasets/${encodeURIComponent(datasetId)}/download`);
    },
    deleteDataset(datasetId: string): Promise<null> {
      return request<null>(`/datasets/${encodeURIComponent(datasetId)}`, { method: "DELETE" });
    },
  };
}

export type ApiClient = ReturnType<typeof createApiClient>;

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 401) {
      return "Your session has expired. Please sign in again.";
    }
    return error.message;
  }
  if (error instanceof Error && error.message) {
    return error.message;
  }
  return "Something went wrong. Please try again.";
}
