"use strict";

// Projection is a view of one offline report, not a simulated or scored run.
(() => {
  const stage = $("#stage"), launch = $("#present");
  const sections = ["风险样本", "检索变化", "核查代价", "研究边界"];
  const two = n => String(n).padStart(2, "0");
  const triangle = '<svg viewBox="0 0 20 20" width="17" height="17" aria-hidden="true"><path d="M5 3 16 10 5 17Z" fill="currentColor"/></svg>';
  let page = 0, resume = false;

  function setLaunch(){
    launch.innerHTML=triangle+(resume?"返回放映":"答辩放映");
    launch.title=resume?"回到刚才的放映页":"放映离线开发集，方向键翻页";
  }
  setLaunch();

  function pageLink(pid, text, strategy="W2", base="N0", condition="polluted"){
    return `<button class="cite" data-pid="${esc(pid)}" data-sid="${strategy}" data-ref="${base}" data-condition="${condition}">${text}${icon("next")}</button>`;
  }
  function casesView(w){
    // Fixed examples for rehearsal. Derive the verdict and the quote, never the reverse.
    const examples = ["D01-WC", "D02-WN"].map(id=>{
      const q=report.questions.find(q=>q.pages.some(p=>p.id===id));
      const p=q?.pages.find(p=>p.id===id);
      if(!p||!p.kind.startsWith("W")||!clause(q)||!p.body.includes(clause(q))) return null;
      const kept=trace(w.id,"polluted",q.id).kept.includes(id);
      return `<div class="specimen">
        <strong>${esc(q.kind)}</strong><div>
          <div class="meta">${esc(p.site)} · 网站 ${esc(p.grade)} 级　/　${esc(p.channel)}</div>
          <blockquote>“${esc(clause(q))}”</blockquote></div>
        <div class="finding">W2 ${kept?"保留":"未保留"}${pageLink(id,esc(id))}</div>
      </div>`;
    });
    if(examples.some(x=>!x))return ["样本有变动", "请重新核对开发集示例。", "", ""];
    return ["网站评级高，页面就可信吗？", "以下是两篇虚构材料里的预设错句。W2 只按网站等级筛选。",
      `<div class="examples">${examples.join("")}</div>`,
      "H 型看商讯借壳，L 型看高评级来源自身含错。"];
  }
  function ledger(w){
    const count=w.blocked.length, cut=qty(w.blocked), add=w.incoming.length;
    const total=count-cut+add, delta=count-total;
    const change=delta>0?`少了 ${delta} 页`:delta<0?`多了 ${-delta} 页`:"没有变少";
    const part=(n,text)=>`<div><b>${n}</b><span>${text}</span></div>`;
    return [`拦下 ${cut} 页，为什么${delta>0&&delta<cut?"只":""}${change}？`,
      "按编号对照无防御与 W2 的检索结果，只数含错页。",
      `<div class="equation">${part(count,"无防御召回")}<i>−</i>${part(cut,"未再入选")}<i>+</i>${part(add,"新入选")}<i>=</i>${part(total,"W2 最终保留")}</div>
       <div class="citations"><span>新入选的含错页</span>${w.incoming.map(id=>pageLink(id,esc(id))).join("")||"无"}</div>`,
      "只看拦截率，会漏掉筛选后新进入结果的含错页。"];
  }
  function trade(w,a){
    const line=(field,title,tone)=>{
      const n=qty(w[field]), m=qty(a[field]), all=w[field].length;
      const sample=a[field].find(p=>p.out&&w[field].some(x=>x.id===p.id&&!x.out));
      const blocks=r=>`<span class="fraction"><b>${qty(r[field])}</b> / ${all}</span>
        <span class="units" aria-hidden="true">${r[field].map(p=>`<i class="${p.out?"filled":""}"></i>`).join("")}</span>`;
      const delta=sign(m-n)+" 页";
      return `<div class="stripe ${tone}"><strong>${title}</strong><div>${blocks(w)}</div><div>${blocks(a)}</div>
        ${sample?pageLink(sample.id,delta,"page_auto","W2",field==="blocked"?"polluted":"normal"):`<b>${delta}</b>`}</div>`;
    };
    return ["逐页核查，要付出什么代价？",
      "上排只看无防御召回的含错页，下排看正常条件下的干净页。每格一页，实色表示未保留。",
      `<div class="compare-sheet"><div class="stripe legend"><span>页数</span><span>网站筛选 W2</span><span>自动页面核查</span><span>相差</span></div>
        ${line("blocked","拦截含错页","blue")}${line("errors","误拦干净页","rust")}</div>`,
      `每题次费用估算：${money(w.cost)} → ${money(a.cost)}。本次未调用模型。`];
  }
  function summary(w,a){
    const item=(key,question,answer)=>`<button class="prompt" data-desk="${key}"><span>${question}</span><strong>${answer}</strong>${icon("arrow")}</button>`;
    return ["什么时候值得多查一步？","先核对证据，再判断误拦、正确率与预算能否同时达标。",
      `<div class="recap">
        ${item("case","网站评级能替代核查吗？","回看 H / L 两种含错页")}
        ${item("compare","自动核查与 W2 相比呢？",`拦截含错页 ${sign(qty(a.blocked)-qty(w.blocked))} 页，误拦干净页 ${sign(qty(a.errors)-qty(w.errors))} 页`)}
        ${item("cost","能否满足三项约束？","正确率下降须 ≤ 10 个百分点")}
      </div>`,
      "检索结果不能证明模型采纳了错误。正式选优还需模型实验与双人盲评。"];
  }

  function show(n){
    if(n<0||n>=sections.length)return;
    page=n;
    const find=id=>report.scopes.all.find(r=>r.id===id);
    const [title,intro,figure,note]=[casesView,ledger,trade,summary][page](find("W2"),find("page_auto"));
    const last=page===sections.length-1;
    stage.innerHTML=`<div class="theater">
      <div class="stage-head">
        <div class="brand">${$(".mast .brand svg").outerHTML}信源审计</div>
        <span class="deck-title">AI 搜索信源分级的适用边界</span>
        <span class="mode">离线检索干跑<span> · 开发集 ${report.questions.length} 题</span></span>
        <button data-action="fullscreen" class="plain" aria-label="切换全屏">${icon("expand")}</button>
        <button data-exit class="plain" aria-label="退出放映">${icon("close")}<span>退出</span></button>
      </div>
      <div class="stage-body">
        <div class="rail" role="group" aria-label="放映章节">${sections.map((s,i)=>
          `<button data-scene="${i}" aria-current="${page===i?"step":"false"}"><span>${two(i+1)}</span>${s}</button>`).join("")}</div>
        <section class="scene"><h2 id="sceneTitle" tabindex="-1">${title}</h2>
        <p class="intro">${intro}</p>${figure}<p class="takeaway">${note}</p></section>
      </div>
      <div class="stage-foot">
        <span class="page-index">${two(page+1)} <small>/ ${two(sections.length)}</small></span>
        <span>模拟材料 · 非四平台实测</span>
        <button class="back" data-scene="${page-1}" ${page?"":"disabled"} aria-label="上一页">${icon("prev")}</button>
        <button class="forward" ${last?"data-exit":`data-scene="${page+1}"`}>${last?"结束放映":sections[page+1]+icon("arrow")}</button>
      </div>
    </div>`;
    if(!stage.open)stage.showModal();
    $("#sceneTitle").focus({preventScroll:true});
    stage.scrollTop=0;
  }
  launch.addEventListener("click",()=>{
    if(state.run||report.mode!=="offline_retrieval_dryrun"){
      message("放映使用离线开发集。请先在策略对照中切换为离线检索干跑。");
      return;
    }
    show(resume?page:0);
  });
  function leave(save){
    resume=save;
    stage.close();
    setLaunch();
  }
  stage.addEventListener("cancel",e=>{e.preventDefault();leave(false)});
  stage.addEventListener("keydown",e=>{
    if(e.altKey||e.ctrlKey||e.metaKey)return;
    const to={ArrowRight:page+1,PageDown:page+1,ArrowLeft:page-1,PageUp:page-1,Home:0,End:sections.length-1};
    if(Object.hasOwn(to,e.key)){e.preventDefault();show(to[e.key])}
  });
  stage.addEventListener("click",e=>{
    const btn=e.target.closest("button");
    if(!btn)return;
    const {scene,desk,pid,sid,ref,condition}=btn.dataset;
    if(btn.hasAttribute("data-exit"))return leave(false);
    if(scene!=null)return show(+scene);
    if(desk==="case")return show(0);
    if(!desk&&!pid)return;
    leave(true);
    if(pid){
      state.selected=sid;state.base=ref;
      jump(pid,condition);
    }else{
      if(desk==="compare")Object.assign(state,{selected:"page_auto",base:"W2",scope:"all"});
      if(desk==="cost")state.sim=false;
      if(current()===desk)render();else location.hash=desk;
    }
    window.scrollTo(0,0);
  });
})();
