import { useEffect, useState } from "react";

export interface HashRoute {
  readonly datasetId: string | null;
  readonly navigate: (path: string) => void;
}

function parseDatasetId(hash: string): string | null {
  const clean = hash.replace(/^#/, "");
  const match = /^\/datasets\/([^/]+)$/.exec(clean);
  return match ? decodeURIComponent(match[1]) : null;
}

export function useHashRoute(): HashRoute {
  const [hash, setHash] = useState(() => window.location.hash || "#/");

  useEffect(() => {
    const onChange = () => setHash(window.location.hash || "#/");
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);

  const navigate = (path: string) => {
    window.location.hash = path.startsWith("#") ? path : `#${path}`;
  };

  return { datasetId: parseDatasetId(hash), navigate };
}
