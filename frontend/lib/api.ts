export type Row = Record<string, any>;
let refreshing: Promise<Response> | null = null;
export async function api(
  path: string,
  method = "GET",
  body?: unknown,
  retry = true,
): Promise<any> {
  const file = body instanceof FormData;
  const init: RequestInit = {
    method,
    headers: {
      "X-FS-Request": "1",
      ...(!file && body ? { "Content-Type": "application/json" } : {}),
    },
    credentials: "same-origin",
    cache: "no-store",
    body: body ? (file ? body : JSON.stringify(body)) : undefined,
  };
  const res = await fetch("/api/" + path, init);
  if (
    res.status === 401 &&
    retry &&
    !path.startsWith("auth/login") &&
    !path.startsWith("auth/register")
  ) {
    if (!refreshing)
      refreshing = fetch("/api/auth/refresh", {
        method: "POST",
        headers: { "X-FS-Request": "1" },
      }).finally(() => {
        refreshing = null;
      });
    const refreshed = await refreshing;
    if (refreshed.ok) return api(path, method, body, false);
    if (path !== "auth/me") location.assign("/login");
  }
  const data = await res.json();
  if (!res.ok)
    throw Error(
      typeof data.detail === "string"
        ? data.detail
        : (data.detail || []).map((e: Row) => e.msg).join(" · ") ||
            "Request failed",
    );
  return data;
}
export const fmt = (n: number | null | undefined, places = 0) =>
  n == null
    ? "—"
    : n.toLocaleString("en-US", {
        maximumFractionDigits: places,
        minimumFractionDigits: places,
      });
export const names = [
  "Time",
  ...Array.from({ length: 28 }, (_, i) => "V" + (i + 1)),
  "Amount",
];
export const label = (n: number) => (n === 1 ? "Flagged" : "Legitimate");
