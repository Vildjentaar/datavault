import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, createApiClient } from "./api";
import type { PublicAppConfig } from "./config";

const CONFIG: PublicAppConfig = {
  apiBaseUrl: "https://api.example/api",
  tenantId: "tenant",
  spaClientId: "spa",
  apiScope: "api://api/access_as_user",
  gaMeasurementId: "",
};

function response(status: number, body: unknown): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => (body === null ? "" : JSON.stringify(body)),
  } as Response;
}

const token = async () => "test-token";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("authenticated API client", () => {
  it("queries the owner list with pagination and bearer token", async () => {
    const fetchMock = vi.fn().mockResolvedValue(response(200, { items: [], next_token: null }));
    vi.stubGlobal("fetch", fetchMock);

    const client = createApiClient(CONFIG, token);
    await client.listDatasets("abc");

    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("https://api.example/api/datasets?limit=20&next_token=abc");
    expect((init.headers as Headers).get("Authorization")).toBe("Bearer test-token");
  });

  it("uploads multipart CSV without retrying an ambiguous failure", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(response(413, { error: "payload_too_large", message: "Too large." }));
    vi.stubGlobal("fetch", fetchMock);

    const client = createApiClient(CONFIG, token);
    const file = new File(["a,b\n1,2\n"], "data.csv", { type: "text/csv" });

    await expect(client.uploadDataset(file)).rejects.toBeInstanceOf(ApiError);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [, init] = fetchMock.mock.calls[0];
    expect(init.method).toBe("POST");
    expect(init.body).toBeInstanceOf(FormData);
  });

  it("maps sanitized API errors and encodes dataset identifiers", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(response(404, { error: "not_found", message: "Dataset not found." }));
    vi.stubGlobal("fetch", fetchMock);

    const client = createApiClient(CONFIG, token);

    await expect(client.getDataset("a/b")).rejects.toMatchObject({
      status: 404,
      code: "not_found",
      message: "Dataset not found.",
    });
    expect(fetchMock.mock.calls[0][0]).toBe("https://api.example/api/datasets/a%2Fb");
  });

  it("returns the presigned download information", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        response(200, {
          dataset_id: "d1",
          download_url: "https://example.invalid/object",
          expires_in: 60,
        })
      )
    );

    const client = createApiClient(CONFIG, token);
    const info = await client.getDownloadInfo("d1");

    expect(info.expires_in).toBe(60);
    expect(info.download_url).toBe("https://example.invalid/object");
  });
});
