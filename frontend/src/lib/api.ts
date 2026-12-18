export const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8787";

export type Envelope<T> = { success: boolean; data: T | null; error: string | null };

/** Fetch a JSON envelope endpoint and return its unwrapped data payload. */
export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API}${path}`, init);
  const body = (await res.json()) as Envelope<T>;
  if (!body.success || body.data === null) {
    throw new Error(body.error ?? `HTTP ${res.status}`);
  }
  return body.data;
}

export const postJson = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify(body),
});
