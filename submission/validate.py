"""Read back data, links, figures and document structure without reading clinical files."""
from common25 import *
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from docx import Document
from PIL import Image
from math import isclose
from portable import cell
def check(spec,book):
 count=0;links=0
 with ZipFile(book) as z:
  assert not z.testzip()
  assert not any(re.search('externalLinks|connections|vbaProject|comments|embeddings',k) for k in z.namelist())
  assert [e.get('name') for e in ET.fromstring(z.read('xl/workbook.xml')).findall('./{*}sheets/{*}sheet')]==[t['name'] for t in spec]
  shared=[''.join(e.itertext()) for e in ET.fromstring(z.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in z.namelist() else []
  for i,t in enumerate(spec):
   sheet=ET.fromstring(z.read(f'xl/worksheets/sheet{i+1}.xml'));a={}
   for v in sheet.findall('.//{*}c'):
    raw=v.findtext('{*}v');kind=v.get('t','n')
    assert kind!='e'
    if kind=='inlineStr':value=''.join(v.find('{*}is').itertext())
    elif raw==None:continue
    elif kind=='s':value=shared[int(raw)]
    elif kind=='b':value=bool(int(raw))
    elif kind=='n':value=float(raw)
    else:value=raw
    a[v.get('r')]=value
   links+=len(sheet.findall('.//{*}hyperlink'))+len(sheet.findall('.//{*}f'))
   row=5
   for block in t['blocks']:
    for j,record in enumerate([block['head']]+block['data']):
     for k,x in enumerate(record):
      address=cell(k)+str(row+1+j);y=a.get(address)
      ok=(x==y or (x in (None,'') and y in (None,'')) or (isinstance(x,float) and isinstance(y,float) and isclose(x,y,rel_tol=2e-14,abs_tol=0)))
      assert ok,(t['name'],address,x,y)
      count+=1
    row+=4+len(block['data'])
 assert links==2*(len(spec)-1)
 print('Workbook verification',len(spec),count,links)
if __name__=='__main__':
 check(json.loads(Path(sys.argv[3]).read_text()),S/'V2.5_Supplementary_Data.xlsx')
 s=Document(S/'V2.5_Supplementary_Material.docx')
 assert s.tables[21].cell(0,1).text=='Analysis'
 assert len(s.tables[21].rows)==15 and len(s.tables[35].rows)==7
 for j,db in enumerate('me'):
  row=s.tables[21].rows[7+7*j].cells
  r=one('HF',db=db,analysis='No brain or arrest',grp=2)
  assert row[1].text=='No brain injury or arrest code' and row[2].text==f"{r['deaths']:,}/{r['total']:,}"
  assert s.tables[35].cell(1+3*j,1).text=='P4 vs P2'
  for idx,scheme in enumerate(('Unweighted','Raw','1%','2.5%'),1):
   v=one('Diagnostics',model=['A','Aligned'][j],stage='Joint',scheme=scheme)['ESS']
   assert s.tables[24+j].cell(idx,2).text==format(v,',.1f')
 assert len(s.inline_shapes)==6 and len(s.tables)==36
 assert len({m[1] for p in s.paragraphs if (m:=re.match(r'Table S(\d+)\.',p.text))})==10
 for i in range(1,7):
  with Image.open(O/'02_Main_Figures'/f'Figure_{i}.tiff') as im:assert im.mode=='RGB' and min(im.info['dpi'])>=599
  for ext in ('png','tiff','svg','pdf'):
   path=F/ext.upper()/f'Figure_S{i}.{ext}'
   assert path.stat().st_size>1000
   if ext in ('png','tiff'):
    with Image.open(path) as im:assert min(im.info['dpi'])>=599
 assert len([r for r in R['CIF'] if r['day'] in (1,4,7,10,14,18,21,24,28)])==72
 print('Figure and supplement checks complete')
