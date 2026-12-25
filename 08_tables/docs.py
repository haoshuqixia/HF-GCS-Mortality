"""Assemble editable Word tables and place each plot with its caption."""

from legends import *
from docx import Document
from docx.shared import Pt, Mm, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from PIL import Image
from pathlib import Path
from io import BytesIO
font = 'Times New Roman'

def node(n, **args):
    a = OxmlElement('w:' + n)
    for k, v in args.items():
        a.set(qn('w:' + k), str(v))
    return a

def para(p, t, sz=10, bold=False, center=False, after=4, before=0):
    p.alignment = 1 if center else 0
    f = p.paragraph_format
    f.space_after = Pt(after)
    f.space_before = Pt(before)
    f.line_spacing = 1.04
    for chunk in re.split('(\\([A-D]\\))', str(t)) if len(str(t)) > 95 else [str(t)]:
        r = p.add_run(chunk)
        r.font.name = font
        r.font.size = Pt(sz)
        r.font.bold = bold or chunk in ['(A)', '(B)', '(C)', '(D)']
        r.font.color.rgb = RGBColor(0, 0, 0)
    return p

def create(land=True):
    doc = Document()
    doc.settings.element.append(node('doNotAutoCompressPictures'))
    st = doc.styles['Normal']
    st.font.name = font
    st.font.size = Pt(10)
    st.paragraph_format.space_after = Pt(0)
    st.paragraph_format.line_spacing = 1
    s = doc.sections[0]
    s.orientation = WD_ORIENT.LANDSCAPE if land else WD_ORIENT.PORTRAIT
    s.page_width = Mm(297 if land else 210)
    s.page_height = Mm(241 if land else 297)
    s.left_margin = s.right_margin = Mm(17 if land else 22)
    s.top_margin = Mm(12 if land else 20)
    s.bottom_margin = Mm(13 if land else 20)
    doc.core_properties.author = ''
    doc.core_properties.last_modified_by = ''
    return doc

def page(doc):
    if len(doc.paragraphs) > 0:
        p = doc.add_page_break()
        p.paragraph_format.line_spacing = Pt(1)
        p.runs[0].font.size = Pt(1)

def figfile(k, ext):
    return next((F if k.startswith('F') else S).glob(k + '_*.' + ext))

def figure(doc, k):
    page(doc)
    title, body = leg[k]
    p = doc.add_paragraph()
    p.alignment = 1
    p.paragraph_format.space_after = Pt(7)
    p.add_run().add_picture(str(figfile(k, 'png')), width=Mm(180))
    para(doc.add_paragraph(), label(k) + title, 12, True, after=4)
    para(doc.add_paragraph(), body, 10)

def table(doc, k):
    a = meta[k]
    z = main[k]
    para(doc.add_paragraph(), a['title'], 12, True, after=6, before=4)
    widths = a['width'] or [100 / len(z.columns)] * len(z.columns)
    w = [Mm(262 * j / sum(widths)) for j in widths]
    tab = doc.add_table(rows=len(z) + 1, cols=len(w))
    tab.alignment = WD_TABLE_ALIGNMENT.CENTER
    tab.autofit = False
    pp = tab._tbl.tblPr
    bord = node('tblBorders')
    for b in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        bord.append(node(b, val='single' if b in ['top', 'bottom'] else 'nil', sz=10, color='000000'))
    pp.append(bord)
    m = node('tblCellMar')
    for b in ['top', 'left', 'bottom', 'right']:
        m.append(node(b, w=28 if b in ['top', 'bottom'] else 45, type='dxa'))
    pp.append(m)
    for c, t in zip(tab.columns, w):
        c.width = t
    for i, (row, vals) in enumerate(zip(tab.rows, [z.columns.tolist()] + z.values.tolist())):
        prop = row._tr.get_or_add_trPr()
        prop.append(node('cantSplit'))
        if not i:
            prop.append(node('tblHeader', val='true'))
        group = not any(vals[1:])
        size = 9 if len(z) >= 22 or len(w) >= 8 or k.startswith(('S16', 'S17')) else 10
        for j, (cell, value) in enumerate(zip(row.cells, vals)):
            cell.width = w[j]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if not i:
                ln = node('tcBorders')
                ln.append(node('bottom', val='single', sz=6, color='000000'))
                cell._tc.get_or_add_tcPr().append(ln)
            para(cell.paragraphs[0], value, size, not i or group, j > 0, 0, 1 if group else 0)
    para(doc.add_paragraph(), a['note'], 9.5, after=5, before=5)

def body(doc, n):
    for a in 'AB':
        if a == 'A' or n == 1:
            page(doc)
        table(doc, str(n) + a)

def run():
    doc = create()
    for k in ['F1', 'F2', 'F3', 'F4', 'F5', 'F6', 1, 2, 3]:
        if type(k) == int:
            body(doc, k)
        else:
            figure(doc, k)
    doc.save(root / (prefix + 'Main_Figures_and_Tables.docx'))
    doc = create()
    for k in sorted((k for k in leg if k.startswith('S'))):
        figure(doc, k)
    for k in main:
        if k.startswith('S'):
            page(doc)
            table(doc, k)
    doc.save(root / (prefix + 'Supplementary_Materials.docx'))
if __name__ == '__main__':
    run()
