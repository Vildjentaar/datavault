import { describe, expect, it } from "vitest";

import redirectHtml from "../redirect.html?raw";

describe("MSAL redirect bridge page", () => {
  it("runs only the bridge, not the React application", () => {
    expect(redirectHtml).toContain("@azure/msal-browser/redirect-bridge");
    expect(redirectHtml).toContain("broadcastResponseToMainFrame");
    expect(redirectHtml).not.toContain("main.tsx");
    expect(redirectHtml).not.toContain("createRoot");
    expect(redirectHtml).not.toContain("gtag");
    expect(redirectHtml).not.toContain("datasets/");
  });
});
