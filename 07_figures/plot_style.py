"""Define the shared color palette and require the study typeface."""

col = ['#0072B2', '#009E73', '#D55E00', '#8C568B']
dc = ['#245A8D', '#087F78']
ink = '#192E40'
muted = '#506475'
grey = '#d9e2e7'
lines = ['-', (0, (4, 2)), (0, (6, 1.5, 1.5, 1.5)), (0, (1.5, 1.3))]
WIDTH = 178 / 25.4
import os
from pathlib import Path
from matplotlib import font_manager
if os.environ.get('HF_FONTS'):
    for f in Path(os.environ['HF_FONTS']).glob('*.ttf'):
        if 'times' in f.stem.lower():
            font_manager.fontManager.addfont(str(f))
font_manager.findfont('Times New Roman', fallback_to_default=False)
