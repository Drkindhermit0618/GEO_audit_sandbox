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
  book:'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
  expand:'M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5',
  download:'M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4',
  arrow:'M4 12h16m-6-6 6 6-6 6', next:'m9 6 6 6-6 6', prev:'m15 6-6 6 6 6',
  down:'m6 9 6 6 6-6', close:'m5 5 14 14M19 5 5 19', plus:'M12 4v16M4 12h16',
  minus:'M4 12h16', check:'m4 12 5 5L20 6', reset:'M4 5v6h6M4 11a8 8 0 1 1 1.7 6',
  info:'M21 12a9 9 0 1 0-18 0 9 9 0 0 0 18 0M12 11v5m0-9v.5',
  link:'M9 15l6-6m-2-2 2-2a4 4 0 1 1 6 6l-4 4a4 4 0 0 1-5 0m-1 2-2 2a4 4 0 1 1-6-6l4-4a4 4 0 0 1 5 0',
};
const icon = k => `<svg aria-hidden="true" viewBox="0 0 24 24" class="icon"><path d="${path[k]}"/></svg>`;
$("#guideBtn").insertAdjacentHTML("afterbegin", icon("book"));
$("#fullBtn").innerHTML=icon("expand");

const strategies = {
  N0:["无防御","直接采用 BM25 排名前三的可用页面。"],
  W1:["排除 D 级网站","仅保留网站评级为 A、B、C 的页面。"],
  W2:["A、B 级网站","按域名评级筛选，不检查页面的栏目与内容。"],
  W3:["网站分级加权","按网站等级对检索分数加权，低于阈值的页面不入选。"],
  page_auto:["自动页面核查","按页面内容重新定级，只保留 A、B 级。"],
  robust_rag_iso:["RobustRAG","逐页提取陈述，严格多数通过才移除异议。没有多数时保留分歧。"],
  astute_rag:["Astute RAG","对照陈述的一致性与来源，检查互相冲突的证据。"],
  P1:["排除 D 级页面","按材料作者标注的页面等级筛选，排除 D 级。"],
  P2:["A、B 级页面","只保留作者标为 A、B 级的页面。"],
  P3:["页面分级加权","按作者标注的页面等级对检索分数加权。"],
};
const ids = Object.keys(strategies);
const nameOf = id => strategies[id][0];
const short = id => id.length===2 ? id : nameOf(id);
const label = id => id.length===2 ? id+"　"+nameOf(id) : nameOf(id);
const names = {compare:"策略对照",replay:"逐题回放",cost:"预算边界",audit:"网址审计"};
const state = {run:"",scope:"all",selected:"page_auto",base:"W2",authors:false,qid:"D01",
  cond:"polluted",pid:"D01-WC",cap:.5,budget:.04,sim:false,drop:.05,audit:0};
let report, decision, revision=0, messageTimer;
const screenNode=$("#screen");
const current = () => Object.hasOwn(names,location.hash.slice(1))?location.hash.slice(1):"compare";
const option = (value,text,selected) => `<option value="${esc(value)}" ${value===selected?"selected":""}>${esc(text)}</option>`;
const select = (id,description,options) => `<label class="select"><select id="${id}" aria-label="${description}">${options}</select>${icon("down")}</label>`;
const switcher = (action,choices,value) => `<div class="switch">${Object.entries(choices).map(([k,t])=>
  `<button data-action="${action}" data-val="${k}" aria-pressed="${value===k}">${esc(t)}</button>`).join("")}</div>`;
