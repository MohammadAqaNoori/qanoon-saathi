"""Render document blocks to PDF (ReportLab) and Word (python-docx)."""
import io
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _p(text: str) -> str:
    return escape(text).replace("\n", "<br/>")


def to_pdf(title: str, blocks: list[dict]) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2.5 * cm, rightMargin=2.5 * cm, topMargin=2.2 * cm, bottomMargin=2.2 * cm, title=title, author="Qanoon Saathi")
    body = ParagraphStyle("body", fontName="Times-Roman", fontSize=11.5, leading=17, alignment=TA_JUSTIFY, spaceAfter=8)
    head = ParagraphStyle("head", parent=body, fontName="Times-Bold", alignment=TA_CENTER, spaceBefore=6)
    ttl = ParagraphStyle("title", parent=head, fontSize=15, spaceAfter=14, underlineWidth=1)
    clause = ParagraphStyle("clause", parent=body, leftIndent=22, firstLineIndent=-22)
    story, n = [], 0
    for b in blocks:
        t = b["type"]
        if t == "title":
            story.append(Paragraph(f"<u>{_p(b['text'])}</u>", ttl)); n = 0
        elif t == "heading":
            story.append(Paragraph(_p(b["text"]), head)); n = 0
        elif t == "clause":
            n += 1
            story.append(Paragraph(f"{n}.&nbsp;&nbsp;{_p(b['text'])}", clause))
        elif t == "party":
            story.append(Paragraph(f"<b>{_p(b['label'])}</b>", body))
            for line in b["lines"]:
                story.append(Paragraph(_p(line), ParagraphStyle("pl", parent=body, leftIndent=18, spaceAfter=2)))
            story.append(Spacer(1, 4))
        elif t == "signatures":
            story.append(Spacer(1, 26))
            cells = [[Paragraph("_" * 26 + f"<br/><b>{_p(p['label'])}</b><br/>{_p(p['name'])}", ParagraphStyle("sg", parent=body, alignment=0, leading=14)) for p in b["parties"][i:i + 2]] for i in range(0, len(b["parties"]), 2)]
            for row in cells:
                while len(row) < 2:
                    row.append("")
            tbl = Table(cells, colWidths=[8 * cm, 8 * cm])
            tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 18)]))
            story.append(tbl)
        else:
            story.append(Paragraph(_p(b["text"]), body))
    doc.build(story)
    return buf.getvalue()


def to_docx(title: str, blocks: list[dict]) -> bytes:
    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Cm(2.5)
    style = doc.styles["Normal"]
    style.font.name, style.font.size = "Times New Roman", Pt(12)
    doc.core_properties.title, doc.core_properties.author = title, "Qanoon Saathi"
    n = 0
    for b in blocks:
        t = b["type"]
        if t in ("title", "heading"):
            para = doc.add_paragraph()
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = para.add_run(b["text"])
            run.bold = True
            run.underline = t == "title"
            run.font.size = Pt(14 if t == "title" else 12)
            n = 0
        elif t == "clause":
            n += 1
            para = doc.add_paragraph(f"{n}.  {b['text']}")
            para.paragraph_format.left_indent, para.paragraph_format.first_line_indent = Cm(0.8), Cm(-0.8)
            para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        elif t == "party":
            doc.add_paragraph().add_run(b["label"]).bold = True
            for line in b["lines"]:
                doc.add_paragraph(line).paragraph_format.left_indent = Cm(0.7)
        elif t == "signatures":
            doc.add_paragraph()
            table = doc.add_table(rows=(len(b["parties"]) + 1) // 2, cols=2)
            for i, p in enumerate(b["parties"]):
                cell = table.cell(i // 2, i % 2)
                cell.text = ""
                cell.paragraphs[0].add_run("_" * 26)
                cell.add_paragraph().add_run(p["label"]).bold = True
                cell.add_paragraph(p["name"])
        else:
            para = doc.add_paragraph(b["text"])
            para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()
