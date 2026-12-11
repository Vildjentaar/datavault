import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";

import type { ApiClient } from "../api";
import { DashboardView } from "./DashboardView";
import { trackDatasetUploaded } from "../analytics";

vi.mock("../analytics", () => ({ trackDatasetUploaded: vi.fn() }));

beforeAll(() => {
  (globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
});

beforeEach(() => {
  vi.mocked(trackDatasetUploaded).mockClear();
});

function fakeClient(overrides: Partial<ApiClient> = {}): ApiClient {
  return {
    listDatasets: vi.fn().mockResolvedValue({ items: [], next_token: null }),
    uploadDataset: vi.fn().mockResolvedValue({ dataset_id: "d1", status: "PENDING" }),
    getDataset: vi.fn(),
    getDownloadInfo: vi.fn(),
    deleteDataset: vi.fn(),
    ...overrides,
  } as unknown as ApiClient;
}

async function renderDashboard(client: ApiClient): Promise<{ container: HTMLElement; root: Root }> {
  const container = document.createElement("div");
  const root = createRoot(container);
  await act(async () => {
    root.render(
      <DashboardView client={client} accountName="Test User" onOpen={() => {}} onSignOut={() => {}} />
    );
  });
  return { container, root };
}

async function selectFile(container: HTMLElement, file: File): Promise<void> {
  const input = container.querySelector('input[type="file"]') as HTMLInputElement;
  Object.defineProperty(input, "files", { value: [file], configurable: true });
  await act(async () => {
    input.dispatchEvent(new Event("change", { bubbles: true }));
  });
}

async function clickUpload(container: HTMLElement): Promise<void> {
  const button = Array.from(container.querySelectorAll("button")).find((candidate) =>
    candidate.textContent?.includes("Upload CSV")
  ) as HTMLButtonElement;
  await act(async () => {
    button.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
}

describe("Dashboard upload analytics", () => {
  it("tracks exactly one event when the API accepts the upload", async () => {
    const client = fakeClient();
    const { container, root } = await renderDashboard(client);
    const file = new File(["a,b\n1,2\n"], "valid.csv", { type: "text/csv" });

    await selectFile(container, file);
    await clickUpload(container);

    expect(client.uploadDataset).toHaveBeenCalledTimes(1);
    expect(trackDatasetUploaded).toHaveBeenCalledTimes(1);
    expect(trackDatasetUploaded).toHaveBeenCalledWith(file.size);
    act(() => root.unmount());
  });

  it("does not track a rejected upload", async () => {
    const client = fakeClient({
      uploadDataset: vi.fn().mockRejectedValue(new Error("Upload failed")),
    });
    const { container, root } = await renderDashboard(client);
    const file = new File(["a,b\n1,2\n"], "valid.csv", { type: "text/csv" });

    await selectFile(container, file);
    await clickUpload(container);

    expect(trackDatasetUploaded).not.toHaveBeenCalled();
    expect(container.textContent).toContain("Upload failed");
    act(() => root.unmount());
  });
});
