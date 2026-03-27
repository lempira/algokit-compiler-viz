import type {
  CompileRequest,
  CompileResponse,
  HealthResponse,
  VersionsResponse,
} from "./types";

// API base URL - configurable via env var for Cloud Run deployment
const API_BASE = import.meta.env.VITE_API_URL
  ? `${import.meta.env.VITE_API_URL}/api/v1`
  : "/api/v1";

function getErrorMessage(response: Response, context: string): string {
  switch (response.status) {
    case 404:
      return `${context}: endpoint not found`;
    case 500:
      return `${context}: server error`;
    case 502:
    case 503:
      return `${context}: service unavailable`;
    default:
      return `${context}: ${response.statusText} (${response.status})`;
  }
}

async function safeFetch(
  input: RequestInfo,
  init?: RequestInit
): Promise<Response> {
  try {
    return await fetch(input, init);
  } catch (err) {
    if (err instanceof TypeError) {
      throw new Error("Network error: unable to reach the server");
    }
    throw err;
  }
}

export async function compileCode(
  request: CompileRequest
): Promise<CompileResponse> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 120_000);

  try {
    const response = await safeFetch(`${API_BASE}/compile`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
      signal: controller.signal,
    });

    if (!response.ok) {
      throw new Error(getErrorMessage(response, "Compilation failed"));
    }

    return response.json();
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new Error("Compilation timed out");
    }
    throw err;
  } finally {
    clearTimeout(timeout);
  }
}

export async function getHealth(): Promise<HealthResponse> {
  const response = await safeFetch(`${API_BASE}/health`);

  if (!response.ok) {
    throw new Error(getErrorMessage(response, "Health check failed"));
  }

  return response.json();
}

export async function getVersions(): Promise<VersionsResponse> {
  const response = await safeFetch(`${API_BASE}/versions`);

  if (!response.ok) {
    throw new Error(getErrorMessage(response, "Failed to fetch versions"));
  }

  return response.json();
}