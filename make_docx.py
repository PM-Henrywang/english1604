# -*- coding: utf-8 -*-
"""生成 Word 打印版（A4，表格带页码，表头跨页重复）。"""
import json
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = r"E:\dsh-workspace\english1604"
rows = json.load(open(BASE + r"\final.json", encoding="utf-8"))

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.top_margin = Cm(1.6)
sec.bottom_margin = Cm(1.4)
sec.left_margin = Cm(1.6)
sec.right_margin = Cm(1.4)

style = doc.styles["Normal"]
style.font.name = "微软雅黑"
style.font.size = Pt(9)
style._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")


def add_page_number(paragraph):
    run = paragraph.add_run()
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    run._r.addnext(fld)


# 标题
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("义务教育英语课程标准（2022年版）初中词汇表")
r.font.size = Pt(16)
r.font.bold = True

p2 = doc.add_paragraph()
p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
r2 = p2.add_run("共 1604 词 · 含音标 / 词性 / 释义")
r2.font.size = Pt(9.5)
r2.font.color.rgb = RGBColor(0x59, 0x59, 0x59)

note = doc.add_paragraph()
note.paragraph_format.space_after = Pt(4)
rn = note.add_run("说明：词目按字母顺序，取自新课标三级词汇（小学二级 505 + 初中三级 1600，去重后 1604 词）。"
                  "释义以课标/中考词汇表为准，个别词补充了常用义项；音标以英式为主。")
rn.font.size = Pt(8)
rn.font.color.rgb = RGBColor(0x59, 0x59, 0x59)

table = doc.add_table(rows=1, cols=5)
table.style = "Table Grid"
table.alignment = WD_TABLE_ALIGNMENT.CENTER
table.autofit = False
widths = [Cm(1.2), Cm(3.4), Cm(4.6), Cm(3.4), Cm(5.4)]

hdr = table.rows[0]
for i, text in enumerate(["序号", "单词", "音标", "词性", "释义"]):
    cell = hdr.cells[i]
    cell.width = widths[i]
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.font.bold = True
    run.font.size = Pt(9)

# 表头跨页重复
trPr = hdr._tr.get_or_add_trPr()
tblHeader = OxmlElement("w:tblHeader")
tblHeader.set(qn("w:val"), "true")
trPr.append(tblHeader)

for k, r in enumerate(rows, 1):
    tr = table.add_row()
    cells = tr.cells
    # 行内不跨页断开
    trPr = tr._tr.get_or_add_trPr()
    cant = OxmlElement("w:cantSplit")
    trPr.append(cant)
    values = [str(k), r["word"], r["phonetic"], r["pos"], r["gloss"]]
    for i, v in enumerate(values):
        cell = cells[i]
        cell.width = widths[i]
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        if i == 0:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(v)
        run.font.size = Pt(8.5)
        if i == 1:
            run.font.name = "Arial"
            run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
        if i == 2:
            run.font.name = "Lucida Sans Unicode"
            run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")

# 页脚页码
footer_p = sec.footer.paragraphs[0]
footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = footer_p.add_run("第 ")
run.font.size = Pt(8)
add_page_number(footer_p)
run2 = footer_p.add_run(" 页")
run2.font.size = Pt(8)

out = BASE + r"\初中英语课标词汇1604词（打印版）.docx"
doc.save(out)
print("saved", out, len(table.rows) - 1, "rows")
