import { config } from '@/lib/config';

/** Shape of every API error (see backend app/core/errors.py). */
export type ApiErrorBody = {
  error: { code: string; message: string; request_id: string | null; details?: unknown[] };
};

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly requestId: string | null = null,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

type RequestOptions = { method?: string; body?: unknown; timeoutMs?: number; signal?: AbortSignal };

/**
 * Minimal JSON client. Stage 2 adds auth headers + token refresh here.
 * Later the request/response types will be generated from the backend's OpenAPI schema.
 */
export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, timeoutMs = 10_000 } = options;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  options.signal?.addEventListener('abort', () => controller.abort());
  try {
    let response: Response;
    try {
      response = await fetch(`${config.apiUrl}${path}`, {
        method,
        headers: { Accept: 'application/json', ...(body ? { 'Content-Type': 'application/json' } : {}) },
        body: body ? JSON.stringify(body) : undefined,
        signal: controller.signal,
      });
    } catch {
      throw new ApiError(0, 'network_error', 'Cannot reach the AutoSphere server.');
    }
    const data: unknown = await response.json().catch(() => null);
    if (!response.ok) {
      const err = (data as ApiErrorBody | null)?.error;
      throw new ApiError(
        response.status,
        err?.code ?? 'http_error',
        err?.message ?? `Request failed (${response.status})`,
        err?.request_id ?? response.headers.get('X-Request-ID'),
      );
    }
    return data as T;
  } finally {
    clearTimeout(timer);
  }
}
