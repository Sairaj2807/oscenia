"""Build PDFs of the guides from their markdown. Needs reportlab (pip install reportlab).

    python docs/build-pdfs.py [OUTPUT_DIR]      # default: the folder above the repo

Handles the markdown the guides use: #/## headings, paragraphs, "- " lists, tables, code fences,
**bold**, `code` and [links](...) (shown as their text).
"""
import pathlib
import re
import sys
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import ListFlowable, ListItem, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle

NAVY = colors.HexColor("#0b1530")
GOLD = colors.HexColor("#9a7b2f")
B = ParagraphStyle("b", fontName="Helvetica", fontSize=10, leading=14.5, spaceAfter=5)
H1 = ParagraphStyle("h1", parent=B, fontName="Helvetica-Bold", fontSize=22, leading=26, textColor=NAVY, spaceAfter=10)
H2 = ParagraphStyle("h2", parent=B, fontName="Helvetica-Bold", fontSize=14, leading=18, textColor=GOLD, spaceBefore=12, spaceAfter=6)
C = ParagraphStyle("c", parent=B, fontName="Courier", fontSize=8.5, leading=11)
CELL = ParagraphStyle("cell", parent=B, fontSize=9, leading=12, spaceAfter=0)


def inline(t):
    t = escape(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`([^`]+)`", r'<font name="Courier" size="9">\1</font>', t)
    return re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)


def flow(lines):
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("# "):
            out.append(Paragraph(inline(line[2:]), H1))
        elif line.startswith("## "):
            out.append(Paragraph(inline(line[3:]), H2))
        elif line.startswith("> "):
            out.append(Paragraph(inline(line[2:]), B))
        elif line.startswith("```"):
            j, blk = i + 1, []
            while not lines[j].startswith("```"):
                blk.append(lines[j])
                j += 1
            out.append(Preformatted("\n".join(blk), C))
            i = j
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                if not re.match(r"^\|[-| ]+\|$", lines[i]):
                    rows.append([Paragraph(inline(c.strip()), CELL) for c in lines[i].strip().strip("|").split("|")])
                i += 1
            i -= 1
            t = Table(rows, colWidths=[45 * mm] + [None] * (len(rows[0]) - 1), repeatRows=1)
            t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#efe7d2")),
                                   ("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
            out += [t, Spacer(1, 6)]
        elif re.match(r"^(- |\d+\. )", line):
            items = []
            while i < len(lines) and (re.match(r"^(- |\d+\. )", lines[i]) or lines[i].startswith("  ")):
                if lines[i].startswith("  "):
                    items[-1] += " " + lines[i].strip()
                else:
                    items.append(re.sub(r"^(- |\d+\. )", "", lines[i]))
                i += 1
            i -= 1
            out.append(ListFlowable([ListItem(Paragraph(inline(x), B)) for x in items], bulletType="bullet", leftIndent=14))
        elif line.strip():
            para = [line]
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"^(#|\||- |\d+\. |```|> )", lines[i + 1]):
                i += 1
                para.append(lines[i])
            out.append(Paragraph(inline(" ".join(para)), B))
        i += 1
    return out


def build(src, out, name):
    def footer(c, d):
        c.setFont("Helvetica", 8)
        c.setFillColor(colors.grey)
        c.drawString(20 * mm, 10 * mm, name)
        c.drawRightString(190 * mm, 10 * mm, f"Page {d.page}")

    text = pathlib.Path(src).read_text(encoding="utf-8").split("\n")
    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                            topMargin=18 * mm, bottomMargin=18 * mm, title=name)
    doc.build(flow(text), onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    here = pathlib.Path(__file__).resolve().parent
    out_dir = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else here.parent.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    for md, pdf, name in [
        ("Website-Admin-Guide.md", "Oscenia-Website-Admin-Guide.pdf", "Oscenia - Website admin guide"),
        ("Roles-and-Permissions.md", "Oscenia-Roles-and-Permissions.pdf", "Oscenia - Roles and permissions"),
        ("DEPLOY-RUNBOOK.md", "Oscenia-Deploy-Runbook.pdf", "Oscenia - Deploy runbook"),
        ("SESSION-HANDOFF.md", "Oscenia-Session-Handoff.pdf", "Oscenia - Session handoff"),
    ]:
        build(here / md, out_dir / pdf, name)
        print("wrote", out_dir / pdf)
