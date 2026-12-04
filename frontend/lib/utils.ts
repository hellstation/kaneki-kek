export const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function authHeader(): Record<string, string> {
  if (typeof window === "undefined") return {};
  const token = localStorage.getItem("kaneki_token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

const RETIRED_ACCENTS = new Set(
  ["#F2F0E6", "#F6F0E0", "#807D73", "#1A1917", "#FFBB00", "#DE0000", "#00A726", "#2DD4BF"].map((c) =>
    c.toLowerCase()
  )
);

export function applyAccent(color: string) {
  if (typeof document === "undefined") return;
  const next = RETIRED_ACCENTS.has(color.toLowerCase()) ? "#36C879" : color;
  document.documentElement.style.setProperty("--accent", next);
  localStorage.setItem("kaneki_accent", next);
}
