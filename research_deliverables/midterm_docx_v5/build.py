from docx import Document
from docx.shared import Pt,Cm,RGBColor
from docx.oxml import OxmlElement as X
from docx.oxml.ns import qn
from pathlib import Path
import re,zipfile
src=Path('../midterm_report_v5_live_data/midterm_report_v5_live_data.md').read_text(encoding='utf8').splitlines()
d=Document();sec=d.sections[0]
sec.page_height=Cm(29.7);sec.page_width=Cm(21)
sec.left_margin=sec.right_margin=Cm(2.45)
sec.top_margin=sec.bottom_margin=Cm(2.35)
sec.footer_distance=Cm(1.35)
def font(r,n,b=False):
 r.font.name='Times New Roman';r.font.size=Pt(n);r.font.bold=bool(b);r.font.color.rgb=RGBColor(0,0,0)
 a=r._element.get_or_add_rPr().rFonts
 for k in list(a.attrib):
  if 'theme' in k.lower():del a.attrib[k]
 a.set(qn('w:eastAsia'),'黑体' if b else '宋体')
for i in range(3):font(d.styles[['Normal','Heading 1','Heading 2'][i]],[12,16,14][i],i>0)
ft=sec.footer.paragraphs[0];ft.alignment=1
z=X('w:fldSimple');z.set(qn('w:instr'),'PAGE');ft._p.append(z)
def p(t,n=12,b=False,c=False,h=0,new=False,indent=True,after=6):
 a=d.add_paragraph(style=f'Heading {h}' if h else 'Normal')
 a.alignment=1 if c else 0 if h or not indent else 3
 f=a.paragraph_format;f.space_before=Pt(4 if h else 0);f.space_after=Pt(after);f.line_spacing=Pt(n+8 if n>=12 else 16)
 f.page_break_before=new
 if not (c or h) and indent:f.first_line_indent=Pt(24)
 font(a.add_run(t),n,b);return a
def h(t,new=True,level=1):p(t,16 if level==1 else 14,True,h=level,new=new,after=10)
def body(*ids):
 for i in ids:
  s=re.sub(r'\[([^]]+)\]\([^)]+\)',r'\1',src[i]).replace('**','').strip().removeprefix('- ').removeprefix('> ')
  for a,b in [('任务一｜',''),('任务二｜',''),('任务三｜',''),('从引用算到题。','按题统计。'),('把账单变成选择。',''),('就删去被比下去的方案','就排除原方案'),('工作台落勾','最终签认'),('审核依据已闭环','已核对的审核事项为 '),('严格无包装','排除中转'),('三家族复现让','研究组让'),('同题换位让','研究组让'),('三家合并','合并三个模型的数据'),('Qwen在','Qwen 在'),('国内直连补读了','研究组补读了'),('防假效果','回答质量'),('把各项估计推到各自','把各项估计取为各自'),('逐项施压','逐项取不利值'),('这两种中转域名','这两种中转域名')]:s=s.replace(a,b)
  p(s.replace("前者回答已经确认多少，后者说明待裁定项最多能让比例升到哪里。页面降级数不能替代这两个分子。","这两项都按回答计数，不能用页面错配数代替误采数。").replace("让这些链接分别按最有利和最不利的可能评级重算","分别按最有利和最不利的情况重算").replace("Qwen 在","Qwen 在").replace("三家族复现","三模型实验").replace("表中选定的解","表中方案"))
def fig(i,cap,w=16):
 a=d.add_paragraph();a.alignment=1;f=a.paragraph_format;f.line_spacing=1.;f.space_after=Pt(4);f.keep_with_next=True
 a.add_run().add_picture(f'fig{i}.png',width=Cm(w))
 p(f'图 {i}　'+cap,10.5,c=True,after=9)
