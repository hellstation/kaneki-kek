import type { OsintModule, SearchMeta } from "./types";

export function toJson(meta: SearchMeta, modules: OsintModule[]) {
  return JSON.stringify({ meta, modules }, null, 2);
}

export function toTxt(meta: SearchMeta, modules: OsintModule[]) {
  const lines = [`Kaneki Kek`, `Query: ${meta.query}`, `Type: ${meta.query_type}`, ""];
  for (const m of modules) {
    lines.push(`## ${m.title} (${m.status}, ${m.count})`);
    lines.push(JSON.stringify(m.data ?? {}, null, 2));
    lines.push("");
  }
  return lines.join("\n");
}

export function toMarkdown(meta: SearchMeta, modules: OsintModule[]) {
  const lines = [`# Kaneki Kek`, "", `**Query:** \`${meta.query}\``, `**Type:** ${meta.query_type}`, ""];
  for (const m of modules) {
    lines.push(`## ${m.title}`);
    lines.push("", "```json", JSON.stringify(m.data ?? {}, null, 2), "```", "");
  }
  return lines.join("\n");
}

export async function copyText(text: string) {
  await navigator.clipboard.writeText(text);
}

export function download(filename: string, text: string) {
  const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
