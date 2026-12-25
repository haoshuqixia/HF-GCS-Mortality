"""Resize vector pages without rasterizing the plotted objects."""

import sys, re
from pypdf import PdfReader, PdfWriter
from pathlib import Path
p = Path(sys.argv[1])
width = float(sys.argv[2]) * 72
reader = PdfReader(p.with_suffix('.pdf'))
page = reader.pages[0]
page.scale_by(width / float(page.mediabox.width))
w = PdfWriter()
w.add_page(page)
w.write(str(p.with_suffix('.tmp')))
p.with_suffix('.tmp').replace(p.with_suffix('.pdf'))
s = p.with_suffix('.svg').read_text()
a, b = map(float, re.search('width="([0-9.]+)pt" height="([0-9.]+)pt"', s).groups())
s = re.sub('width="[0-9.]+pt" height="[0-9.]+pt"', f'width="{width:.5f}pt" height="{b * width / a:.5f}pt"', s, count=1)
p.with_suffix('.svg').write_text(s)
