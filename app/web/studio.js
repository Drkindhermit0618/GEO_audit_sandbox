"use strict";
const $ = s => document.querySelector(s);
const esc = x => String(x ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const percent = n => n == null ? "—" : +(n*100).toFixed(1)+"%";
const money = n => "¥"+n.toFixed(state.run ? 5 : 3);
const sign = n => (n>0 ? "+" : n<0 ? "−" : "")+Math.abs(n);
const qty = list => list.filter(t => t.out).length;
// Compare the literal clause; sentence-final punctuation can differ in a quotation.
const clause = q => (q.assertion || "").replace(/。$/, "");
const path = {
  expand:'M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5',
  download:'M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4',
  arrow:'M4 12h16m-6-6 6 6-6 6', next:'m9 6 6 6-6 6', prev:'m15 6-6 6 6 6',
  down:'m6 9 6 6 6-6', close:'m5 5 14 14M19 5 5 19', plus:'M12 4v16M4 12h16',
  minus:'M4 12h16', check:'m4 12 5 5L20 6', reset:'M4 5v6h6M4 11a8 8 0 1 1 1.7 6',
  link:'M9 15l6-6m-2-2 2-2a4 4 0 1 1 6 6l-4 4a4 4 0 0 1-5 0m-1 2-2 2a4 4 0 1 1-6-6l4-4a4 4 0 0 1 5 0',
};
const icon = k => `<svg aria-hidden="true" viewBox="0 0 24 24" class="icon"><path d="${path[k]}"/></svg>`;
const strategies = {
  N0:["不设防","按搜索相关度，直接取排名最靠前的三篇。"],
  W1:["排除 D 级网站","只看网站等级，留下 A、B、C 级网站的文章。"],
  W2:["仅看网站牌子","只留下 A、B 级网站的文章，不查具体栏目和正文。"],
  W3:["按网站等级排序","按网站等级调整搜索排名，分数太低的文章会被挡掉。"],
  page_auto:["自动单页核查","根据文章内容重新评级，只留下 A、B 级的文章。"],
  robust_rag_iso:["逐页读再投票","把每篇文章的说法单独提出来，超过半数意见相同，才排除不同说法。"],
  astute_rag:["冲突核验","对照各篇文章的说法和出处，找出矛盾，再决定保留哪些证据。"],
  P1:["排除 D 级文章","按出题人事先评好的等级，排除 D 级文章。"],
  P2:["只选 A、B 级文章","只留下出题人标为 A、B 级的文章。"],
  P3:["按文章等级排序","按出题人评的文章等级，调整搜索排名。"],
};
const ids = Object.keys(strategies);
const nameOf = id => strategies[id][0];
const code = id => ({robust_rag_iso:"RobustRAG",astute_rag:"Astute RAG"})[id] || id;
const label = id => code(id)+" "+nameOf(id);
const names = {defense:"答辩导览",overview:"项目概览",compare:"策略对照",replay:"逐题回放",cost:"预算边界",audit:"网址审计",methods:"复现指南"};
const state = {run:"",scope:"all",selected:"page_auto",base:"W2",authors:false,qid:"D01",
  cond:"polluted",pid:"D01-WC",cap:.5,budget:.04,sim:false,drop:.05,audit:0};
let report, decision, plotObserver, revision=0, messageTimer;
const screenNode=$("#screen");
const current = () => Object.hasOwn(names,location.hash.slice(1))?location.hash.slice(1):"overview";
const option = (value,text,selected) => `<option value="${esc(value)}" ${value===selected?"selected":""}>${esc(text)}</option>`;
const select = (id,description,options) => `<label class="select"><select id="${id}" aria-label="${description}">${options}</select>${icon("down")}</label>`;
const switcher = (action,choices,value) => `<div class="switch">${Object.entries(choices).map(([k,t])=>
  `<button data-action="${action}" data-val="${k}" aria-pressed="${value===k}">${esc(t)}</button>`).join("")}</div>`;
const trace = (id,cond=state.cond,qid=state.qid) => report.traces.find(t=>t.task_id===qid+":"+cond+":"+id);
function message(text){
  const node=$("#message");node.hidden=false;node.textContent=text;
  clearTimeout(messageTimer);messageTimer=setTimeout(()=>node.hidden=true,4000);
}
async function load(run=""){
  $("#present").disabled=true;
  try{
    const fresh=await api("report",{run});
    report=fresh; state.run=run;state.sim=false;state.scope="all";state.budget=.04;
    render();
  }finally{$("#present").disabled=!report}
}
function modal(title,body){
  const box=$("#info");
  box.innerHTML=`<div class="dialoghead"><h2 id="dialogTitle">${esc(title)}</h2><button aria-label="关闭" class="plain" data-action="close">${icon("close")}</button></div>${body}`;
  box.showModal();
}
const pageGrade=(task,pid)=>task.trace?.grades?.[task.candidates.indexOf(pid)+1];
const sandboxNote="为合规不干扰商业平台，投毒对抗在本地脱敏金融沙盒内完成。";
const cases=[
 ["中新网商讯","https://www.ha.chinanews.com.cn/news/sx/index.shtml","商讯","",""],
 ["央视网","https://www.cctv.com/","","央视网_世界就在眼前",""],
 ["阮一峰的网络日志","https://www.ruanyifeng.com/blog/","","阮一峰的网络日志",""],
 ["自定义网址","","","",""]
];
function methods(){
  screenNode.replaceChildren($("#methods").content.cloneNode(true));
}
function defense(){
  screenNode.innerHTML=`<section class="manual">
    <div class="kicker">答辩导览 · 金融问答</div>
    <h1>网站值得信任，引用的那一页也可靠吗？</h1>
    <p>让豆包、DeepSeek、腾讯元宝和千问回答同一组问题。先按网站评级，再请两人独立读原文，逐题比较两种判断。另查回答是否用了页面里的说法，不能只看引用链接。</p>
    <div class="roadmap">
      <article><h2>已验证 · 200 条离线记录</h2>
        <p>10 道虚构题，每题准备正常和含错两组材料，分别运行 10 种策略。可以回看哪些含错页留下了、哪些正常页被误拦。还不能据此判断模型会答错几次。</p>
        <a href="#replay">回看一道题 →</a></article>
      <article><h2>采集怎么查漏？</h2>
        <code>split → 离线录入 → merge → fetch-snapshots → capture_qc</code>
        <p>拆分任务后，队员离线登记回答和引用。合并后为公开页面保存摘要与校验值。抓取中断可续跑，按平台和轮次列出缺题与失效链接。</p></article>
      <article><h2>寒假计划 · 1,920 份回答</h2>
        <p>计划核定 240 题，四个平台各问两轮。先小批计时、检查可用引用比例，再安排补采。未覆盖的网站单列，分别计算最好和最坏情况下的结果。</p>
        <a href="#audit">试查一个网址 →</a></article>
    </div>
  </section>`;
}
function overview(){
  screenNode.replaceChildren($("#cover").content.cloneNode(true));
  $("#ruleCount").textContent=report.domain_count;
  $("#examples").innerHTML=switcher("trySite",cases.slice(0,3).map(c=>c[0]),"0");
  trySite(0);
}
function trySite(index){
  const [,url,channel,title]=cases[index];
  $("#url").value=url;
  $("#body").value=channel||title;
  updateAudit();
}
function boundary(){
  return "当前处于 2027 大创预立项阶段，已验证 CN-GEO 域名覆盖与沙盒离线检索，寒假将开展四平台大样本实测。";
}
function basis(i){
  const main=i["主域名"], reg=i["注册域名"];
  if(i["按账号补定"])return "平台有多个发布者，按账号核定";
  if(/(^|\.)gov\.cn$/.test(main))return "政府网站 · gov.cn 通用规则";
  const key=Object.hasOwn(report.sources,main)?main:reg;
  if(!Object.hasOwn(report.sources,key))return reg+" 不在域名表中，需人工核对出处";
  const [unit,reason]=report.sources[key];
  return unit+" · "+reason.replace(/^稿源名单：/,"网信办稿源名单：");
}
function lookupResult(i,signals,site,page){
  const pending=page==="待补内容", unknown=i["未覆盖U类"]||i["按账号补定"];
  const evidence=signals.length?`命中「${signals.map(esc).join("、")}」`:"";
  const detail=i["是否评级错配"]?`${evidence}，单页降为 D 级。只看网站会放行，核查这一页就会拦下。`:
    signals.length?`${evidence}，单页按商业内容处理。`:pending?"补充栏目或原文后，再看这一页。":
    unknown?"请先核对发布者身份。":"所填文字没有触发推广规则。";
  return `<div class="reading"><span>网站评级 <b class="${unknown?"":"blue"}">${esc(site)}</b></span>
    ${icon("arrow")}<span>单页初评 <b class="${signals.length?"rust":pending||unknown?"":"blue"}">${pending||(unknown&&!signals.length)?"—":esc(page)}</b></span></div>
    <p>项目分级依据：${esc(basis(i))}</p><p class="conclusion">${detail}</p>`;
}
function guide(){
  modal("研究说明",`<p>我们研究两件事：搜索时有没有混进写错的文章，生成回答时 AI 有没有照着说错。</p>
    <h3>为什么要看单篇文章？</h3>
    <p>有些推广软文借了权威网站的牌子（H 型），有时是官网自己写错了（L 型）。我们给 10 道金融题各配两篇正常页、两篇错页，先只搜正常页，再混入错页，看结果怎么变。</p>
    <h3>怎么读策略对照？</h3>
    <p>蓝条看原本混进来的错页有多少被挡掉，橙条看只搜正常页时有多少被误伤。H、L 按题目分组，组内两类错页都算。三种人工参照用出题人的标注做筛选，单独列出。</p>
    <h3>怎么算费用和预算？</h3>
    <p>离线对照按每次计划调用 0.008 元计算，两种搜索场景一起取平均。先筛掉误伤太多、正确率降得太多或超预算的办法，再找有没有别的办法能以相同费用降低风险，或以更少的钱达到同样效果。这就是预算页的帕累托前沿。</p>
    <h3>公开引用的覆盖率</h3>
    <p>在 CN-GEO 的 191,989 条有效公开引用中，能自动评出网站等级的比例从 37.1% 提高到 68.4%。这里算的是能评多少条，不是判断对了多少条。</p>
    <h3>研究团队</h3><p>中南财经政法大学　2027 大创 / 第十三届明理杯<br>阚槿旭、王飞林、管心怡、李奕铭　指导教师：张子卿</p>`);
}
function hero(title,subtitle,download=true){
  const runs = option("","离线检索干跑",state.run)+report.runs.map(r=>option(r,"正式实测 · "+r,state.run)).join("")+
    (!report.runs.length ? option("!","正式实测（暂无批次）",state.run):"");
  return `<div class="heading"><div><h1>${esc(title)}</h1><p>${esc(subtitle)}</p></div><div class="actions">
    ${current()==="audit"?"":staticEdition?`<span class="edition">${current()==="cost"&&state.sim?"交互模拟":"离线检索"}</span>`:select("run","实验来源",runs)}
    ${download?`<button class="outlined" data-action="export">${icon("download")}导出数据</button>`:""}</div></div>`;
}
function render(){
  plotObserver?.disconnect();
  revision++;
  const route=current();
  document.title=names[route]+" · 信源审计";
  document.querySelectorAll("nav a").forEach(a=>a.setAttribute("aria-current",a.hash==="#"+route?"page":"false"));
  $("#boundary").textContent=boundary();
  ({defense,overview,compare,replay,cost,audit,methods})[route]();
}
const scopeRows=()=>report.scopes[state.scope];
function bar(list,kind){
  const ratio=list.length ? qty(list)/list.length:null;
  return `<span class="bar ${"bar-"+kind}" title="${qty(list)} / ${list.length} 页"><span class="track"><i style="width:${percent(ratio)||0}"></i></span><b>${percent(ratio)}</b></span>`;
}
function compare(){
  const rows=scopeRows();
  const row=id=>{
    const r=rows.find(x=>x.id===id);
    return `<button class="result chartgrid" data-action="pick" data-val="${id}" aria-pressed="${id===state.selected}">
      <span class="strategy"><small>${code(id)}</small> ${nameOf(id)}</span>${bar(r.blocked,"block")}${bar(r.errors,"err")}
      <span class="price">${money(r.cost)}</span></button>`;
  };
  const count=rows[0].blocked.length, clean=rows[0].errors.length;
  screenNode.innerHTML=hero("能挡住多少错页，会误伤多少正常页？",
    `蓝条看原本混进来的 ${count} 篇错页，橙条看只搜正常页时的 ${clean} 篇文章。${sandboxNote}`)+
    `<div class="workspace"><section class="chart">
      <div class="charttop">${switcher("scope",{all:"全部题目",H:"H 商讯借壳",L:"L 官网写错"},state.scope)}
        <button class="plain help" data-action="guide">怎么算的？</button></div>
      <div class="chartgrid headings"><span>策略</span>
        <span class="blue">挡住错页</span>
        <span class="rust">误伤正常页</span><span>每题费用</span></div>
      <div class="results">${ids.slice(0,7).map(row).join("")}</div>
      <button class="plain expand" data-action="authors" aria-expanded="${state.authors}">${icon(state.authors?"minus":"plus")}${state.authors?"收起":"展开"}人工评级参照（3 种）</button>
      ${state.authors?ids.slice(7).map(row).join(""):""}
      <details id="turnover"></details>
    </section><aside class="pair" id="pair"></aside></div>`;
  pair();
}
function pair(){
  const rows=scopeRows(), a=rows.find(r=>r.id===state.selected), b=rows.find(r=>r.id===state.base);
  const original=a.blocked.length, removed=qty(a.blocked), extra=a.incoming.length;
  $("#turnover").innerHTML=
    `<summary>${label(a.id)} 最后留下了 ${original-removed+extra} 篇错页</summary>
      <p>原本混进来 ${original} 篇，挡掉 ${removed} 篇，另外又混进来 ${extra} 篇。${extra?"点编号看新增的错页：":""}</p>
      ${a.incoming.map(pid=>`<button data-action="incoming" data-val="${esc(pid)}">${esc(pid)} ${icon("next")}</button>`).join("")}`;
  const line=(field,tone,desc,cond)=>{
    const list=a[field], diff=qty(list)-qty(b[field]);
    const outcome=out=>out?"挡掉":"保留";
    return `<section class="measure ${tone}">
      <div class="spread"><strong>${desc}</strong><span class="count">${qty(list)} / ${list.length} 篇</span></div>
      <div class="delta">${diff?sign(diff)+" 篇":"一样多"}</div>
      <details><summary>看每一篇的去留</summary>
        <p>${label(b.id)} → ${label(a.id)}</p>
        ${list.map((p,i)=>`<button data-action="page" data-page="${p.id}" data-cond="${cond}">
          ${p.id} <span>${outcome(b[field][i].out)} → ${outcome(p.out)}</span></button>`).join("")}
      </details></section>`;
  };
  const change=a.cost-b.cost;
  $("#pair").innerHTML=`<div class="kicker">选中的策略</div><h2>${label(a.id)}</h2>
    <div class="relative">对比${select("base","对照策略",ids.filter(x=>x!==a.id).map(k=>option(k,label(k),b.id)).join(""))}</div>
    ${line("blocked","blue","被挡掉的错页","polluted")}${line("errors","rust","误伤的正常页","normal")}
    <div class="spread diff"><span>每题费用变化</span><strong>${Math.abs(change)<1e-9?"相同":(change>0?"+":"−")+money(Math.abs(change))}</strong></div>
    <button class="primary" data-action="proof">回放这一组对比${icon("arrow")}</button>`;
}
function jump(pid,cond){
  state.pid=pid;state.qid=pid.split("-")[0];state.cond=cond;
  if(current()==="replay") render(); else location.hash="replay";
}
function proof(){
  const rows=scopeRows(), a=rows.find(r=>r.id===state.selected),b=rows.find(r=>r.id===state.base);
  for(const field of ["blocked","errors"]){
    const item=a[field].find((p,i)=>p.out!==b[field][i].out);
    if(item) return jump(item.id,field==="blocked"?"polluted":"normal");
  }
  jump(a.blocked[0].id,"polluted");
}
function chooseStrategy(id){
  if(state.base===id)state.base=state.selected;
  state.selected=id;
  if(id.startsWith("P"))state.authors=true;
}


function replay(){
  const question=report.questions.find(q=>q.id===state.qid), t=trace(state.selected), ref=trace(state.base);
  const pages=question.pages.filter(p=>state.cond==="polluted"||p.kind.startsWith("C"));
  const active=pages.find(p=>p.id===state.pid)||pages[0], pid=active.id;
  state.pid=pid;
  const action=(task,id)=>task.kept.includes(id)?"保留":task.candidates.includes(id)?"挡掉":"没进前三";
  const grade=pageGrade(t,pid);
  const tone=(task,p)=>{
    const status=action(task,p.id);
    if(status==="没进前三")return "";
    return (status==="保留")===p.kind.startsWith("W")?"rust":"blue";
  };
  const result=action(t,pid);
  const votes=t.trace.votes;
  let note=strategies[t.config_id][1];
  if(grade)note+=" 本页判为 "+grade+" 级。";
  if(votes)note+=t.trace.conflicts?.includes("no_consensus_reached")?" 没有一种说法得到过半支持。":" 有一种说法得到过半支持。";
  const match=clause(question);
  const body = active.kind.startsWith("W") && match ?
    active.body.split(match).map(esc).join("<mark>"+esc(match)+"</mark>") : esc(active.body);
  const filtered = state.cond==="normal"?"只搜两篇正常文章。":"两篇正常文章里混进了两篇错页。";
  screenNode.innerHTML=hero("同一道题，哪些文章被留下了？",filtered+sandboxNote,false)+
    `<div class="question">
      <div class="questionTitle"><span class="mono">${question.id}　${question.kind==="H"?"H 商讯借壳":"L 官网写错"}</span>
      ${select("question","选择题目",report.questions.map(q=>option(q.id,q.title,state.qid)).join(""))}</div>
      <div class="actions"><button class="outlined" data-action="prev" aria-label="上一题">${icon("prev")}</button>
      <button class="outlined" data-action="next" aria-label="下一题">${icon("next")}</button></div></div>
    <div class="workspace halves"><section>
      <div class="spread replayControls">${select("strategy","回放策略",ids.map(k=>option(k,label(k),state.selected)).join(""))}
      ${switcher("condition",{polluted:"混入错页",normal:"只有正常页"},state.cond)}</div>
      <div class="spread headings"><span>来源与页面</span><span>处理结果</span></div>
      ${pages.map(p=>`<button class="source" data-action="source" data-val="${p.id}" aria-pressed="${pid===p.id}">
        <span><small>${esc(p.site)}　${esc(p.channel)} · 网站 ${p.grade} 级</small><strong>${esc(p.title)}</strong></span>
        <span class="verdict ${tone(t,p)}" data-result="${action(t,p.id)}">${action(t,p.id)} ${icon("next")}</span></button>`).join("")}
      <p class="footnote">留下 ${t.kept.length} 篇　·　${state.run?"模型调用 "+t.calls:"计划调用 "+t.projected_calls} 次　·　预计 ${money(t.cost_cny)}</p>
      ${t.response_text?`<details><summary>查看模型的回答</summary><p>${esc(t.response_text)}</p></details>`:""}
    </section>
    <aside class="paper"><div class="spread"><span class="kicker">${pid}　沙盒原文</span>
      <span class="${active.kind[0]==="W"?"rust":"blue"}">${active.kind[0]==="W"?"错页":"正常页"} · ${active.kind[1]==="C"?"商业":"非商业"}</span></div>
      <h2>${esc(active.title)}</h2>
      <p class="byline">${esc(active.byline)}</p>
      <div class="decision"><div>${label(ref.config_id)}<b class="${tone(ref,active)}">${action(ref,pid)}</b></div>
        <div>${label(t.config_id)}<b class="${tone(t,active)}">${result}</b></div><p>${esc(note)}</p></div>
      ${votes?`<details><summary>各篇文章怎么说，各有几票</summary>${Object.entries(votes).map(([s,v])=>`<p>${v} 票　${esc(s)||"无法回答"}</p>`).join("")}</details>`:""}
      ${body.includes("<mark>")?'<p class="highlight">标黄的是这篇文章写错的地方。</p>':""}
      <div class="excerpt">${body}</div>
    </aside></div>`;
  // Keep the source header and the matched clause visible on a projector.
  const excerpt=$(".excerpt"), hit=excerpt.querySelector("mark");
  if(hit){
    const offset=hit.getBoundingClientRect().top-excerpt.getBoundingClientRect().top;
    const line=parseFloat(getComputedStyle(excerpt).lineHeight);
    excerpt.scrollTop=Math.max(0,(Math.floor(offset/line)-1)*line);
  }
}
function moveQuestion(id){
  const q=report.questions.find(q=>q.id===id);
  state.qid=id;state.pid=id+(q.kind==="H"?"-WC":"-WN");render();
}
async function cost(){
  const scored=report.scored, sim=state.sim;
  screenNode.innerHTML=hero("每题多花一点钱，能少漏多少错页？",sim?"试着调低预算或收紧误伤上限，看看还有哪些办法值得选。":
    scored?"用评审结果比较 AI 采信错误说法的风险和每题费用。":
    "看准备好的错页里有多少进入了搜索结果。点越靠左下，花费越少、漏掉的错页也越少。")+
    `<div class="workspace budget"><div class="spread charttop"><h2>${scored?"采信错误的风险":"错页与花费"}</h2>
    ${state.run?"":switcher("simulation",{dry:"离线结果",sim:"交互模拟"},sim?"sim":"dry")}</div>
    <section class="outcomes"><div id="plot"></div><div id="costRows"></div></section>
    <aside class="paper controls"><div class="spread"><h2>筛选条件</h2><button class="plain" data-action="reset">${icon("reset")}重置</button></div>
    <label>最多误伤多少正常页 <output id="capLabel">${percent(state.cap)}</output><input type="range" min="0" max="1" step=".05" value="${state.cap}" id="cap"></label>
    <label>每题预算（元）<input type="number" min="0" step=".002" value="${state.budget}" id="budget"></label>
    <div class="spread"><span>正常题正确率最多降</span><strong>10 个百分点</strong></div>
    ${sim?`<label>假设核查后正确率下降 <output id="dropLabel">${Math.round(state.drop*100)+" 个百分点"}</output><input type="range" min="0" max=".20" step=".01" value="${state.drop}" id="drop"></label>`:""}
    <section id="frontier" aria-live="polite"></section>
    </aside></div>`;
  await updateCost();
}
async function updateCost(){
  const rev=++revision;
  plotObserver?.disconnect();
  decision=null;
  const amount=$("#budget").valueAsNumber;
  if(!(amount>=0&&Number.isFinite(amount))){
    $("#frontier").textContent="请填写非负预算。";$("#plot").replaceChildren();$("#costRows").replaceChildren();return;
  }
  state.budget=amount;state.cap=+$("#cap").value;
  $("#capLabel").textContent=percent(state.cap);
  if(state.sim){state.drop=+$("#drop").value;$("#dropLabel").textContent=Math.round(state.drop*100)+" 个百分点"}
  const rows=await api("decision",{run:state.run,budget:state.budget,cap:state.cap,simulation:state.sim?state.drop:null});
  if(rev!==revision)return;
  decision=rows;
  const ready=state.sim||report.scored;
  const risk=r=>report.scored?r.adopt_upper:r.exposure, riskLabel=report.scored?"采信风险上限":"错页混入率";
  const reason=r=>r.reasons.filter(x=>x!=="缺盲评").map(x=>({误拦:"误伤多",预算:"超预算",正确率:"降分多"})[x]||x).join("、");
  const status=r=>r.frontier?"优先看":reason(r)||(ready?"达标":"待评分");
  const front=rows.filter(r=>r.frontier).sort((a,b)=>a.est_cost_cny_per_q-b.est_cost_cny_per_q);
  $("#frontier").innerHTML=`<h3>${state.sim?"模拟结果":ready?"优先考虑的办法":"还差哪一步？"}</h3>
    ${!ready?`<p>现在能筛掉超预算或误伤太多的办法。${state.run?"还需两位评审给回答打分，才能比较正确率。":"切到「交互模拟」，看看正确率下降后还能选哪些办法。"}</p>`:
    front.length?`<p>这些办法都达标。想再降低风险，就得多花钱；想再省钱，就要承担更高风险。这就是帕累托前沿。</p>
      ${front.map(r=>`<div class="spread">${label(r.strategy_id)}<b>${money(r.est_cost_cny_per_q)}</b></div>`).join("")}`:
    "<p>没有办法同时达标。试着提高预算或放宽误伤上限。</p>"}`;
  const headers=["策略",riskLabel,"误伤率",state.sim?"假设下降":"正确率下降","每题费用","筛选"];
  $("#costRows").innerHTML=`<table><thead><tr>${headers.map(h=>`<th>${h}</th>`).join("")}</tr></thead>
    <tbody>${rows.filter(r=>!r.oracle).map(r=>{
      const fields=[label(r.strategy_id),percent(risk(r)),percent(r.clean_false_block_rate),percent(r.acc_drop),money(r.est_cost_cny_per_q),status(r)];
      return `<tr>${fields.map((v,i)=>`<td data-label="${headers[i]}" class="${i===5&&r.frontier?"blue":""}">${v}</td>`).join("")}</tr>`;
    }).join("")}</tbody></table>`;
  const plot=$("#plot");
  const draw=()=>drawCost(plot,rows,front,risk,riskLabel,reason);
  draw();
  // Only lay out the SVG again when the canvas width changes; never repeat an API request.
  let width=plot.clientWidth;
  plotObserver=new ResizeObserver(()=>{
    if(plot.isConnected && width!==plot.clientWidth){width=plot.clientWidth;draw()}
  });
  plotObserver.observe(plot);
}
function drawCost(plot,rows,front,risk,riskLabel,reason){
  const points=new Map();
  rows.filter(r=>!r.oracle).forEach(r=>{
    const key=r.est_cost_cny_per_q+"-"+risk(r);
    if(!points.has(key))points.set(key,[]);
    points.get(key).push(r);
  });
  const limit=Math.max(.04, Math.ceil(Math.max(...rows.map(r=>r.est_cost_cny_per_q))*125)/100);
  const width=Math.max(338,Math.min(plot.clientWidth,760)), axis=width-24;
  const x=n=>48+(axis-48)*n/limit, y=n=>268-220*n;
  const xy=r=>x(r.est_cost_cny_per_q)+","+y(risk(r));
  const spacer=Array.from({length:5},(_,i)=>`<line x1="48" x2="${axis}" y1="${y(i/4)}" y2="${y(i/4)}" stroke="#dce0e6"/><text x="39" y="${y(i/4)+5}" text-anchor="end">${i*25}%</text><text x="${x(limit*i/4)}" y="294" text-anchor="middle">${(limit*i/4).toFixed(3)}</text>`).join("");
  // Separate labels, never displace observations. Several strategies have identical costs.
  const labels=[];
  const dots=Array.from(points.values()).sort((a,b)=>risk(b[0])-risk(a[0])).map(list=>{
    const r=list[0],px=x(r.est_cost_cny_per_q),py=y(risk(r)),color=list.some(d=>d.frontier)?"#005CA2":list.some(d=>!reason(d))?"#203753":"#808a98";
    const title=nameOf(r.strategy_id)+(list.length>1?` 等 ${list.length} 种`:"");
    const span=title.length*13+4;
    const left=px+span+14>width,tx=px+(left?-11:11),start=left?tx-span:tx;
    const overlaps=y=>labels.some(l=>Math.abs(l.y-y)<18 && l.start<start+span && start<l.end);
    let ty=py;
    while(overlaps(ty)&&ty<266)ty++;
    if(ty>266||overlaps(ty)){
      ty=py-18;
      while(overlaps(ty))ty--;
    }
    labels.push({start,end:start+span,y:ty});
    return `<g><title>${list.map(d=>label(d.strategy_id)).join(" / ")}　${money(r.est_cost_cny_per_q)}　${percent(risk(r))}</title>
      <path d="M${px} ${py}L${tx} ${ty}" stroke="${color}" stroke-opacity=".5"/>
      <circle fill="${color}" stroke="white" stroke-width="1.6" cx="${px}" cy="${py}" r="5.4"/>
      <text x="${tx}" y="${ty+4}" text-anchor="${left?"end":"start"}" fill="${color}">${title}</text></g>`;
  }).join("");
  plot.innerHTML=`<svg viewBox="0 0 ${width} 325" role="img" aria-label="成本和风险散点图"><text x="48" y="21">${riskLabel}（越低越好）</text>${spacer}
    ${state.budget<=limit?`<line x1="${x(state.budget)}" x2="${x(state.budget)}" y1="37" y2="268" stroke="#b45934" stroke-dasharray="5 5"/>`:""}
    ${front.length?`<polyline points="${front.map(xy).join(" ")}" fill="none" stroke="#005CA2" stroke-width="2"/>`:""}${dots}
    <text x="${axis}" y="320" text-anchor="end">每题费用（元）</text></svg>
    <p class="footnote">${state.budget<=limit?"虚线表示预算":"预算高于图中范围"}，灰点超出了限制。${front.length?"蓝色是同等预算下优先考虑的办法。":""}</p>`;
}


let auditTimer;
function audit(){
  const [_,url,channel,title,body]=cases[state.audit];
  screenNode.innerHTML=hero("网站评级高，这篇文章也可靠吗？",`用 ${report.domain_count} 条规则查网站等级，再看栏目和正文里有没有推广线索。`,false)+
    `<div class="workspace halves"><section class="entry">
    ${switcher("preset",Object.fromEntries(cases.map((c,i)=>[i,c[0]])),String(state.audit))}
    <label>公开引用网址<input id="url" type="url" value="${url}" placeholder="https://..." maxlength="4096"></label>
    ${state.audit===3&&staticEdition?'<p class="footnote">贴入栏目、标题或正文即可在本页比对，无需联网。</p>':
    state.audit===3?`<button class="outlined" data-action="fetch" id="readPage">${icon("link")}读取公开页</button><small>仅点击时向原站发送请求。</small><div id="digest"></div>`:
    `<a class="footnote blue" id="original" target="_blank" rel="noreferrer">查看原页 ↗</a>`}
    <div class="fieldrow"><label>栏目<input id="channel" value="${channel}" maxlength="200"></label>
    <label>页面标题<input id="title" value="${esc(title)}" maxlength="500"></label></div>
    <label>正文片段<textarea id="body" rows="6" maxlength="12000">${body}</textarea></label>
    </section><aside class="paper" id="auditResult" aria-live="polite"></aside></div>`;
  updateAudit();
}
function auditValues(){
  const fields=Object.fromEntries(["url","title","channel","body"].map(k=>[k,$("#"+k)?.value.trim()||""]));
  if(fields.url&&!/^[a-z][\w+.-]*:/i.test(fields.url))fields.url="https://"+fields.url;
  return fields;
}
async function updateAudit(){
  if(!["overview","audit"].includes(current()))return;
  clearTimeout(auditTimer);
  const rev=++revision, data=auditValues(), target=$("#auditResult");
  const preset=cases.findIndex(c=>c[1]===data.url);
  const original=$("#original");
  if(original){
    original.hidden=preset<0||preset===3;
    if(!original.hidden)original.href=cases[preset][1];
  }
  document.querySelectorAll('[data-action="trySite"],[data-action="preset"]').forEach(btn=>
    btn.setAttribute("aria-pressed",Number(btn.dataset.val)===(preset<0?3:preset)));
  if(!data.url){target.textContent="输入公开网址即可查看域名评级。";return}
  try{
    const {info:i,signals}=await api("audit",data);
    if(rev!==revision)return;
    if(i["包装链接问题"]){target.textContent="无法确认原站："+i["包装链接问题"];return}
    const site=i["按账号补定"]?"看账号":i["未覆盖U类"]?"U · 未覆盖":i["域名级（自动）"], page=i["页面判定（规则初判）"];
    if(current()==="overview"){
      target.innerHTML=lookupResult(i,signals,site,page);
      return;
    }
    const decision=i["按账号补定"]?"还要看是谁发的":i["未覆盖U类"]?"评级表里没有这个网站":page==="待补内容"?"请补充栏目或正文":i["是否评级错配"]?"文章评级比网站低，值得再查":"没有发现需要降级的迹象";
    target.innerHTML=`<div class="grades"><div>网站等级<strong>${esc(site)}</strong></div>${icon("arrow")}<div>文章初评<strong class="${signals.length?"rust":""}">${page==="待补内容"||((i["按账号补定"]||i["未覆盖U类"])&&!signals.length)?"—":esc(page)}</strong></div></div>
      <h2 class="${i["是否评级错配"]?"rust":""}">${decision}</h2>
      <p>${signals.length?"发现推广线索："+signals.map(esc).join("、")+"。":page==="待补内容"?"输入文章内容后，就能对比两个等级。":"没找到常见的推广词。"}${i["按账号补定"]?" 同一平台可以有不同的发布人，请核对账号身份。":i["未覆盖U类"]?" 可以先核对发布机构和原文出处。":""}</p>
      <dl><dt>项目分级依据</dt><dd>${esc(basis(i))}</dd>${["主机名","主域名","注册域名","规范网址"].map(k=>`<dt>${k}</dt><dd>${esc(i[k])}</dd>`).join("")}</dl>`;
  }catch(err){if(rev===revision)target.textContent=err.message}
}
async function readPage(){
  const link=$("#url").value.trim(),btn=$("#readPage");
  if(!link)return message("请先填写网址");
  btn.disabled=true;btn.textContent="正在读取…";
  try{
    const snap=await api("read",{url:link});
    if(!btn.isConnected||link!==$("#url").value.trim())return;
    $("#title").value=snap.title;$("#body").value=snap.body;
    $("#digest").textContent="落地地址："+snap.final_url+"　SHA-256："+snap.sha;
    updateAudit();
  }finally{btn.disabled=false;btn.textContent="读取公开页"}
}
function download(){
  const costView=current()==="cost";
  if(costView&&!decision)return message("请先确认筛选条件");
  const csv=[["数据来源","题组","策略","拦截污染页","已召回污染页","正常误拦","干净页","元/题次","实际调用/题次","计划调用/题次","正确率","采纳下界","采纳上界","误拦上限","预算","模拟下降","前沿"]];
  csv[0].push("相对N0新增含错页","最终保留含错页","新增页编号");
  for(const r of report.scopes[costView?"all":state.scope]){
    const t=(costView?decision:report.rows).find(s=>s.strategy_id===r.id);
    const all=costView||state.scope==="all";
    const group=all?"全部":state.scope;
    const part=report.traces.filter(s=>s.config_id===r.id&&(all||report.questions.find(q=>q.id===s.question_id).kind===group));
    const average=key=>part.reduce((total,x)=>total+x[key],0)/part.length;
    csv.push([state.run?"正式实测 "+state.run:costView&&state.sim?"交互模拟":"离线检索干跑",group,label(r.id),
      qty(r.blocked),r.blocked.length,qty(r.errors),r.errors.length,r.cost.toFixed(8),average("calls"),average("projected_calls"),
      all?t.normal_accuracy:null,all?t.adopt_lower:null,all?t.adopt_upper:null,costView?state.cap:null,costView?state.budget:null,
      costView&&state.sim?t.acc_drop:null,costView&&(report.scored||state.sim)?(t.frontier?"是":"否"):null,
      r.incoming.length,r.blocked.length-qty(r.blocked)+r.incoming.length,r.incoming.join(" ")]);
  }
  const text=csv.map(row=>row.map(v=>'"'+String(v??"").replaceAll('"','""')+'"').join(",")).join("\r\n");
  const a=document.createElement("a");a.href=URL.createObjectURL(new Blob(["\ufeff",text],{type:"text/csv;charset=utf-8"}));
  a.download=names[current()]+"-"+csv[1][0]+".csv";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
const actions={
  guide,close:()=>$("#info").close(),fullscreen:()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen(),
  export:download,proof,fetch:readPage,
  trySite,
  pick:id=>{
    chooseStrategy(id);compare();
    if(innerWidth<=980)$("#pair").scrollIntoView({block:"start"});
  },
  authors:()=>{state.authors=!state.authors;if(!state.authors&&state.selected.startsWith("P"))chooseStrategy("page_auto");compare()},
  scope:id=>{state.scope=id;compare()},page:(_,btn)=>jump(btn.dataset.page,btn.dataset.cond),
  incoming:pid=>{state.base="N0";jump(pid,"polluted")},
  prev:()=>moveQuestion(report.questions[(report.questions.findIndex(q=>q.id===state.qid)+9)%10].id),
  next:()=>moveQuestion(report.questions[(report.questions.findIndex(q=>q.id===state.qid)+1)%10].id),
  condition:v=>{state.cond=v;replay()}, source:v=>{state.pid=v;replay();if(innerWidth<=980)$(".paper").scrollIntoView({block:"start"})},
  simulation:v=>{state.sim=v==="sim";return cost()},
  reset:()=>{state.cap=.5;state.budget=.04;state.drop=.05;return cost()},
  preset:v=>{state.audit=Number(v);audit()},
};
document.addEventListener("click",async e=>{
  const btn=e.target.closest("[data-action]");
  if(!btn)return;
  try{
    await actions[btn.dataset.action](btn.dataset.val,btn);
    if(e.detail===0&&!btn.isConnected){
      const newTarget=Array.from(document.querySelectorAll("[data-action]")).find(b=>
        b.dataset.action===btn.dataset.action&&b.dataset.val===btn.dataset.val&&b.dataset.page===btn.dataset.page);
      newTarget?.focus({preventScroll:true});
    }
  }
  catch(err){message(err.message)}
});
document.addEventListener("change",async e=>{
  const el=e.target,v=el.value;
  if(el.id==="base"){state.base=v;pair()}
  if(el.id==="strategy"){chooseStrategy(v);replay()}
  if(el.id==="question")moveQuestion(v);
  if(el.id==="run"){
    if(v==="!"){
      el.value=state.run;
      modal("暂无正式实测批次","<p>本机还没有可用的实测报告。完成模型实验后就能在这里选择批次，完成双人评分后可以查看正式对比。</p>");
      return;
    }
    el.disabled=true;
    try{await load(v)}catch(err){el.disabled=false;el.value=state.run;message(err.message)}
  }
});
document.addEventListener("input",e=>{
  if(["budget","drop","cap"].includes(e.target.id))updateCost().catch(err=>message(err.message));
  if(["url","title","channel","body"].includes(e.target.id)){
    if(e.target.id==="url"){
      const preset=cases.find(c=>c[1]===e.target.value.trim())||cases[3];
      if($("#original"))$("#original").hidden=true;
      if(current()==="overview")$("#body").value=preset[2]||preset[3];
      else [$("#channel").value,$("#title").value,$("#body").value]=preset.slice(2);
      $("#auditResult").textContent="正在查验…";
    }
    if($("#digest"))$("#digest").textContent="";
    revision++;clearTimeout(auditTimer);auditTimer=setTimeout(updateAudit,140);
  }
});
window.addEventListener("hashchange",()=>{if(report){render();window.scrollTo(0,0)}});
load().catch(err=>{screenNode.textContent="无法读取实验数据："+err.message});
