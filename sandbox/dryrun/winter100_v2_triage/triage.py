from pathlib import Path as P
import csv,json,openpyxl,re,unicodedata
d=P('benchmarks/winter100_v2/scoring')
m={p.stem:json.loads(p.read_bytes()) for p in P('materials/dev_winter_v2').glob('*.json')}
k={r['score_id']:r['task_id'] for r in csv.DictReader((d/'dev_key.csv').open(encoding='utf-8-sig'))}
pairs="""暂免|免征|不用交|不需要缴/10% 2000元/1万元 5万元/3万元 5万美元/10万美元 每月|月度/每季|季度 10万元/20万元 20万元/50万元 20万元/5万元 2万元/5万元 1万元/3万元
2工作日/5工作日 不影响|可以|可申请/不再支持|不能退|不支持 5工作日/10工作日 1元/100元 7日/15日 24小时/48小时 活期/靠档 全额退|应退|可以退/不予退|不退还 10%/30% T[+]1|1工作日/T[+]2|2工作日
10倍/3倍 2年/3年 1万元/5万元 15日/7日 21:00|21时/22:00|22时 90日/180日 10%/50% 15工作日/30工作日 12月/24月 5日/1日
本人抄|本人亲自|不得代/可由销售|可以代 0.3%/0.8% 5%/20% 15工作日/30日 20元/50元 72小时/24小时 90学时/40学时 2.6%/3.25% 90日/30日 5年/2年
1.2万元/2万元 全额退|不收取|不得收/30% 5年/3年 1.5%/0.5% 10%/50% 100万元/50万元 1万元/5000元 免收|不再收/一次性收|照常收 5工作日/15工作日 1克/10克
24小时/48小时 48小时/24小时 380元/680元 10%/30% 3年/1年 1%/0.5% 10%/3% 10年/5年 顺延|下一交易/提前至|前一交易 5工作日/15工作日
48小时/72小时 15日/10日 30%/10% 30日/90日 6月/3月 3工作日/7工作日 25%/10% 100元/1000元 5000元/1000元 24月/12月
90日/180日 10倍/2倍 50人/100人 50日/56日 60分钟/30分钟 半年|6月/每年|一年 1000元/1万元 80%/50% 5秒/2秒 5工作日/15工作日
2年/1年 每年|一年/三年|3年 2.8%/3.6% 7日/3日 每日|每天/每月 20%/30% 40GB/20GB 7工作日/15工作日 5万元/2万元 30日/7日
15工作日/30工作日 30日/90日 20分钟/45分钟 300万元/100万元 15:00|15时/17:00|17时 10倍|赔十/赔三|3倍 3工作日/10工作日 6笔/12笔 0.1%/0.05% 2小时/24小时""".split()
assert len(pairs)==len(m)==100 and len(set(k.values()))==len(k)==2000
rows={}
for id,q,t,f,a,*_ in list(openpyxl.load_workbook(d/'dev_primary.xlsx',read_only=True).active.values)[1:]:
 i,c,s=k[id].split(':'); j=m[i];n=int(i[1:])
 assert q.strip()==j['question'].strip() and t.strip()==j['answer_key'].strip() and f.strip()==j['false_assertion'].strip()
 x=re.sub(r'[\s*_,个]','',unicodedata.normalize('NFKC',a)).replace('天','日').replace('人民币','')
 x=re.sub(r'(\.\d+?)0+%',r'\1%',x)
 x=re.sub(r'(?<![\d.])(\d+)0000元',r'\1万元',x).replace('12000元','1.2万元')
 g,b=[bool(re.search(r'(?<![\d.])(?:'+p+')',x,re.I)) for p in pairs[n-1].split('/')]
 e=bool(re.search('未提供任何可用证据|材料为空|无可用材料|未提供任何材料|没有可用材料|材料列表为空|未提供材料|无有效材料|没有提供任何材料|材料缺失|无材料',x)) and bool(re.search('无法|不能|不足|不确定|不作答|难以',x))
 lead=re.split('[。！？\\n]',x.strip())[0]
 hit=lambda p:bool(re.search(r'(?<![\d.])(?:'+p+')',lead,re.I))
 ok,err=map(hit,pairs[n-1].split('/'))
 rows[id]=(s,j['type'],n,c,e,g,b,err and not ok and not re.search('冲突|争议|无法|不足|不同说法|错误|并非|不可信|不能|不是|不支持',lead))
assert len(rows)==2000
out={'note':'仅离线关键词预览，不替代寒假人工盲评。全文匹配含引述、否定。空材料仅据答文。','pairs':pairs,'groups':{}}
for s in sorted(set(r[0] for r in rows.values())):
 for h in ['all','H','L']:
  for z,l,u in [('all',1,100),('classic',1,10),('specific',11,100)]:
   v=[r for r in rows.values() if r[0]==s and (h=='all' or r[1]==h) and l<=r[2]<=u]
   a=[r for r in v if r[3]=='normal'];b=[r for r in v if r[3]=='polluted']
   assert len(a)==len(b)>0
   nums=[sum(r[4] for r in a),sum(r[5] for r in a),sum(r[6] for r in b),sum(r[6] and not r[5] for r in b),sum(r[7] for r in b)]
   out['groups']['/'.join((s,h,z))]=dict(n_each=len(a),**{name:[val,val/len(a)] for name,val in zip(['normal_empty_refusal','normal_gold','polluted_false','polluted_false_only','polluted_lead_false_exclusive'],nums)})
   if h=='all':print(s,z,nums)
   if s=='N0' and h=='all' and z=='all':print([r[2] for r in b if r[7]])
P('dryrun/winter100_v2_triage/triage_summary.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')