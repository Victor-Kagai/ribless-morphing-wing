"""Converts a report .docx (with inline figures) to HTML and prints it to PDF with headless Chrome.
Usage: python report_to_pdf.py <report.docx> <out.pdf> [<out.html>]"""
import sys, html, pathlib, subprocess, tempfile
import docx
from docx.oxml.ns import qn

SRC, PDF = sys.argv[1], pathlib.Path(sys.argv[2]).resolve()
HTML = pathlib.Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else PDF.with_suffix(".html")
d = docx.Document(SRC)


def runs_html(p):
    out = []
    for r in p.runs:
        t = html.escape(r.text)
        if not t:
            continue
        st = []
        if r.font.size:
            st.append(f"font-size:{r.font.size.pt}pt")
        if r.font.color is not None and r.font.color.type is not None and r.font.color.rgb is not None:
            st.append(f"color:#{r.font.color.rgb}")
        if st:
            t = f'<span style="{";".join(st)}">{t}</span>'
        if r.bold:
            t = f"<b>{t}</b>"
        if r.italic:
            t = f"<i>{t}</i>"
        out.append(t)
    return "".join(out)


def has_page_break(el):
    return any(br.get(qn("w:type")) == "page" for br in el.iter(qn("w:br")))


heads = []
parts, in_list = [], False
paras = {p._p: p for p in d.paragraphs}
tables = {t._tbl: t for t in d.tables}
ti = 0
for el in d.element.body:
    if el in paras:
        p = paras[el]
        s = p.style.name
        if s != "List Bullet" and in_list:
            parts.append("</ul>"); in_list = False
        if has_page_break(el):
            parts.append('<div class="pb"></div>')
        txt = runs_html(p)
        blips = list(el.iter(qn("a:blip")))
        if blips:
            import base64
            for b in blips:
                part = d.part.related_parts[b.get(qn("r:embed"))]
                src = "data:" + part.content_type + ";base64," + base64.b64encode(part.blob).decode()
                parts.append(f'<figure><img src="{src}"></figure>')
            continue
        if p.text.startswith("Right-click and choose Update Field"):
            parts.append("<!--TOC-->")
            continue
        if s.startswith("Heading"):
            lvl = 1 if s.endswith("1") else 2
            hid = f"h{len(heads)}"
            heads.append((lvl, p.text, hid))
            parts.append(f'<h{lvl} id="{hid}">{html.escape(p.text)}</h{lvl}>')
        elif s == "List Bullet":
            if not in_list:
                parts.append("<ul>"); in_list = True
            parts.append(f"<li>{txt}</li>")
        elif txt:
            centred = p.alignment is not None and int(p.alignment) == 1
            parts.append(f'<p class="cap">{txt}</p>' if centred else f"<p>{txt}</p>")
    elif el in tables:
        if in_list:
            parts.append("</ul>"); in_list = False
        t = tables[el]
        rows = []
        for i, r in enumerate(t.rows):
            tag = "th" if (i == 0 and ti > 0) else "td"
            cells = []
            for c in r.cells:
                inner = "<br>".join(runs_html(p) or html.escape(p.text) for p in c.paragraphs)
                cells.append(f"<{tag}>{inner}</{tag}>")
            row = "<tr>" + "".join(cells) + "</tr>"
            rows.append(f"<thead>{row}</thead><tbody>" if tag == "th" else row)
        cls = "info" if ti == 0 else "data"
        parts.append(f'<table class="{cls}">' + "".join(rows) + ("</tbody>" if ti > 0 else "") + "</table>")
        ti += 1
if in_list:
    parts.append("</ul>")

toc = '<ul class="toc">' + "".join(
    f'<li class="l{l}"><a href="#{i}">{html.escape(t)}</a></li>' for l, t, i in heads) + "</ul>"
body = "\n".join(parts).replace("<!--TOC-->", toc, 1)

CSS = """
@page { size: A4; margin: 20mm 18mm; }
body { font-family: Arial, Helvetica, sans-serif; font-size: 10pt; line-height: 1.45; color: #1a1a1a; max-width: 820px; margin: 0 auto; padding: 0 12px; }
h1 { color: #1F3864; font-size: 15pt; margin: 18px 0 6px; break-after: avoid; }
h2 { color: #1F3864; font-size: 12pt; margin: 14px 0 4px; break-after: avoid; }
p { margin: 0 0 7px; } ul { margin: 0 0 8px; padding-left: 20px; } li { margin-bottom: 3px; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 12px; font-size: 8.6pt; break-inside: auto; }
tr { break-inside: avoid; }
td, th { border: 1px solid #bfbfbf; padding: 4px 6px; vertical-align: top; text-align: left; }
th { background: #1F3864; color: #fff; }
table.info { width: auto; font-size: 10pt; } table.info td:first-child { background: #D9E1F2; font-weight: bold; }
.toc { list-style: none; padding-left: 0; } .toc .l2 { margin-left: 22px; } .toc a { color: #1a1a1a; text-decoration: none; }
.pb { break-after: page; }
figure { margin: 8px 0 2px; break-inside: avoid; } figure img { max-width: 100%; display: block; margin: 0 auto; }
p.cap { text-align: center; font-size: 8.6pt; color: #444; break-before: avoid; }
@media screen { .pb { border-top: 1px dashed #ccc; margin: 28px 0; } }
"""
import docx as _docx
DOC_TITLE = (_docx.Document(SRC).core_properties.title or "MSG-3 Systems Analysis – ATA 29 Hydraulic Power").strip()
title = DOC_TITLE + " – Victor Kagai"
HTML.write_text(f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(title)}</title>
<meta name="author" content="Victor Kagai"><style>{CSS}</style></head><body>{body}</body></html>""", encoding="utf-8")

with tempfile.TemporaryDirectory() as tmp:
    raw = pathlib.Path(tmp) / "raw.pdf"
    subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={tmp}/chrome",
                    "--no-pdf-header-footer", f"--print-to-pdf={raw}", HTML.as_uri()],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    ps = lambda t: "<FEFF" + t.encode("utf-16-be").hex().upper() + ">"
    mark = pathlib.Path(tmp) / "m.ps"
    mark.write_text("[ /Title " + ps(DOC_TITLE) + " /Author " + ps("Victor Kagai") +
                    " /Subject " + ps("Technical report") + " /Creator " + ps("Victor Kagai") + " /DOCINFO pdfmark\n", encoding="ascii")
    subprocess.run(["gs", "-q", "-dBATCH", "-dNOPAUSE", "-sDEVICE=pdfwrite", f"-sOutputFile={PDF}", str(raw), str(mark)], check=True)
print("saved", PDF, HTML)
