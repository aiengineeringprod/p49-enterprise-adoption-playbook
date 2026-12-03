/** Thin client for the API. The key lives in memory only and is sent as X-API-Key on every call. */
export class ApiError extends Error {
  readonly code: string;
  readonly status: number;
  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

export function newIdempotencyKey(): string {
  return crypto.randomUUID ? crypto.randomUUID() : `key-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

export async function apiRequest<T>(key: string, path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: { ...(init?.body ? { "Content-Type": "application/json" } : {}), "X-API-Key": key, ...init?.headers },
  });
  const data = response.status === 204 ? null : await response.json();
  if (!response.ok) {
    throw new ApiError(response.status, data?.error?.code ?? String(response.status), data?.error?.message ?? "Request failed");
  }
  return data as T;
}

/** Downloads an export as a file. The key travels in the header, never in the URL. */
export async function downloadExport(key: string, url: string, fileName: string): Promise<void> {
  const response = await fetch(url, { headers: { "X-API-Key": key } });
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new ApiError(response.status, data?.error?.code ?? String(response.status), data?.error?.message ?? "Export failed");
  }
  const blob = await response.blob();
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = fileName;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(link.href);
}
