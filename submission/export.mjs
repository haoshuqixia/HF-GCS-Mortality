import fs from 'node:fs/promises'
import {Workbook,SpreadsheetFile,FileBlob} from '@oai/artifact-tool'
const [input,output,preview]=process.argv.slice(2)
const spec=JSON.parse(await fs.readFile(input,'utf8'))
const book=Workbook.create({defaultFont:'Times New Roman'})
const font={name:'Times New Roman',size:11,color:'#172F42'}
const col=n=>n<26?String.fromCharCode(65+n):col(Math.floor(n/26)-1)+col(n%26)
const sheets=spec.map(s=>book.worksheets.add(s.name))
const index=spec[0].name=='00_Index'
for (const [i,s] of spec.entries()){
 const sh=sheets[i],all=s.blocks, n=Math.max(...all.map(b=>b.head.length)),last=col(n-1)
 sh.showGridLines=false
 const widths=Array.from({length:n},(_,c)=>Math.max(c?19:25,...all.map(b=>Math.min(65,Math.max(0,...b.data.map(r=>typeof r[c]==='string'?r[c].length:0))*1.1+4))))
 if(index&&i>0)widths[1]=Math.max(widths[1],34)
 if(index&&i===0)widths.splice(0,4,37,56,42,12)
 if(index&&i===1)widths.splice(0,6,22,35,51,51,64,20)
 if(index&&i===20)widths[1]=100
 if(!index&&s.widths)widths.splice(0,n,...s.widths)
 let cursor=5
 for (let b of all){b.row=cursor+2;cursor+=b.data.length+4}
 const base=sh.getRange('A1:'+last+cursor)
 base.format.font=font;base.format.verticalAlignment='center';base.format.rowHeight=22
 widths.forEach((w,c)=>sh.getRange(col(c)+'1:'+col(c)+cursor).format.columnWidth=w)
 const banner=(r,title,bg,fg,h,size,bold)=>{
  const rng=sh.getRange('A'+r+':'+col(Math.min(5,n-1))+r)
  rng.merge();rng.values=[[title]];rng.format.fill=bg;rng.format.font={...font,bold,color:fg,size};rng.format.rowHeight=h;rng.format.wrapText=true;rng.format.horizontalAlignment='left'
 }
 banner(1,s.title,'#153E5F','#FFFFFF',34,15,true)
 if(index&&i>0){
  sh.getRange('A2').formulas=[['=HYPERLINK("#\'00_Index\'!A1","Return to index")']]
  sh.getRange('A2').format.font={...font,color:'#006E73',underline:'single'}
  sh.getRange('B2').values=[[s.name]]
 }else sh.getRange('A2').values=[[s.name]]
 sh.getRange('A3').values=[[index?'Aggregate results':'Audit records']]
 sh.getRange('A3').format.font={...font,italic:true,color:'#516A7A'}
 sh.getRange('A4').format.rowHeight=5
 for (const b of all){
  const h=b.row-1, start=h+1, end=h+b.data.length, right=col(b.head.length-1)
  banner(h-1,b.desc,'#E4F1F2','#00575F',42,11,true)
  const head=sh.getRange('A'+h+':'+right+h);head.values=[b.head]
  head.format.fill='#265A7A';head.format.font={...font,bold:true,color:'#FFFFFF'};head.format.wrapText=true;head.format.rowHeight=41;head.format.horizontalAlignment='center'
  const body=sh.getRange('A'+start+':'+right+end)
  body.values=b.data;body.format.wrapText=true
  const lines=b.data.map(r=>Math.max(1,...r.map((v,j)=>typeof v=='string'?v.split('\n').reduce((q,l)=>q+Math.max(1,Math.ceil(l.length/(widths[j]*.77))),0):1)))
  const height=Math.max(...lines)
  if(height<=3)body.format.rowHeight=height*16+6
  else if(b.data.length>200)body.format.rowHeight=Math.min(360,height*16+7)
  else lines.forEach((q,j)=>sh.getRange('A'+(start+j)).format.rowHeight=Math.min(375,q*17+8))
  const left=sh.getRange('A'+start+':A'+end)
  left.format.fill='#F0F6F8';left.format.font={...font,bold:true,color:'#174D6F'}
  for (let j=0;j<b.head.length;j++){
   const vals=b.data.map(r=>r[j]).filter(x=>typeof x=='number')
   if(!vals.length)continue
   const k=b.head[j],range=sh.getRange(col(j)+start+':'+col(j)+end)
   let f=vals.every(v=>Number.isInteger(v))?'#,##0':'0.000000'
   if(/^(P value|Holm P|interaction|overall|score check|tolerance)$/i.test(k)||vals.some(x=>x!==0&&Math.abs(x)<.0000005))f='0.0000E+00'
   if(k.startsWith('RD '))f='0.00'
   if(k.includes('(%)')||k=='Percent missing')f='0.00'
   if(!index)f='General'
   range.setNumberFormat(f)
  }
  if(index&&i===0){
   left.formulas=b.data.map(([n])=>['=HYPERLINK("#\''+n+'\'!A1","'+n+'")'])
   left.format.font={...font,underline:'single',color:'#006E73',bold:true}
  }
 }
 sh.freezePanes.freezeRows(6)
}
book.recalculate()
if(preview)await fs.mkdir(preview,{recursive:true})
for (const s of spec){
 const sc=await book.inspect({kind:'table',range:"'"+s.name+"'!A5:D9",include:'values,formulas',tableMaxRows:5,tableMaxCols:4,maxChars:450})
 if(preview){
  await fs.writeFile(preview+'/'+s.name+'.txt',sc.ndjson)
  const snap=await book.render({sheetName:s.name,range:'A1:'+col(Math.min(5,s.blocks[0].head.length-1))+'11',scale:0.65,format:'png'})
  await fs.writeFile(preview+'/'+s.name+'.png',new Uint8Array(await snap.arrayBuffer()))
 }
}
const err=await book.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:5}})
console.log(err.ndjson.slice(0,300))
const file=await SpreadsheetFile.exportXlsx(book);await file.save(output)
await fs.writeFile(input+'.layout',JSON.stringify(spec.map(s=>s.blocks.map(b=>b.row))))
const reopened=await SpreadsheetFile.importXlsx(await FileBlob.load(output))
for(const t of spec){
 const sheet=reopened.worksheets.getItem(t.name)
 for (const b of t.blocks){
  const first=sheet.getRange('A'+b.row).values[0][0]
  if(String(first)!=String(b.data[0][0]))throw Error('Readback failed at '+t.name+': '+first)
 }
}
console.log('Verified',spec.length,'sheets')
