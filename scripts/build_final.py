#!/usr/bin/env python3
"""Concatenate build/p*.md into FINAL .md and render a self-contained RTL HTML."""
import html
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
BUILD = ROOT / "build"
OUT_MD = ROOT / "FINAL_Jobs_Salmi_Oualid.md"
OUT_HTML = ROOT / "FINAL_Jobs_Salmi_Oualid.html"

parts = sorted(BUILD.glob("p*.md"))
md = "\n\n".join(p.read_text(encoding="utf-8").rstrip() + "\n" for p in parts)
OUT_MD.write_text(md, encoding="utf-8")

# ---------- inline ----------
LINK_RE = re.compile(r"\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)")
URL_RE = re.compile(r"(?<![\w\"'=/])(https?://[^\s<>\"\[\]|]+)")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
TRAIL = ".,;:،؛"


def fix_url(u: str) -> str:
    while u and u[-1] in TRAIL:
        u = u[:-1]
    while u.endswith(")") and u.count("(") < u.count(")"):
        u = u[:-1]
    return u


def inline(text: str) -> str:
    text = html.escape(text, quote=False)
    stash = []

    def link_sub(m):
        label, url = m.group(1), m.group(2)
        stash.append(f'<a href="{url}" target="_blank" rel="noopener">{label}</a>')
        return f"\x00{len(stash)-1}\x00"

    text = LINK_RE.sub(link_sub, text)

    def url_sub(m):
        raw = m.group(1)
        url = fix_url(raw)
        tail = raw[len(url):]
        stash.append(f'<a href="{url}" target="_blank" rel="noopener">{url}</a>')
        return f"\x00{len(stash)-1}\x00{tail}"

    text = URL_RE.sub(url_sub, text)
    text = BOLD_RE.sub(r"<strong>\1</strong>", text)
    text = re.sub(r"\x00(\d+)\x00", lambda m: stash[int(m.group(1))], text)
    return text


# ---------- blocks ----------
lines = md.split("\n")
out = []
toc = []  # (level, id, title)
h2n = 0
h3n = 0
title = ""

i = 0
list_open = None  # 'ul' | 'ol'
box_open = False
box_list_open = False


def close_list():
    global list_open
    if list_open:
        out.append(f"</{list_open}>")
        list_open = None


def close_box():
    global box_open, box_list_open
    if box_list_open:
        out.append("</ul>")
        box_list_open = False
    if box_open:
        out.append("</div>")
        box_open = False


while i < len(lines):
    ln = lines[i]
    s = ln.rstrip()

    if s.startswith("# ") and not title:
        title = s[2:].strip()
        close_list(); close_box()
        out.append(f"<h1>{inline(title)}</h1>")
        out.append("\x01TOC\x01")
        i += 1
        continue
    if s.startswith("## "):
        close_list(); close_box()
        h2n += 1; h3n = 0
        hid = f"s{h2n}"
        t = s[3:].strip()
        toc.append((2, hid, t))
        out.append(f'<h2 id="{hid}">{inline(t)} <a class="top" href="#top">↑ الفهرس</a></h2>')
        i += 1
        continue
    if s.startswith("### "):
        close_list(); close_box()
        h3n += 1
        hid = f"s{h2n}-{h3n}"
        t = s[4:].strip()
        toc.append((3, hid, t))
        out.append(f'<h3 id="{hid}">{inline(t)}</h3>')
        i += 1
        continue
    if s.startswith("#### "):
        close_list(); close_box()
        out.append(f"<h4>{inline(s[5:].strip())}</h4>")
        i += 1
        continue
    if s.startswith(">"):
        close_list()
        if not box_open:
            out.append('<div class="box">')
            box_open = True
        body = s[1:].strip()
        if body.startswith("- "):
            if not box_list_open:
                out.append("<ul>")
                box_list_open = True
            out.append(f"<li>{inline(body[2:])}</li>")
        elif body == "":
            if box_list_open:
                out.append("</ul>")
                box_list_open = False
        else:
            if box_list_open:
                out.append("</ul>")
                box_list_open = False
            out.append(f"<p>{inline(body)}</p>")
        i += 1
        continue
    if s.startswith("|"):
        close_list(); close_box()
        rows = []
        while i < len(lines) and lines[i].rstrip().startswith("|"):
            rows.append(lines[i].rstrip())
            i += 1
        cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
        header = cells[0]
        body = [r for r in cells[1:] if not all(re.fullmatch(r":?-+:?", c or "-") for c in r)]
        out.append('<div class="tw"><table dir="ltr">')
        out.append("<thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in header) + "</tr></thead>")
        out.append("<tbody>")
        for r in body:
            r = r + [""] * (len(header) - len(r))
            out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r[:len(header)]) + "</tr>")
        out.append("</tbody></table></div>")
        continue
    m_ol = re.match(r"^(\d+)\. (.*)$", s)
    if s.startswith("- ") or m_ol:
        close_box()
        kind = "ol" if m_ol else "ul"
        if list_open != kind:
            close_list()
            out.append(f"<{kind}>")
            list_open = kind
        content = m_ol.group(2) if m_ol else s[2:]
        out.append(f"<li>{inline(content)}</li>")
        i += 1
        continue
    if s == "":
        close_list(); close_box()
        i += 1
        continue
    if s == "---":
        close_list(); close_box()
        out.append("<hr>")
        i += 1
        continue
    close_list(); close_box()
    out.append(f"<p>{inline(s)}</p>")
    i += 1

