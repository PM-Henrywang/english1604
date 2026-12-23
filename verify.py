# -*- coding: utf-8 -*-
from openpyxl import load_workbook
import pymupdf

BASE = r"E:\dsh-workspace\english1604"
wb = load_workbook(BASE + r"\初中英语课标词汇1604词（含音标+释义+默写）.xlsx")
print("sheets:", wb.sheetnames)
for ws in wb.worksheets:
    print(ws.title, "dims", ws.max_row, "x", ws.max_column, "| freeze", ws.freeze_panes,
          "| filter", ws.auto_filter.ref, "| orient", ws.page_setup.orientation,
          "| fitW", ws.page_setup.fitToWidth, "| titles", ws.print_title_rows)
ws = wb["1-词汇全表"]
for r in (1, 2, 3, 4, 1607):
    print(r, [ws.cell(row=r, column=c).value for c in range(1, 6)])
print("widths", {k: round(v.width, 1) for k, v in ws.column_dimensions.items()})
print("A1 font", ws["A1"].font.sz, ws["A1"].font.b, "| head fill", ws["A4"].fill.fgColor.rgb,
      "| zebra", ws["A5"].fill.fgColor.rgb, "| phonetic font", ws["C4"].font.name)

doc = pymupdf.open(BASE + r"\初中英语课标词汇1604词（打印版）.pdf")
print("pdf pages", doc.page_count)
for idx in (1, doc.page_count - 1):
    pix = doc[idx].get_pixmap(dpi=110)
    out = BASE + r"\preview_pg%d.png" % (idx + 1)
    pix.save(out)
    print(out)
