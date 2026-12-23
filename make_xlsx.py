# -*- coding: utf-8 -*-
"""生成 Excel 交付件：全表 + 3 种默写表。"""
import json, random
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties

BASE = r"E:\dsh-workspace\english1604"
rows = json.load(open(BASE + r"\final.json", encoding="utf-8"))

TITLE = "义务教育英语课程标准（2022年版）初中词汇表 · 1604 词"
SUB = ("说明：词目按字母顺序，取自新课标三级词汇（小学二级 505 + 初中三级 1600，去重后 1604 词）。"
       "音标、词性、释义供学习参考。下方标签页：1 全表｜2 英译汉默写｜3 汉译英默写｜4 乱序默写。")

thin = Side(style="thin", color="D9D9D9")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
HEAD_FILL = PatternFill("solid", fgColor="2F5597")
ZEBRA = PatternFill("solid", fgColor="F2F5FA")
F_TITLE = Font(name="微软雅黑", size=15, bold=True)
F_SUB = Font(name="微软雅黑", size=9, color="595959")
F_HEAD = Font(name="微软雅黑", size=10, bold=True, color="FFFFFF")
F_BODY = Font(name="微软雅黑", size=10)
F_WORD = Font(name="Arial", size=10.5, bold=True)
F_IPA = Font(name="Lucida Sans Unicode", size=10)
CENTER = Alignment(horizontal="center", vertical="center")
LEFT = Alignment(horizontal="left", vertical="center")


def header(ws, titles, widths, title_row=1, head_row=3):
    n = len(titles)
    ws.merge_cells(start_row=title_row, start_column=1, end_row=title_row, end_column=n)
    c = ws.cell(row=title_row, column=1, value=TITLE)
    c.font = F_TITLE
    c.alignment = CENTER
    ws.row_dimensions[title_row].height = 30
    ws.merge_cells(start_row=title_row + 1, start_column=1, end_row=title_row + 1, end_column=n)
    c = ws.cell(row=title_row + 1, column=1, value=SUB)
    c.font = F_SUB
    c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=False)
    for i, t in enumerate(titles, 1):
        c = ws.cell(row=head_row, column=i, value=t)
        c.font = F_HEAD
        c.fill = HEAD_FILL
        c.alignment = CENTER
        c.border = BORDER
        ws.column_dimensions[get_column_letter(i)].width = widths[i - 1]
    ws.row_dimensions[head_row].height = 22
    ws.freeze_panes = ws.cell(row=head_row + 1, column=1)
    ws.auto_filter.ref = "A%d:%s%d" % (head_row, get_column_letter(n), head_row)
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.print_title_rows = "%d:%d" % (head_row, head_row)


def put_row(ws, row, values, fonts, aligns, zebra):
    for i, v in enumerate(values, 1):
        c = ws.cell(row=row, column=i, value=v)
        c.font = fonts[i - 1]
        c.alignment = aligns[i - 1]
        c.border = BORDER
        if zebra:
            c.fill = ZEBRA


wb = Workbook()

# ---------- 1 全表 ----------
ws = wb.active
ws.title = "1-词汇全表"
header(ws, ["序号", "单词", "音标", "词性", "释义"], [7, 20, 26, 20, 70])
for k, r in enumerate(rows, 1):
    put_row(ws, k + 3, [k, r["word"], r["phonetic"], r["pos"], r["gloss"]],
            [F_BODY, F_WORD, F_IPA, F_BODY, F_BODY], [CENTER, LEFT, LEFT, LEFT, LEFT], k % 2 == 0)

# ---------- 2 英译汉默写 ----------
ws2 = wb.create_sheet("2-英译汉默写")
header(ws2, ["序号", "单词", "音标", "释义（自测）"], [7, 22, 28, 95])
for k, r in enumerate(rows, 1):
    put_row(ws2, k + 3, [k, r["word"], r["phonetic"], ""],
            [F_BODY, F_WORD, F_IPA, F_BODY], [CENTER, LEFT, LEFT, LEFT], k % 2 == 0)

# ---------- 3 汉译英默写 ----------
ws3 = wb.create_sheet("3-汉译英默写")
header(ws3, ["序号", "释义", "单词（自测）"], [7, 85, 42])
for k, r in enumerate(rows, 1):
    put_row(ws3, k + 3, [k, r["gloss"], ""],
            [F_BODY, F_BODY, F_WORD], [CENTER, LEFT, LEFT], k % 2 == 0)

# ---------- 4 乱序默写 ----------
ws4 = wb.create_sheet("4-乱序默写")
header(ws4, ["序号", "单词", "音标", "词性", "释义"], [7, 20, 26, 20, 70])
shuffled = rows[:]
random.seed(2024)
random.shuffle(shuffled)
for k, r in enumerate(shuffled, 1):
    put_row(ws4, k + 3, [k, r["word"], r["phonetic"], r["pos"], ""],
            [F_BODY, F_WORD, F_IPA, F_BODY, F_BODY], [CENTER, LEFT, LEFT, LEFT, LEFT], k % 2 == 0)

out = BASE + r"\初中英语课标词汇1604词（含音标+释义+默写）.xlsx"
wb.save(out)
print("saved", out)
