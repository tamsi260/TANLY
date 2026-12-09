# -*- coding: utf-8 -*-
import io
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

p = r"E:\比赛\挑战杯\04_比赛事务\专利申请\实用新型专利技术交底书_多波长同轴防损匀光耦合装置.docx"
out = r"E:\比赛\挑战杯\tmp_docx_dump.txt"
doc = Document(p)

lines = []

def iter_block_items(parent):
    body = parent.element.body
    for child in body.iterchildren():
        if child.tag == qn('w:p'):
            yield Paragraph(child, parent)
        elif child.tag == qn('w:tbl'):
            yield Table(child, parent)

i = 0
for block in iter_block_items(doc):
    if isinstance(block, Paragraph):
        t = block.text.strip()
        if t:
            lines.append(f"[P{i}] {t}")
    else:
        lines.append(f"[TABLE{i}]")
        for row in block.rows:
            cells = [c.text.strip().replace("\n", " / ") for c in row.cells]
            lines.append(" | ".join(cells))
    i += 1

with io.open(out, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print("ok", len(lines))
