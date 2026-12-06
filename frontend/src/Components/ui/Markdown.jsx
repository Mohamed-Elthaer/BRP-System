import { Fragment } from "react";

const hasArabic = (s) => /[\u0600-\u06FF]/.test(s || "");

function inline(text) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g).filter(Boolean);
  return parts.map((p, i) => {
    if (p.startsWith("**") && p.endsWith("**")) return <strong key={i}>{p.slice(2, -2)}</strong>;
    if (p.startsWith("`") && p.endsWith("`")) return <code key={i} className="rounded bg-line px-1 text-xs">{p.slice(1, -1)}</code>;
    return <Fragment key={i}>{p}</Fragment>;
  });
}

export default function Markdown({ text }) {
  if (!text) return null;
  const lines = String(text).split(/\r?\n/);
  const blocks = [];
  let list = null;
  let table = null;

  const flushList = () => { if (list) { blocks.push(list); list = null; } };
  const flushTable = () => { if (table) { blocks.push(table); table = null; } };

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const t = line.trim();
    if (!t) { flushList(); flushTable(); continue; }
    if (/^\|.*\|$/.test(t)) {
      flushList();
      const cells = t.split("|").slice(1, -1).map((c) => c.trim());
      if (cells.every((c) => /^:?-+:?$/.test(c))) continue;
      if (!table) table = { type: "table", rows: [] };
      table.rows.push(cells);
      continue;
    }
    flushTable();
    const h = t.match(/^(#{1,4})\s+(.*)$/);
    if (h) { flushList(); blocks.push({ type: "h", level: h[1].length, text: h[2] }); continue; }
    const li = t.match(/^([-*]|\d+\.)\s+(.*)$/);
    if (li) {
      if (!list) list = { type: "ul", items: [] };
      list.items.push(li[2]);
      continue;
    }
    flushList();
    blocks.push({ type: "p", text: t });
  }
  flushList(); flushTable();

  const rtl = hasArabic(text);
  return (
    <div dir={rtl ? "rtl" : "ltr"} className="space-y-2 text-sm leading-relaxed">
      {blocks.map((b, i) => {
        if (b.type === "h") return <p key={i} className="font-bold text-ink" style={{ fontSize: b.level <= 2 ? "1rem" : "0.95rem" }}>{inline(b.text)}</p>;
        if (b.type === "ul") return <ul key={i} className="list-disc space-y-1 ps-5">{b.items.map((it, j) => <li key={j}>{inline(it)}</li>)}</ul>;
        if (b.type === "table") return (
          <div key={i} className="overflow-auto">
            <table className="w-full border-collapse text-xs">
              <tbody>{b.rows.map((r, ri) => <tr key={ri} className={ri === 0 ? "font-bold" : ""}>{r.map((c, ci) => <td key={ci} className="border border-line px-2 py-1">{inline(c)}</td>)}</tr>)}</tbody>
            </table>
          </div>
        );
        return <p key={i}>{inline(b.text)}</p>;
      })}
    </div>
  );
}