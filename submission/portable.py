"""Portable OOXML serialization for the public command, using the Python standard library."""
from zipfile import ZipFile,ZIP_DEFLATED
from xml.sax.saxutils import escape,quoteattr
from pathlib import Path
import math,json,sys
def cell(k):
 return (cell(k//26-1) if k>=26 else '')+chr(65+k%26)
def write(tabs,path):
 ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
 rel='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
 package='http://schemas.openxmlformats.org/package/2006/relationships'
 def relationships(items):
  return '<Relationships xmlns="'+package+'">'+''.join(f'<Relationship Id="rId{i}" Type="{rel}/{kind}" Target="{name}"/>' for i,(kind,name) in enumerate(items,1))+'</Relationships>'
 def style(f,b,fmt=0):return f'<xf numFmtId="{fmt}" fontId="{f}" fillId="{b}" borderId="0" xfId="0" applyAlignment="1" applyNumberFormat="1" applyFill="1" applyFont="1"><alignment vertical="center" wrapText="1"/></xf>'
 with ZipFile(path,'w',ZIP_DEFLATED) as z:
  def put(n,x):z.writestr(n,'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'+x)
  put('_rels/.rels',relationships([('officeDocument','xl/workbook.xml')]))
  put('xl/_rels/workbook.xml.rels',relationships([('worksheet',f'worksheets/sheet{i+1}.xml') for i in range(len(tabs))]+[('styles','styles.xml')]))
  overrides=[('workbook','sheet.main'),('styles','styles')]+[(f'worksheets/sheet{i+1}','worksheet') for i in range(len(tabs))]
  put('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'+''.join(f'<Override PartName="/xl/{n}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.{t}+xml"/>' for n,t in overrides)+'</Types>')
  put('xl/workbook.xml',f'<workbook xmlns="{ns}" xmlns:r="{rel}"><sheets>'+''.join(f'<sheet name="{t["name"]}" sheetId="{i}" r:id="rId{i}"/>' for i,t in enumerate(tabs,1))+'</sheets></workbook>')
  fonts=''.join('<font><name val="Times New Roman"/><sz val="11"/><color rgb="FF'+color+'"/>'+mark+'</font>' for color,mark in [('172F42',''),('FFFFFF','<b/>'),('006E73','<u/>')])
  xf=style(0,0)+style(1,2)+style(2,0)+style(0,0,164)+style(0,0,165)+style(0,0,2)
  put('xl/styles.xml',f'<styleSheet xmlns="{ns}"><numFmts count="2"><numFmt numFmtId="164" formatCode="0.000000"/><numFmt numFmtId="165" formatCode="0.0000E+00"/></numFmts><fonts count="3">{fonts}</fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF265A7A"/><bgColor indexed="64"/></patternFill></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="6">{xf}</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')
  for i,t in enumerate(tabs):
   n=max(len(b['head']) for b in t['blocks']);widths=[max(21,min(67,max(len(str(row[j]))+5 for b in t['blocks'] for row in b['data'] if j<len(row)))) for j in range(n)]
   widths[0]=max(33,widths[0]);widths[1]=max(35,widths[1])
   cols=''.join(f'<col min="{c}" max="{c}" width="{w}" customWidth="1"/>' for c,w in enumerate(widths,1))
   data=[];merges=[];links=[]
   def row(ix,values,kind=0,wide=False,to=None):
    if wide:merges.append(f'<mergeCell ref="A{ix}:{cell(min(5,n-1))}{ix}"/>')
    if to:links.append(f'<hyperlink ref="A{ix}" location="&apos;{to}&apos;!A1"/>')
    ht=45 if wide or kind else max(22,18*max(math.ceil(len(str(v))/(widths[j]*.75)) for j,v in enumerate(values))+5)
    cells=[]
    for j,v in enumerate(values):
     if v is None:continue
     a=cell(j)+str(ix)
     if isinstance(v,bool):cells.append(f'<c r="{a}" t="b"><v>{int(v)}</v></c>')
     elif isinstance(v,(int,float)):
      fmt=0 if isinstance(v,int) else 4 if 0<abs(v)<.000001 else 3
      if headers[j].startswith("RD "):fmt=5
      cells.append(f'<c r="{a}" s="{fmt}"><v>{v}</v></c>')
     else:
      s=2 if to and j==0 else kind
      cells.append(f'<c r="{a}" s="{s}" t="inlineStr"><is><t>{escape(v)}</t></is></c>')
    data.append(f'<row r="{ix}" ht="{ht}" customHeight="1">'+''.join(cells)+'</row>')
   row(1,[t['title']],1,True);row(2,['Return to index',t['name']] if i else [t['name']],to='00_Index' if i else None);row(3,['Aggregate results'])
   start=5
   for b in t['blocks']:
    headers=b['head'];row(start,[b['desc']],0,True);row(start+1,headers,1)
    for j,values in enumerate(b['data']):row(start+2+j,values,to=values[0] if not i else None)
    start+=len(b['data'])+4
   put(f'xl/worksheets/sheet{i+1}.xml',f'<worksheet xmlns="{ns}"><sheetViews><sheetView workbookViewId="0" showGridLines="0"><pane ySplit="6" state="frozen" topLeftCell="A7" activePane="bottomLeft"/></sheetView></sheetViews><cols>{cols}</cols><sheetData>'+''.join(data)+'</sheetData><mergeCells count="'+str(len(merges))+'">'+''.join(merges)+'</mergeCells><hyperlinks>'+''.join(links)+'</hyperlinks></worksheet>')
if __name__=='__main__':write(json.loads(Path(sys.argv[1]).read_text()),sys.argv[2])