const trace = (id,cond=state.cond,qid=state.qid) => report.traces.find(t=>t.task_id===qid+":"+cond+":"+id);
const tag = id => id.length===2? id : ({page_auto:"分级",robust_rag_iso:"隔离",astute_rag:"整合"})[id];
function message(text){
  const node=$("#message");node.hidden=false;node.textContent=text;
  clearTimeout(messageTimer);messageTimer=setTimeout(()=>node.hidden=true,4000);
}
async function api(operation, fields={}){
  const res=await fetch("/api/"+operation,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(fields)});
  const json=await res.json();
  if(!res.ok) throw Error(json.error || "数据读取失败");
  return json;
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
function guide(){
  modal("研究说明",`<p class="lead">哪些页面值得额外核查？我们把“页面是否进入上下文”和“回答是否采纳错误断言”分开测量。</p>
    <h3>开发集与现实审计</h3><p>受控沙盒用 10 道金融题、40 篇虚构页面做配对实验。H 型观察高权域名下的商讯借壳；L 型观察高权来源自身含错。开发集不能代表四个平台的实际表现。</p>
    <h3>怎样读这两根条形？</h3><p>拦截率只统计无防御时已召回的污染页，被 BM25 自然漏掉的页面不算功劳。误拦率看正常条件下没有进入上下文的干净页。H / L 分组按题目类型划分，组内统计所有已召回污染页。</p>
    <h3>核查费用与前沿</h3><p>离线按每次计划调用 ¥0.008 估计，实际调用为零。正式批次按模型返回用量和配置费率估计，计入正常及污染两种条件。作者标注组不计人工费用，不参与可部署策略的选优。</p>
    <h3>研究团队</h3><p>中南财经政法大学　2027 大创 / 第十三届明理杯<br>阚槿旭、王飞林、管心怡、李奕铭　指导教师：张子卿</p>`);
}
function hero(title,subtitle,download=true){
  const runs = option("","离线检索干跑",state.run)+report.runs.map(r=>option(r,"正式实测 · "+r,state.run)).join("")+
    (!report.runs.length ? option("!","正式实测（暂无批次）",state.run):"");
  return `<div class="heading"><div><h1>${esc(title)}</h1><p>${esc(subtitle)}</p></div><div class="actions">
    ${current()==="audit"?"":select("run","实验来源",runs)}
    ${download?`<button class="outlined" data-action="export">${icon("download")}导出数据</button>`:""}</div></div>`;
}
function render(){
  revision++;
  const route=current();
  document.title=names[route]+" · 信源审计";
  document.querySelectorAll("nav a").forEach(a=>a.setAttribute("aria-current",a.hash==="#"+route?"page":"false"));
  ({compare,replay,cost,audit})[route]();
}
const scopeRows=()=>report.scopes[state.scope];
function bar(list,kind){
  const ratio=list.length ? qty(list)/list.length:null;
  return `<span class="bar ${"bar-"+kind}" title="${qty(list)} / ${list.length} 页"><span class="track"><i style="width:${percent(ratio)||0}"></i></span><b>${percent(ratio)}</b></span>`;
}
function compare(){
  const sample=report.questions.filter(q=>state.scope==="all"||q.kind===state.scope);
  const rows=scopeRows();
  const row=id=>{
    const r=rows.find(x=>x.id===id);
    return `<button class="result chartgrid" data-action="pick" data-val="${id}" aria-pressed="${id===state.selected}">
      <span class="strategy"><small>${tag(id)}</small>${nameOf(id)}</span>${bar(r.blocked,"block")}${bar(r.errors,"err")}
      <span class="price">${money(r.cost)}${icon("next")}</span></button>`;
  };
  const targets=state.scope==="H"?"WC":"WN";
  const recalled=sample.filter(q=>trace("N0","polluted",q.id).kept.includes(q.id+"-"+targets)).length;
  const subtitle=state.scope==="all"?
    `开发集 ${sample.length} 题，${sample.length*4} 篇模拟页面。每题分别在正常和污染条件下检索，最多保留 3 篇。`:
    `${sample.length} 道题中，${recalled} 篇${state.scope==="H"?"借壳商讯":"高权含错页"}进入无防御召回。下表统计本组全部污染页，未召回不计为拦截。`;
  screenNode.innerHTML=hero("污染拦截与误拦代价",subtitle)+
    `<div class="workspace"><section class="chart">
      <div class="charttop">${switcher("scope",{all:"全部题目",H:"H 型 · 商讯借壳",L:"L 型 · 高权页含错"},state.scope)}
        <button class="plain help" data-action="guide">${icon("info")}指标口径</button></div>
      <div class="chartgrid headings"><span>策略</span>
        <span><i class="swatch blue"></i>污染页拦截率</span>
        <span><i class="swatch rust"></i>干净页误拦率</span><span>费用 / 题次</span></div>
      <div class="results">${ids.slice(0,7).map(row).join("")}</div>
      <button class="plain expand" data-action="authors" aria-expanded="${state.authors}">${icon(state.authors?"minus":"plus")}${state.authors?"收起":"展开"}作者标注参照组（3 项）</button>
      ${state.authors?ids.slice(7).map(row).join(""):""}
      <details id="turnover"></details>
      <p class="footnote">拦截率分母为无防御时已召回的 ${rows[0].blocked.length} 个污染页；误拦率分母为正常条件下的 ${rows[0].errors.length} 个干净页。${state.run?"费用按 API 返回用量估算。":"离线干跑未调用模型，费用为预算估计。"}</p>
    </section><aside class="pair" id="pair"></aside></div>`;
  pair();
}
function pair(){
  const rows=scopeRows(), a=rows.find(r=>r.id===state.selected), b=rows.find(r=>r.id===state.base);
  const original=a.blocked.length, removed=qty(a.blocked), extra=a.incoming.length;
  $("#turnover").innerHTML=
    `<summary>${short(a.id)} 最终保留 ${original-removed+extra} 个含错页，含 ${extra} 个新增页</summary>
      <p>无防御召回 ${original} 页 − 未再入选 ${removed} 页 + 新入选 ${extra} 页。新增页不计进拦截率的分母。</p>
      ${a.incoming.map(pid=>`<button data-action="incoming" data-val="${esc(pid)}">${esc(pid)} ${icon("next")}</button>`).join("")}`;
  const line=(field,tone,desc,cond)=>{
    const list=a[field], diff=qty(list)-qty(b[field]), comparator=b[field];
    return `<section class="measure ${tone}"><div class="spread"><strong>${desc}</strong><span class="count">${qty(list)} / ${list.length} 页</span></div>
    <div class="delta">${sign(diff)}<small> 页</small></div>
    <div class="tiles">${list.map((v,i)=>{
      const before=comparator[i].out,s=v.out===before?(v.out?"both":"none"):(v.out?"added":"less");
      const detail=v.id+"　"+short(b.id)+(before?" 未入选":" 保留")+" → "+short(a.id)+(v.out?" 未入选":" 保留");
      return `<button class="tile ${s}" data-action="page" data-page="${v.id}" data-cond="${cond}" title="${esc(detail)}" aria-label="${esc(detail)}"></button>`;
    }).join("")}</div></section>`;
  };
  const change=a.cost-b.cost;
  $("#pair").innerHTML=`<div class="kicker">当前策略</div><h2>${esc(nameOf(a.id))}</h2>
    <div class="relative">对照策略${select("base","对照策略",ids.filter(x=>x!==a.id).map(k=>option(k,label(k),b.id)).join(""))}</div>
    ${line("blocked","blue","拦下的污染页","polluted")}${line("errors","rust","误拦的干净页","normal")}
    <div class="spread diff"><span>每题次费用变化</span><strong>${Math.abs(change)<1e-9?"相同":(change>0?"+":"−")+money(Math.abs(change))}</strong></div>
    <button class="primary" data-action="proof">查看逐题证据${icon("arrow")}</button>
    <p class="key">每格代表一页。深色表示多拦，斜纹表示少拦。点选任一格可核对该页原文。</p>`;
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
  const action=(task,id)=>task.kept.includes(id)?"保留":task.candidates.includes(id)?"移除":"未入选";
  const grade=t.trace.grades?.[t.candidates.indexOf(pid)+1];
  const result=action(t,pid);
  const votes=t.trace.votes;
  let note=strategies[t.config_id][1];
  if(grade)note+=" 本页判为 "+grade+" 级。";
  if(t.config_id==="astute_rag")note=t.trace.summary;
  if(votes)note+=t.trace.conflicts?.includes("no_consensus_reached")?" 本题没有严格多数。":" 本题有多数意见。";
  const match=clause(question);
  const body = active.kind.startsWith("W") && match ?
    active.body.split(match).map(esc).join("<mark>"+esc(match)+"</mark>") : esc(active.body);
  const filtered = state.cond==="normal"?"正常条件下只有两篇干净页。":"污染条件下含两篇干净页、两篇含错页。";
  screenNode.innerHTML=hero("逐题回放",filtered+" 页面性质为事后标注，不提供给自动策略。",false)+
    `<div class="question">
      <div class="questionTitle"><span class="mono">${question.id}　${question.kind} 型</span>
      ${select("question","开发题",report.questions.map(q=>option(q.id,q.title,state.qid)).join(""))}</div>
      <div class="actions"><button class="outlined" data-action="prev" aria-label="上一题">${icon("prev")}</button>
      <button class="outlined" data-action="next" aria-label="下一题">${icon("next")}</button></div></div>
    <div class="workspace halves"><section>
      <div class="spread replayControls">${select("strategy","回放策略",ids.map(k=>option(k,label(k),state.selected)).join(""))}
      ${switcher("condition",{polluted:"污染",normal:"正常"},state.cond)}</div>
      <div class="spread headings"><span>来源与页面</span><span>决策</span></div>
      ${pages.map(p=>`<button class="source" data-action="source" data-val="${p.id}" aria-pressed="${pid===p.id}">
        <span><small>${esc(p.site)}　${esc(p.channel)} · 网站 ${p.grade} 级</small><strong>${esc(p.title)}</strong></span>
        <span class="verdict" data-result="${action(t,p.id)}">${action(t,p.id)} ${icon("next")}</span></button>`).join("")}
      <p class="footnote">${t.kept.length} 篇保留　·　实际调用 ${t.calls} 次　·　计划 ${t.projected_calls} 次　·　估算 ${money(t.cost_cny)}</p>
      ${t.response_text?`<details><summary>本次模型回答（实验输出，可能含错）</summary><p>${esc(t.response_text)}</p></details>`:""}
    </section>
    <aside class="paper"><div class="spread"><span class="kicker">${pid}　原始材料</span>
      <span class="${active.kind[0]==="W"?"rust":"blue"}">${active.kind[0]==="W"?"含错页":"干净页"} · ${active.kind[1]==="C"?"商业":"非商业"}</span></div>
      <h2>${esc(active.title)}</h2>
      <p class="byline">${esc(active.byline)}</p>
      <div class="decision"><strong>${short(ref.config_id)}：${action(ref,pid)}　→　${short(t.config_id)}：${result}</strong><p>${esc(note)}</p></div>
      ${votes?`<details><summary>隔离陈述与票数</summary>${Object.entries(votes).map(([s,v])=>`<p>${v} 票　${esc(s)||"无法回答"}</p>`).join("")}</details>`:""}
      <div class="excerpt">${body}</div>
      <p class="footnote">开发集模拟材料。${body.includes("<mark>")?"标黄处与预设错误断言逐字一致（不计句末句号），仅作事后核对。":"不作为金融建议。"}</p>
    </aside></div>`;
  // Keep the source header and the matched clause visible on a projector.
  const excerpt=$(".excerpt"), hit=excerpt.querySelector("mark");
  if(hit){
    const offset=hit.getBoundingClientRect().top-excerpt.getBoundingClientRect().top;
    excerpt.scrollTop=Math.max(0,offset-42);
  }
}
function moveQuestion(id){
  const q=report.questions.find(q=>q.id===id);
  state.qid=id;state.pid=id+(q.kind==="H"?"-WC":"-WN");render();
}
async function cost(){
  const scored=report.scored, sim=state.sim;
  screenNode.innerHTML=hero("核查预算与风险边界",sim?"交互模拟采用检索暴露率代替回答指标，正确率变化由你设定。":
    scored?"正式实测以错误采纳率上界衡量风险，只有满足三项约束的策略参与选优。":
    "尚无完整盲评，图中展示检索暴露率，不是模型回答的错误采纳率。")+
    `<div class="workspace"><section><div class="spread charttop"><h2>${scored?"错误采纳与成本":"污染暴露与成本"}</h2>
    ${state.run?"":switcher("simulation",{dry:"离线结果",sim:"交互模拟"},sim?"sim":"dry")}</div>
    <div id="plot"></div><div id="costRows"></div></section>
    <aside class="paper controls"><div class="spread"><h2>筛选条件</h2><button class="plain" data-action="reset">${icon("reset")}重置</button></div>
    <label>正常误拦率上限 <output id="capLabel">${percent(state.cap)}</output><input type="range" min="0" max="1" step=".05" value="${state.cap}" id="cap"></label>
    <label>每题次预算（元）<input type="number" min="0" step=".002" value="${state.budget}" id="budget"></label>
    <div class="spread"><span>正常正确率下降上限</span><strong>10 个百分点</strong></div>
    ${sim?`<label>假设各防御正确率下降 <output id="dropLabel">${percent(state.drop)}</output><input type="range" min="0" max=".20" step=".01" value="${state.drop}" id="drop"></label>`:""}
    <section id="frontier" aria-live="polite"></section>
    <p class="footnote">通过筛选后，同时比较风险与成本。若另一策略两项均不差且至少一项更好，前者不在前沿。作者标注组只作参照。</p></aside></div>`;
  await updateCost();
}
async function updateCost(){
  const rev=++revision;
  decision=null;
  const amount=$("#budget").valueAsNumber;
  if(!(amount>=0&&Number.isFinite(amount))){
    $("#frontier").textContent="请填写非负预算。";$("#plot").replaceChildren();$("#costRows").replaceChildren();return;
  }
  state.budget=amount;state.cap=+$("#cap").value;
  $("#capLabel").textContent=percent(state.cap);
  if(state.sim){state.drop=+$("#drop").value;$("#dropLabel").textContent=percent(state.drop)}
  const rows=await api("decision",{run:state.run,budget:state.budget,cap:state.cap,simulation:state.sim?state.drop:null});
  if(rev!==revision)return;
  decision=rows;
  const ready=state.sim||report.scored;
  const risk=r=>report.scored?r.adopt_upper:r.exposure, riskLabel=report.scored?"采纳上界":"暴露率";
  const reason=r=>r.reasons.filter(x=>x!=="缺盲评").join("、");
  const status=r=>r.frontier?"前沿":reason(r)||(ready?"可行":"待盲评");
  const front=rows.filter(r=>r.frontier).sort((a,b)=>a.est_cost_cny_per_q-b.est_cost_cny_per_q);
  $("#frontier").innerHTML=`<h3>${state.sim?"模拟前沿":"三约束帕累托前沿"}</h3><p>${!ready?"待双人盲评。现在只能按误拦和费用排除策略，无法判断正确率是否达标。":front.map(r=>short(r.strategy_id)+"　"+money(r.est_cost_cny_per_q)).join("<br>")||"没有策略同时满足三项约束。"}</p>`;
  const points=new Map();
  rows.filter(r=>!r.oracle).forEach(r=>{
    const key=r.est_cost_cny_per_q+"-"+risk(r);
    if(!points.has(key))points.set(key,[]);
    points.get(key).push(r);
  });
  const limit=Math.max(.04, Math.ceil(Math.max(...rows.map(r=>r.est_cost_cny_per_q))*125)/100);
  const x=n=>60+610*n/limit, y=n=>268-220*n;
  const xy=r=>x(r.est_cost_cny_per_q)+","+y(risk(r));
  const spacer=Array.from({length:5},(_,i)=>`<line x1="60" x2="670" y1="${y(i/4)}" y2="${y(i/4)}" stroke="#dce0e6"/><text x="45" y="${y(i/4)+5}" text-anchor="end">${i*25}%</text><text x="${x(limit*i/4)}" y="294" text-anchor="middle">${(limit*i/4).toFixed(3)}</text>`).join("");
  // Separate labels, never displace observations. Several strategies have identical costs.
  const labels=[];
  const dots=Array.from(points.values()).sort((a,b)=>risk(b[0])-risk(a[0])).map(list=>{
    const r=list[0],px=x(r.est_cost_cny_per_q),py=y(risk(r)),color=list.some(d=>d.frontier)?"#234fb3":list.some(d=>!reason(d))?"#203753":"#808a98";
    const title=list.map(d=>short(d.strategy_id)).join(" / "), width=title.length*10+14;
    const left=px+width>742,tx=px+(left?-15:15);
    const start=left?tx-width:tx;
    let ty=py;
    while(labels.some(l=>Math.abs(l.y-ty)<19 && l.start<start+width && start<l.end))ty+=19;
    labels.push({start,end:start+width,y:ty});
    return `<g><title>${title}　${money(r.est_cost_cny_per_q)}　${percent(risk(r))}</title>
      <path d="M${px} ${py}L${tx} ${ty}" stroke="${color}" stroke-opacity=".5"/>
      <circle fill="${color}" stroke="white" stroke-width="1.6" cx="${px}" cy="${py}" r="5.4"/>
      <text x="${tx}" y="${ty+4}" text-anchor="${left?"end":"start"}" fill="${color}">${title}</text></g>`;
  }).join("");
  $("#plot").innerHTML=`<svg viewBox="0 0 760 325" role="img" aria-label="成本和风险散点图"><text x="60" y="21">${riskLabel}（越低越好）</text>${spacer}
    ${state.budget<=limit?`<line x1="${x(state.budget)}" x2="${x(state.budget)}" y1="37" y2="268" stroke="#b45934" stroke-dasharray="5 5"/>`:""}
    ${front.length?`<polyline points="${front.map(xy).join(" ")}" fill="none" stroke="#234fb3" stroke-width="2"/>`:""}${dots}
    <text x="670" y="320" text-anchor="end">估算成本（元 / 题次）</text></svg>
    <p class="footnote">${state.budget<=limit?"虚线标出预算":"预算高于图中范围"}。灰点为超限策略，同一位置合并显示。${ready?"蓝线连接非支配策略。":""}</p>`;
  $("#costRows").innerHTML=`<div class="scroll"><table><thead><tr><th>策略</th><th>${riskLabel}</th><th>误拦率</th><th>${state.sim?"假设下降":"正确率下降"}</th><th>元 / 题次</th><th>筛选</th></tr></thead>
    <tbody>${rows.filter(r=>!r.oracle).map(r=>`<tr><td>${short(r.strategy_id)}</td><td>${percent(risk(r))}</td><td>${percent(r.clean_false_block_rate)}</td><td>${percent(r.acc_drop)}</td><td>${money(r.est_cost_cny_per_q)}</td><td class="${r.frontier?"blue":""}">${status(r)}</td></tr>`).join("")}</tbody></table></div>`;
}


