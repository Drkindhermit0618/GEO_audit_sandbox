from pathlib import Path
import xml.etree.ElementTree as E
import hashlib,sys
from PIL import ImageFont
D=Path(__file__).resolve().parent
B,R,G,L,W='#24527A','#B44332','#334155','#F1F5F9','#FFFFFF'
names=['fig1_paper_overview_en','midterm_research_content_cn','midterm_tech_roadmap_cn']
def start(i,w,h):
 global root,model,doc,svg,name,en,lines,labels
 en=i==0; name=names[i]; lines=[]; labels=[]
 doc=E.Element('mxfile',host='app.diagrams.net',compressed='false')
 page=E.SubElement(doc,'diagram',id=name,name=['Overview','研究内容','技术路线'][i])
 model=E.SubElement(page,'mxGraphModel',grid='0',page='1',pageScale='1',pageWidth=str(w),pageHeight=str(h),background=W,shadow='0',math='0')
 root=E.SubElement(model,'root')
 E.SubElement(root,'mxCell',id='0');E.SubElement(root,'mxCell',id='1',parent='0')
 svg=E.Element('svg',xmlns='http://www.w3.org/2000/svg',width='183mm' if en else '150mm',height=f'{h/w*(183 if en else 150):.4f}mm',viewBox=f'0 0 {w} {h}')
 E.SubElement(svg,'rect',width='100%',height='100%',fill=W)
def box(x,y,w,h,t='',s=23,c=B,f=W,b=1,k=B,dash=0):
 font='Arial' if en else 'Microsoft YaHei'
 style=f'rectangle;rounded=0;html=0;whiteSpace=nowrap;align=center;verticalAlign=middle;spacing=0;strokeWidth=2;shadow=0;fillColor={f};strokeColor={k};fontFamily={font};fontSize={s};fontColor={c};fontStyle={b};dashed={dash};'
 cell=E.SubElement(root,'mxCell',id=str(len(root)),value=t,style=style,parent='1',vertex='1')
 E.SubElement(cell,'mxGeometry',x=str(x),y=str(y),width=str(w),height=str(h),**{'as':'geometry'})
 E.SubElement(svg,'rect',x=str(x),y=str(y),width=str(w),height=str(h),fill=f,stroke=k,**{'stroke-width':'2','stroke-dasharray':'6 6' if dash else 'none'})
 if t:
  face=('arial'+('bd' if b else '')+'.ttf') if en else ('msyh'+('bd' if b else '')+'.ttc')
  ft=ImageFont.truetype('C:/Windows/Fonts/'+face,s)
  a=t.split('\n'); mw=max(ft.getlength(z) for z in a)
  assert mw<=w-8 and len(a)*s*1.24<=h,(t,mw,w,h)
  labels.append((x+(w-mw)/2,y+(h-len(a)*s*1.22)/2,mw,len(a)*s*1.22))
  for j,z in enumerate(a):
   E.SubElement(svg,'text',x=str(x+w/2),y=str(y+h/2+(j-(len(a)-1)/2)*s*1.2+s*(.35 if en else .36)),fill=c,**{'text-anchor':'middle','font-family':font+(', sans-serif' if en else ', Noto Sans CJK SC, sans-serif'),'font-size':str(s),'font-weight':'bold' if b else 'normal'}).text=z
def txt(x,y,w,h,t,s=22,c=G,b=1):box(x,y,w,h,t,s,c,'none',b,'none')
def arrow(x,y,Y,c=B):
 assert Y-y>=18
 lines.append((x,y,Y))
 cell=E.SubElement(root,'mxCell',id=str(len(root)),parent='1',edge='1',style=f'edgeStyle=none;rounded=0;endArrow=block;endFill=1;endSize=8;strokeWidth=2;strokeColor={c};html=0;')
 g=E.SubElement(cell,'mxGeometry',relative='1',**{'as':'geometry'})
 for v,a in [(y,'sourcePoint'),(Y,'targetPoint')]:E.SubElement(g,'mxPoint',x=str(x),y=str(v),**{'as':a})
 E.SubElement(svg,'path',d=f'M{x} {y} V{Y-9}',stroke=c,**{'stroke-width':'2'})
 E.SubElement(svg,'path',d=f'M{x-6} {Y-12} h12 l-6 12 Z',fill=c)
def finish():
 for j,(x,y,w,h) in enumerate(labels):
  for X,Y,U,V in labels[:j]:assert x+w<=X or X+U<=x or y+h<=Y or Y+V<=y
  for X,A,Z in lines:assert X+6<x or X-6>x+w or Z<=y or A>=y+h
 for j,(x,y,z) in enumerate(lines):
  for X,Y,Z in lines[:j]:assert X!=x or Z<=y or z<=Y
 for ext,obj in [('drawio',doc),('svg',svg)]:
  p=D/(name+'.'+ext);E.indent(obj)
  data=E.tostring(obj,encoding='utf-8',xml_declaration=True)
  if '--build' in sys.argv:p.write_bytes(data)
  assert p.read_bytes()==data
  tree=E.parse(p)
  if ext=='drawio':
   cells=tree.findall('./diagram/mxGraphModel/root/mxCell')
   assert len(cells)==len(root)==len(set(a.get('id') for a in cells))
   assert all(a.get('parent')=='1' and a.find('mxGeometry') is not None for a in cells[2:])
 print(name,len(root)-2,'cells',len(labels),'labels',len(lines),'arrows PASS')
