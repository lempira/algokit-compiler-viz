import type {
  CompileRequest,
  CompileResponse,
  HealthResponse,
  VersionsResponse,
} from "./types";

const API_BASE = "/api/v1";

export async function compileCode(
  request: CompileRequest
): Promise<CompileResponse> {
  const response = await fetch(`${API_BASE}/compile`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    throw new Error(`Compilation failed: ${response.statusText}`);
  }

  return response.json();
}

export async function getHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE}/health`);

  if (!response.ok) {
    throw new Error(`Health check failed: ${response.statusText}`);
  }

  return response.json();
}

export async function getVersions(): Promise<VersionsResponse> {
  const response = await fetch(`${API_BASE}/versions`);

  if (!response.ok) {
    throw new Error(`Failed to fetch versions: ${response.statusText}`);
  }

  return response.json();
}