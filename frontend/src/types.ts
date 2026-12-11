export type DatasetStatus = "PENDING" | "READY" | "FAILED" | "DELETING" | string;

export interface DatasetSummary {
  readonly dataset_id: string;
  readonly filename: string;
  readonly size_bytes?: number;
  readonly status: DatasetStatus;
  readonly created_at?: string;
  readonly updated_at?: string;
  readonly error_message?: string;
  readonly row_count?: number;
  readonly column_count?: number;
}

export interface ColumnProfile {
  readonly name: string;
  readonly missing_count?: number;
  readonly missing_pct?: number;
}

export interface DatasetProfile {
  readonly row_count?: number;
  readonly column_count?: number;
  readonly size_bytes?: number;
  readonly columns?: ColumnProfile[];
}

export interface DatasetDetail extends DatasetSummary {
  readonly profile?: DatasetProfile;
}

export interface DatasetList {
  readonly items: DatasetSummary[];
  readonly next_token: string | null;
}

export interface DownloadInfo {
  readonly dataset_id: string;
  readonly download_url: string;
  readonly expires_in: number;
}
