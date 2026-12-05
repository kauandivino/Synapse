import type { CommunityResponse, MythsView, PanoramaSchema, TurnInput, TurnResponse } from "./contracts";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number | null,
  ) {
    super(message);
  }
}

interface RequestOptions {
  timeoutMs?: number;
  demoKey?: string | null;
}

async function request<T>(method: "GET" | "POST", path: string, body?: unknown, options: RequestOptions = {}): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), options.timeoutMs ?? 20_000);
  try {
    const headers: Record<string, string> = { Accept: "application/json" };
    if (body !== undefined) headers["Content-Type"] = "application/json";
    if (options.demoKey) headers["x-demo-key"] = options.demoKey;
    const response = await fetch(path, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      cache: "no-store",
      credentials: "omit",
      referrerPolicy: "no-referrer",
      signal: controller.signal,
    });
    if (!response.ok) {
      let detail = `http_${response.status}`;
      try {
        const data = await response.json();
        detail = data.detail ?? data.error ?? detail;
      } catch {
        /* corpo não-JSON */
      }
      throw new ApiError(String(detail), response.status);
    }
    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    throw new ApiError(error instanceof DOMException && error.name === "AbortError" ? "tempo_esgotado" : "falha_de_rede", null);
  } finally {
    clearTimeout(timer);
  }
}

export const api = {
  start: () => request<TurnResponse>("POST", "/api/session/start"),
  turn: (stateToken: string, input: TurnInput) =>
    request<TurnResponse>("POST", "/api/session/turn", { state_token: stateToken, input }, { timeoutMs: 30_000 }),
  panoramaSchema: () => request<PanoramaSchema>("GET", "/api/panorama/schema"),
  rede: () => request<CommunityResponse>("GET", "/api/rede"),
  mitos: () => request<MythsView>("GET", "/api/mitos"),
  get: <T>(path: string, demoKey?: string | null) => request<T>("GET", path, undefined, { demoKey }),
  post: <T>(path: string, body: unknown, demoKey?: string | null, timeoutMs?: number) =>
    request<T>("POST", path, body, { demoKey, timeoutMs }),
};