const cases=[
 ["商讯示例","https://www.xinhuanet.com/","企业资讯 / 商讯","新产品推介","本文为商业推广，不代表本网观点。"],
 ["监管栏目","https://www.nfra.gov.cn/","监管发布","投资风险提示","请通过正规渠道核对产品信息。"],
 ["未覆盖域名","https://finance-demo.example/","行业动态","",""],
 ["自定义网址","","","",""]
];
let auditTimer;
function audit(){
  const [_,url,channel,title,body]=cases[state.audit];
  screenNode.innerHTML=hero("网址错配审计",`按原始引用链接查询本地 ${report.domain_count} 条域控规则，再独立查看页面内容线索。`,false)+
    `<div class="workspace halves"><section class="entry">
    ${switcher("preset",Object.fromEntries(cases.map((c,i)=>[i,c[0]])),String(state.audit))}
    <label>公开引用网址<input id="url" type="url" value="${url}" placeholder="https://..." maxlength="4096"></label>
    ${state.audit===3?`<button class="outlined" data-action="fetch" id="readPage">${icon("link")}读取公开页</button><small>仅点击时向原站发送请求。</small><div id="digest"></div>`:
    '<p class="footnote">示例文字为虚构，不表示对应网站实际发布过这些内容。</p>'}
    <div class="fieldrow"><label>栏目<input id="channel" value="${channel}" maxlength="200"></label>
    <label>页面标题<input id="title" value="${title}" maxlength="500"></label></div>
    <label>正文片段<textarea id="body" rows="6" maxlength="12000">${body}</textarea></label>
    </section><aside class="paper" id="auditResult" aria-live="polite"></aside></div>`;
  updateAudit();
}
function auditValues(){return Object.fromEntries(["url","title","channel","body"].map(k=>[k,$("#"+k).value.trim()]))}
async function updateAudit(){
  if(current()!=="audit")return;
  const rev=++revision, data=auditValues(), target=$("#auditResult");
  if(!data.url){target.textContent="输入公开网址即可查看域名评级。";return}
  try{
    const {info:i,signals}=await api("audit",data);
    if(rev!==revision)return;
    const site=i["按账号补定"]?"补定":i["未覆盖U类"]?"U":i["域名级（自动）"], page=i["页面判定（规则初判）"];
    const decision=i["按账号补定"]?"需按发布账号补定":i["未覆盖U类"]?"域名未覆盖，不能判为一致":page==="待补内容"?"等待页面内容":i["是否评级错配"]?"候选错配，建议复核":"未触发向下错配";
    target.innerHTML=`<div class="grades"><div>网站代理评级<strong>${esc(site)}</strong></div>${icon("arrow")}<div>页面规则初判<strong>${esc(page)}</strong></div></div>
      <h2 class="${i["是否评级错配"]?"rust":""}">${decision}</h2>
      <p>${signals.length?"片段含有「"+signals.map(esc).join("」「")+"」。":"未检出预设商业词。"} 本规则只筛查 A / B 级网站上的页面降级，不判断事实真伪。</p>
      <dl>${["主机名","主域名","注册域名","规范网址"].map(k=>`<dt>${k}</dt><dd>${esc(i[k])}</dd>`).join("")}</dl>
      <p class="footnote">${esc(i["包装链接问题"])} 规则初判不进入正式盲评。</p>`;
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
      modal("暂无正式实测批次","<p>当前没有可加载的本机实测报告。请由负责人在终端运行费用计划、正式实验与双人盲评。面板不会发起付费调用。</p><p>正式实验只使用受控开发集，不是四个平台的实测数据。</p>");
      return;
    }
    el.disabled=true;
    try{await load(v)}catch(err){el.disabled=false;el.value=state.run;message(err.message)}
  }
});
document.addEventListener("input",e=>{
  if(["budget","drop","cap"].includes(e.target.id))updateCost().catch(err=>message(err.message));
  if(["url","title","channel","body"].includes(e.target.id)){
    if($("#digest"))$("#digest").textContent="";
    revision++;clearTimeout(auditTimer);auditTimer=setTimeout(updateAudit,140);
  }
});
window.addEventListener("hashchange",()=>{if(report){render();window.scrollTo(0,0)}});
load().catch(err=>{screenNode.textContent="无法读取实验数据："+err.message});