close_list(); close_box()

# ---------- TOC ----------
toc_html = ['<nav class="toc" id="top"><div class="toc-title">الفهرس</div><ul>']
for lvl, hid, t in toc:
    if lvl == 2:
        toc_html.append(f'<li><a href="#{hid}">{inline(t)}</a>')
        subs = [(h, tt) for (l, h, tt) in toc if l == 3 and h.startswith(hid + "-")]
        if subs:
            toc_html.append("<ul>" + "".join(f'<li><a href="#{h}">{inline(tt)}</a></li>' for h, tt in subs) + "</ul>")
        toc_html.append("</li>")
toc_html.append("</ul></nav>")
body_html = "\n".join(out).replace("\x01TOC\x01", "\n".join(toc_html))

CSS = """
:root{--accent:#1d6b8f;--grey:#f0f0f0;--zebra:#fafafa;--line:#d9d9d9;--text:#1f1f1f}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;padding:24px 20px 60px;background:#fff;color:var(--text);
 font-family:"Noto Naskh Arabic","Segoe UI",Tahoma,Arial,sans-serif;font-size:16px;line-height:1.75}
main{max-width:1280px;margin:0 auto}
h1{color:var(--accent);font-size:1.7em;line-height:1.4;margin:0 0 16px;border-bottom:3px solid var(--accent);padding-bottom:10px}
h2{color:var(--accent);font-size:1.4em;margin:40px 0 12px;border-bottom:2px solid var(--accent);padding-bottom:6px}
h3{font-size:1.15em;margin:28px 0 8px;color:#123f56}
h4{font-size:1.02em;margin:20px 0 6px;color:#123f56}
h2 .top{font-size:.6em;font-weight:normal;margin-right:12px;text-decoration:none;color:var(--accent);opacity:.8}
a{color:var(--accent);text-decoration:underline;text-underline-offset:2px;overflow-wrap:anywhere}
a:hover{opacity:.8}
p{margin:6px 0}
ul,ol{margin:6px 0 10px;padding-right:26px;padding-left:0}
li{margin:3px 0}
.box{background:#f5f9fb;border-right:4px solid var(--accent);border-radius:4px;padding:10px 16px;margin:10px 0 18px}
.box p{margin:6px 0}
.toc{background:#fff;border:1px solid var(--line);border-radius:6px;padding:10px 18px;margin:0 0 24px}
.toc-title{font-weight:bold;color:var(--accent);margin-bottom:4px}
.toc ul{list-style:none;padding-right:0;margin:0;display:flex;flex-wrap:wrap;gap:4px 18px}
.toc ul ul{display:block;padding-right:16px;margin-top:2px;font-size:.92em}
.toc ul ul li{display:inline-block;margin-left:12px}
.toc a{text-decoration:none}
.toc a:hover{text-decoration:underline}
.tw{overflow-x:auto;margin:8px 0 16px}
table{border-collapse:collapse;width:100%;font-size:13px;line-height:1.5;text-align:left}
th{background:var(--grey);border:1px solid var(--line);padding:6px 8px;font-weight:bold;vertical-align:bottom;white-space:nowrap}
td{border:1px solid var(--line);padding:6px 8px;vertical-align:top}
tbody tr:nth-child(even){background:var(--zebra)}
td:first-child{font-weight:600;min-width:160px}
td{min-width:90px}
strong{font-weight:bold}
hr{border:0;border-top:1px solid var(--line);margin:24px 0}
@media print{
 body{padding:0;font-size:12px}
 .toc{page-break-after:avoid}
 h2{page-break-after:avoid;margin-top:24px}
 .tw{overflow:visible}
 table{font-size:9.5px}
 th{background:#eee !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}
 tbody tr:nth-child(even){background:#f7f7f7 !important;-webkit-print-color-adjust:exact;print-color-adjust:exact}
 tr{page-break-inside:avoid}
 a{color:#000}
 h2 .top{display:none}
}
"""

doc = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>{CSS}</style>
</head>
<body>
<main>
{body_html}
</main>
</body>
</html>
"""
OUT_HTML.write_text(doc, encoding="utf-8")

# ---------- counts of job rows per destination ----------
counts = {}
cur = None
in_jobs = False
for ln in md.split("\n"):
    if ln.startswith("## ") or ln.startswith("### "):
        cur = ln.lstrip("#").strip()
        in_jobs = False
    if ln.startswith("|"):
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if cells and cells[0] == "الوظيفة":
            in_jobs = True
            continue
        if in_jobs:
            if all(re.fullmatch(r":?-+:?", c or "-") for c in cells):
                continue
            counts[cur] = counts.get(cur, 0) + 1
    elif ln.strip() == "" :
        pass
    elif not ln.startswith("|") and in_jobs and not ln.startswith("**") and not ln.startswith("#"):
        # text paragraph ends a jobs table but a following jobs table re-opens via header
        in_jobs = False
for k, v in counts.items():
    print(f"{v:4d}  {k}")
print("TOTAL", sum(counts.values()))
print("MD bytes", OUT_MD.stat().st_size, "HTML bytes", OUT_HTML.stat().st_size)