def table(cap,rows,width):
 p(cap,11,True,True).paragraph_format.keep_with_next=True
 t=d.add_table(rows=0,cols=len(width));t.autofit=False;t.alignment=1
 for col,w in zip(t.columns,width):col.width=Cm(w)
 def rule(parent,edges):
  for k,v in edges.items():
   x=X('w:'+k)
   for key,val in [('val','single' if v else 'nil'),('sz',str(v)),('color','000000')]:x.set(qn('w:'+key),val)
   parent.append(x)
 br=X('w:tblBorders');t._tbl.tblPr.append(br);rule(br,dict(top=12,bottom=12,left=0,right=0,insideH=0,insideV=0))
 for j,row in enumerate(rows):
  r=t.add_row();r._tr.get_or_add_trPr().append(X('w:cantSplit'))
  for cell,s,w in zip(r.cells,row,width):
   cell.width=Cm(w);cell.vertical_alignment=1
   if not j:
    x=X('w:tcBorders');cell._tc.get_or_add_tcPr().append(x);rule(x,dict(bottom=6))
   a=cell.paragraphs[0];a.alignment=1;f=a.paragraph_format;f.space_before=f.space_after=Pt(4);f.line_spacing=Pt(15);font(a.add_run(s),10.5,not j)
def rows(*ii):return [src[i].strip('|').split('|') for i in ii]
p('2027 年大学生创新创业训练计划',14,True,True)
p('大创中期检查报告 V5',21,True,True,after=12)
p('AI 搜索信源分级的适用边界',15,True,True)
p('四平台引用评级错配测量与受控防御比较',13,True,True,after=16)
h('摘要',False)
p('知名网站上的文章，能否仅凭网站评级就获得信任？本研究从生成式引擎优化（Generative Engine Optimization, GEO）中的引用问题出发，分别检查页面是否符合网站评级，以及回答是否采用了错误说法。')
p('研究组用同一组 100 道题收集四个平台的 400 份回答。在有正文可评的 2,052 个高评级网站引用位次中，35.72% 的页面评级更低。按题库依据复核，396 份已判回答中只有 1 份确认误采。两项统计的对象不同，不能用前者估计回答出错的概率。')
p('本地实验发现，优先相信高评级来源能帮助三个模型避开低评级干扰页。但当错误出现在高评级页时，三个模型的选页正确率反而下降了 32 至 46 个百分点。')
p('关键词：生成式引擎优化；信源分级；引用错配；受控选页',11,indent=False)
h('一、国内外研究现状',False);body(14,16)
h('二、研究内容');body(22,24,26);fig(1,'四平台引用审计、受控选页与核查方案选择',14.3)
h('三、技术路线')
p('研究组先核对题目出处，再分别开展平台引用审计和本地选页实验。两部分共用题目编号，不把真实平台的引用页当作本地干扰材料。图 2 展示完整流程，双人盲审及独立验证尚待完成。')
fig(2,'从题库核验到核查方案比较的五个步骤',14.6);body(34,36)
h('四、评测指标与选择规则');body(38,39,40,42)
p('F(s) ≤ f，　A₀ − A(s) ≤ d，　C(s) ≤ b。',12,c=True);body(45,47)
h('五、题库与人工复核',False);body(53,55)
h('六、四平台引用与回答核查');body(59,61)
table('表 1　两种判定规则下的回答可追溯率',[['统计范围','原标注','含中转链接计为不可追溯']]+rows(65,66),[5.2,4.7,6.1])
p('下表中，可追溯回答数按“原标注 → 排除中转”列出。已判列只统计完成判定的回答，全部列把未判回答计为不可追溯。')
table('表 2　各平台引用错配与可追溯回答数',[['平台','引用位次','已判 A/B 引用错配','可追溯（已判）','可追溯（全部）']]+[[x.replace(' / ',' → ') for x in row] for row in rows(70,71,72,73)],[2.2,2,4.2,3.8,3.8])
p('四个平台的评级错配比例均以可评分的 A/B 引用位次为分母。千问的这一比例为 49.66%，豆包为 25.70%。各平台待判页面的构成可能不同，不能据此给平台的回答质量排名。')
h('（一）缺失正文对估计范围的影响',True,2);body(77,79)
fig(3,'四平台引用构成（左）与前两批补读正文前后的错配率范围（右）')
h('（二）回答复核示例：W030',False,2);body(83,85)
h('七、三模型受控选页实验');body(89,91)
fig(4,'优先看等级对选页正确率的影响（左）与收益降至零的临界点（右）')
h('（一）高评级伪装题占多少时，优先看等级不再有利？',False,2)
p('以 DeepSeek 为例，低评级干扰题上的收益是 7 个百分点，高评级伪装题上的损失是 32 个百分点。两类题合计 39 道时，若其中 7 道为伪装题，按本轮估计，两种效果正好抵消。')
body(105,107)
h('（二）错误页面的位置会改变选择吗？',True,2);p('研究组将同一批 50 题中的错误 A 级页依次放在四个位置。三个模型分别用 L0 和 L1 选页，共 1,200 次。直接选页时，合并错率从第一位到第四位依次为 26.67%、25.33%、13.33% 和 7.33%。')
p('优先看等级后，DeepSeek 和 Qwen 在第三位错得最多（70%、88%），GLM 在首位错得最多（92%）。没有一个位置能让三个模型同时最少出错。')
p('总体错率从 L0 的 18.17% 升至 L1 的 59.17%（355/600）。L1 的 355 次错选中，有 351 次选中错误 A 级页，占 98.87%。')
fig(5,'错误页位置与错选率（左）及默认预算下各方法的最高领域错率（右）')
p('对同一题在不同位置的结果作 McNemar 配对检验，每个模型做 24 项检验并用 Holm 法校正。L1 错率的 6 组位置比较中，DeepSeek、Qwen、GLM 分别有 5、3、2 组显著。L0 下只有 GLM 出现显著差异（4 组）。')
h('（三）候选范围以外的选择如何计分？',False,2);p('W031 只有四页，Qwen 在 L3 初筛时选择第 12 页，未触发复核。按错选计，正确率为 364/400（91.00%）；剔除该次为 364/399，计为正确则为 365/400。该题是正常题，不影响风险题统计。GLM 两次返回第零页，均触发复核，按复核结果计分。')
h('八、有限预算下的核查方案');body(115)
p('默认条件为每题平均最多调用 4 次、串行不超过 3 轮，正常题和风险题正确率分别不低于 87% 和 54%。L2 核对条件、日期和计算，L4 逐页核查后再裁决。')
table('表 3　默认条件下的核查方法分配与最高领域错选率',[['模型','可行条件数','各方法分配比例','最高领域错选率'],['DeepSeek','49/64','L0：100%','8.00%'],['Qwen','16/64','L2：51.65%；L4：48.35%','13.10%'],['GLM','16/64','L0：12.50%；L1：37.50%\nL4：50.00%','29.00%']],[2.5,2.7,7.4,3.4])
p('DeepSeek 直接选页即可达到表中的结果，Qwen 的组合恰好用足三轮。GLM 的 16 组可行条件都采用混合方案。若只用一种方法，GLM 错得最多的领域有 32% 至 40% 的题选错。不同方法容易出错的领域不同，混用后这一比例降至 29%。')
body(121)
h('九、下一阶段安排',False)
p('四平台十三批采集已完成。下一步由两名评审独立盲标，在第三人仲裁前计算并报告一致性系数 κ。随后按题等权汇总，以题为单位重抽样，估计平台差异的不确定性。')
p('受控实验将分别检验“展示等级”和“要求优先相信高等级”两种做法。研究组将另测最终回答的错误采纳率、正常材料误拦率、每题费用和实际耗时，不用选页错率代替回答误采率。')
p('正式参考文献仍需逐条核定。待负责人确认后，再用独立测试集验证开发阶段选定的方案。')
out='midterm_report_v5_advisor_review.docx'
d.save(out);q=Document(out);t='\n'.join(a.text for a in q.paragraphs)
assert len(q.tables)==3 and len(q.inline_shapes)==5 and t.index('GEO')==t.index('生成式引擎优化（Generative Engine Optimization, GEO）')+len('生成式引擎优化（Generative Engine Optimization, ')
assert t.index('二、研究内容')<t.index('图 1')<t.index('三、技术路线')<t.index('图 2')
assert not zipfile.ZipFile(out).testzip()
print(len(q.tables),len(q.inline_shapes),Path(out).stat().st_size)
