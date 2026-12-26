const API_PREFIX = "/api/v1";

/** An error from the backend. `code` is one of its fixed names, such as NOT_LOGGED_IN. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  /** Sent as JSON, except FormData, which is how files are sent. */
  body?: unknown;
}

interface ApiBody<T> {
  message: string;
  error_code?: string;
  data: T;
}

const UNAVAILABLE = "We could not reach the server. Please try again in a moment.";

/** Send a request and return the `data` part of the standard response. */
export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body } = options;
  const isJson = body !== undefined && !(body instanceof FormData);
  let response: Response;
  try {
    response = await fetch(API_PREFIX + path, {
      method,
      headers: isJson ? { "Content-Type": "application/json" } : undefined,
      body: isJson ? JSON.stringify(body) : (body as FormData | undefined),
    });
  } catch {
    throw new ApiError(0, "SERVER_UNAVAILABLE", UNAVAILABLE);
  }

  const result = (await response.json().catch(() => null)) as ApiBody<T> | null;
  if (!result) throw new ApiError(response.status, "SERVER_UNAVAILABLE", UNAVAILABLE);
  if (!response.ok) {
    throw new ApiError(response.status, result.error_code ?? "UNKNOWN", result.message);
  }
  return result.data;
}
