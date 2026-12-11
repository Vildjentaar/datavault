import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

const rootDir = fileURLToPath(new URL(".", import.meta.url));

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      input: {
        main: resolve(rootDir, "index.html"),
        // Inert MSAL redirect bridge: no React, routing or analytics.
        redirect: resolve(rootDir, "redirect.html"),
      },
    },
  },
  test: {
    environment: "jsdom",
  },
});
