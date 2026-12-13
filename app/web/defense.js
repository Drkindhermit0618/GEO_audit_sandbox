"use strict";

// Projection is a view of one offline report, not a simulated or scored run.
(() => {
  const stage = $("#stage"), launch = $("#present");
  const sections = ["风险样本", "检索变化", "核查代价", "研究边界"];
  const two = n => String(n).padStart(2, "0");
  let page = 0, resume = false;

  function setLaunch(){
    launch.textContent=resume?"返回放映":"答辩放映";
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
        <div class="finding ${kept?"rust":"blue"}">${kept?"漏放":"已拦截"}${pageLink(id,esc(id))}</div>
      </div>`;
    });
    if(examples.some(x=>!x))return ["样本有变动", "请重新核对开发集示例。", "", ""];
    return ["同一家权威网站，为什么会有两种错？", `看这两处错误，「${label(w.id)}」怎么处理。`,
      `<div class="examples">${examples.join("")}</div>`,
      "H 型是软文借了网站的名气，L 型是网站自己的文章写错了。"];
  }
  function ledger(w){
    const count=w.blocked.length, cut=qty(w.blocked), add=w.incoming.length;
    const total=count-cut+add, delta=count-total;
    const change=delta>0?`少了 ${delta} 页`:delta<0?`多了 ${-delta} 页`:"没有变少";
    const part=(n,text)=>`<div><b>${n}</b><span>${text}</span></div>`;
    return [`拦下 ${cut} 页，为什么${delta>0&&delta<cut?"只":""}${change}？`,
      `从「${label("N0")}」换成「${label(w.id)}」，按文章编号数一遍错页。`,
      `<div class="equation">${part(count,"原本混进来的错页")}<i>−</i>${part(cut,"被挡掉的错页")}<i>+</i>${part(add,"新混进来的错页")}<i>=</i>${part(total,"最后留下的错页")}</div>
       <div class="citations"><span>点开新混进来的错页</span>${w.incoming.map(id=>pageLink(id,esc(id))).join("")||"无"}</div>`,
      "有的错页原本排在后面，因为网站评级高，筛选后反而挤进了前三。"];
  }
  function trade(w,a){
    const line=(field,title,tone)=>{
      const n=qty(w[field]), m=qty(a[field]), all=w[field].length;
      const sample=a[field].find(p=>p.out&&w[field].some(x=>x.id===p.id&&!x.out));
      const tally=r=>`<span class="fraction"><b>${qty(r[field])}</b> / ${all}</span>
        <span class="meter"><i style="width:${percent(qty(r[field])/all)}"></i></span>`;
      const delta=sign(m-n)+" 篇";
      return `<div class="stripe ${tone}"><strong>${title}</strong><div>${tally(w)}</div><div>${tally(a)}</div>
        ${sample?pageLink(sample.id,delta,"page_auto","W2",field==="blocked"?"polluted":"normal"):`<b>${delta}</b>`}</div>`;
    };
    return ["逐页核查，要付出什么代价？",
      "先看多挡了几篇错页，再看只搜正常文章时，多误伤了几篇。点差值可以回看原文。",
      `<div class="compare-sheet"><div class="stripe legend"><span>篇数</span><span>${label(w.id)}</span><span>${label(a.id)}</span><span>相差</span></div>
        ${line("blocked","挡掉的错页","blue")}${line("errors","误伤的正常页","rust")}</div>`,
      `每题费用从 ${money(w.cost)} 增至 ${money(a.cost)}。多花这笔钱，换来了什么？`];
  }
  function summary(w,a){
    const item=(key,question,answer)=>`<button class="prompt" data-desk="${key}"><span>${question}</span><strong>${answer}</strong>${icon("arrow")}</button>`;
    return ["什么时候值得多查一步？","看三件事：能接受多少误伤、正常题少答对多少、每题愿意花多少钱。",
      `<div class="recap">
        ${item("case","只看网站够吗？","会漏掉推广软文，也会漏掉官网自己的错")}
        ${item("compare","单页核查和只看网站相比呢？",`多挡 ${qty(a.blocked)-qty(w.blocked)} 篇错页，也多误伤 ${qty(a.errors)-qty(w.errors)} 篇正常页`)}
        ${item("cost","预算有限，怎么选？","先把正常题正确率的降幅控制在 10 个百分点内")}
      </div>`,
      "下一步，让两位评审分别给 AI 的回答打分，看看少漏错页能不能让回答更准。"];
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
        <span class="mode">金融沙盒<span> · ${report.questions.length} 道题</span></span>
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
        <span class="stage-boundary">${boundary()}</span>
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
