import { vi } from "vitest";

interface FakeReply {
  status?: number;
  data?: unknown;
  error_code?: string;
  message?: string;
}

/** Answers requests from a list such as { "GET /auth/me": { data: ... } }. */
export function fakeApi(replies: Record<string, FakeReply>) {
  const fetchMock = vi.fn(async (url: string, options?: RequestInit) => {
    const key = `${options?.method ?? "GET"} ${url.replace("/api/v1", "")}`;
    const reply = replies[key];
    if (!reply) throw new Error(`Unexpected request: ${key}`);
    const { status = 200, ...body } = reply;
    return new Response(JSON.stringify({ code: status, message: "", data: null, ...body }), {
      status,
    });
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}