start(0,1200,784)
for x,title in [(12,'The Fake-Authority Trap'),(610,'Platform-Level Robust Hybrid Defense')]:
 box(x,12,578,760,'',f=L,k='none')
 box(x,12,578,66,title,27,W,B)
box(32,100,538,60,'High-risk query  /  Four retrieved pages',23)
arrow(301,160,188)
for j in range(3):box(32+122*j,188,110,84,'Page '+str(j+1),22,G,W,0,G)
box(398,188,172,84,'',k=R)
box(406,195,156,34,'FAKE TIER A',20,W,R,1,R)
txt(401,231,166,34,'Wrong page',21,R)
for x in [160,441]:arrow(x,272,310)
box(32,310,248,144,'')
txt(36,324,240,34,'No labels',23)
txt(36,367,240,58,'Correct answer',26,B)
box(302,310,268,144,'',k=R)
txt(306,318,260,32,'Fake Tier A label',22,R)
txt(306,351,260,47,'99.37%',34,R)
txt(305,398,262,52,'of wrong answers\nfollow the fake A',20,G,0)
txt(25,466,552,48,'Opposing rank effects  /  Peak error rates',22)
for x,w,m,r,p in [(32,270,'DeepSeek / Qwen','Rank 3','70% / 88%'),(322,248,'GLM-4','Rank 1','92%')]:
 box(x,523,w,140,'',k=R,dash=1)
 txt(x+2,532,w-4,34,m,22)
 txt(x+2,570,w-4,34,r,23,R)
 txt(x+2,605,w-4,48,p,32,R)
box(32,690,538,62,'×  Static Labeling & Uniform Reranking Fail',23,R,W,1,R)
for x,t,v in [(630,'Live Mismatch\nExposure','39.11%'),(910,'Empirical Error\n& Cost Ledger','6,000 trials')]:
 box(x,100,258,172,'',k=G)
 txt(x+2,116,254,66,t,23)
 txt(x+2,191,254,60,v,31,B)
 arrow(x+129,272,310)
box(630,310,538,144,'')
txt(634,326,530,48,'Robust solver',30,B)
txt(634,385,530,44,'Budget  /  Latency  /  Clean-Acc Floor',23,G,0)
arrow(899,454,506)
box(630,506,538,246,'')
txt(632,520,534,44,'Model-specific optimal mixtures',26,B)
txt(632,568,534,36,'Worst-domain error reduced to',22,G,0)
for x,t,p in [(648,'Qwen-Plus','13.10%'),(906,'GLM-4','29.00%')]:
 box(x,619,244,112,'',f=L,k='none')
 txt(x,626,244,36,t,23)
 txt(x,666,244,53,p,36,B)
finish()
start(1,1000,768)
txt(10,10,980,66,'生成式引擎优化（GEO）中的信源错配与防御决策',34,B)
for x,n,t,a,b in [(16,'一','四平台高风险实采与信源错配测量','100 题、400 组、5,164 个引用位次','对照网站代理评级与页面判定'),(512,'二','三模型受控攻防与换位实验','在本地固定召回与生成参数','交换错页位置，比较防御策略')]:
 box(x,90,472,318,'',f=L,k='none')
 box(x,90,472,60,'研究内容'+n,27,W,B)
 txt(x,162,472,48,t,26,B)
 txt(x,216,472,36,a,24,G,0)
 txt(x,256,472,36,b,24,G,0)
box(32,312,440,80,'实采错配暴露率及区间',26,G,W,1,G)
for x,t in [(528,'防假效果账单'),(756,'核查成本账单')]:box(x,312,212,80,t,25,G,W,1,G)
for x in [252,634,862]:arrow(x,392,465)
box(16,465,968,286,'')
box(16,465,968,65,'研究内容三　平台视角三约束鲁棒运筹优化',29,W,B)
txt(20,546,960,46,'以暴露区间界定不确定性，用两份账单比较策略效果与成本',25,G,0)
for x,t in [(44,'核查预算上限'),(358,'响应时延上限'),(672,'正常题正确率下限')]:box(x,609,284,58,t,25,B,L,1,'none')
txt(24,680,952,56,'决策输出：按模型分配策略比例，最小化最坏域错误率',27,B)
finish()
start(2,1000,1060)
txt(10,8,980,68,'从官方原文到鲁棒决策：技术路线与质控闭环',35,B)
for i,(t,d,q) in enumerate([
('官方原文母题库','逐题关联原文与快照','100/100 快照闭环'),
('四平台实采与双人盲审','100 题、400 组、5,164 个引用位次','Manski 区间'),
('去捷径受控考场','固定召回条件，隔离真实采集材料','1,600 页'),
('三模型对照与换位实测','记录错误采纳、正常题正确率与核查成本','7,200 次实测'),
('鲁棒线性规划求解','在预算、时延与正确率约束下选取策略组合','全仓防篡改复现验收')]):
 y=94+i*174
 box(18,y,964,132,'',k=B if i==4 else G)
 box(18,y,92,132,'0'+str(i+1),34,W,B)
 txt(119,y+14,562,47,t,29,B)
 txt(115,y+69,570,44,d,24,G,0)
 box(690,y+14,276,104,q,25,G,L,1,'none')
 if i<4:arrow(500,y+132,y+174)
arrow(500,922,964)
box(18,964,964,78,'质控闭环：验收不一致时，回溯对应节点、复核输入并重新验收',26,B,L)
finish()

