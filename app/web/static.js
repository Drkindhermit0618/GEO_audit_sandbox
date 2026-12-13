"use strict";
// Loaded only in the self-contained edition. No URL is resolved or requested.
const staticEdition=true;
const api=(()=>{
  const {report,rules:r}=JSON.parse(document.getElementById("geo-data").textContent);
  const suffixes=new Set(r.suffixes);
  const lookup=(obj,key)=>Object.hasOwn(obj,key)?obj[key]:undefined;
  const hostValid=host=>host.length<=253 && host.includes(".") && !/\.\d+$/.test(host) &&
    host.split(".").every(v=>/^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$/.test(v));

  // ICANN + private PSL rules (including wildcard exceptions); unknown TLD: two labels.
  function registered(host){
    const labels=host.split(".");
    for(let i=0;i<labels.length;i++){
      const tail=labels.slice(i).join(".");
      if(suffixes.has("!"+tail))return tail;
      if(suffixes.has(tail)||suffixes.has("*."+labels.slice(i+1).join(".")))
        return labels.slice(Math.max(i-1,0)).join(".");
    }
    return labels.slice(-2).join(".");
  }
  function unwrap(host,url){
    const key=lookup(r.wrappers,host);
    if(!key)return [host,""];
    const values=new Set(url.searchParams.getAll(key).map(s=>s.trim().toLowerCase().replace(/\.+$/,"")));
    const [origin]=values;
    if(!values.size)return [host,"没有 "+key+" 参数"];
    if(values.size>1)return [host,"有几个不一样的 "+key+" 参数"];
    if(!origin)return [host,key+" 参数是空的"];
    if(!hostValid(origin))return [host,key+" 参数不是合法的主机名"];
    if(lookup(r.wrappers,origin))return [host,key+" 参数又指向包装网站"];
    return [origin,""];
  }
  function normalize(url,host,origin,problem){
    let pairs=[...url.searchParams];
    const key=lookup(r.wrappers,host), keep=lookup(r.keep,host);
    const ids=new Set(url.searchParams.getAll("id"));
    if(key&&!problem&&ids.size===1&&!ids.has("")){
      const unique=new Map();
      for(const [k,v] of pairs){
        if(k!==key&&r.wrapperKeep[host].includes(k))unique.set(JSON.stringify([k,v]),[k,v]);
      }
      pairs=[[key,origin],...unique.values()];
    }else if(keep){
      pairs=pairs.filter(([k])=>keep.includes(k));
    }else{
      pairs=pairs.filter(([k])=>!r.tracking.includes(k.toLowerCase())&&
        !r.prefixes.some(p=>k.toLowerCase().startsWith(p)));
    }
    const cmp=(a,b)=>a<b?-1:a>b?1:0;
    const enc=s=>encodeURIComponent(s).replace(/%20/g,"+").replace(/[!'()*]/g,
      c=>"%"+c.charCodeAt(0).toString(16).toUpperCase());
    const query=pairs.sort(([k,v],[l,w])=>cmp(k,l)||cmp(v,w)).map(([k,v])=>enc(k)+"="+enc(v)).join("&");
    return "https://"+host+(url.port?":"+url.port:"")+(url.pathname.replace(/\/+$/,"")||"/")+
      (query?"?"+query:"")+(/^#[!/]/.test(url.hash)?url.hash:"");
  }
  function audit({url,channel="",title="",body=""}){
    const invalid=()=>{throw Error("请填写完整的公开 http/https 域名网址")};
    if(!url||url.length>4096||/[\x00-\x20\x7f\\]/.test(url)||!/^https?:\/\/[^/?#]+/i.test(url)||
      /[@%]/.test(url.split("/")[2]))invalid();
    let parsed;
    try{parsed=new URL(url)}catch{invalid()}
    const host=parsed.hostname.toLowerCase().replace(/\.+$/,"");
    if(!hostValid(host)||parsed.port==="0"||r.blocked.includes(host)||/\.(local|internal)$/.test(host))invalid();
    const [origin,problem]=unwrap(host,parsed);
    const main=origin.replace(/^(www|m)\./,""), reg=registered(main);
    const matched=Object.hasOwn(r.grades,main)?main:reg;
    const grade=/(^|\.)gov\.cn$/.test(main)?"A":lookup(r.grades,matched)||"待定";
    const prefix=lookup(r.accountPaths,reg);
    const account=grade===r.byAccount||r.accountMain.includes(main)||r.accountReg.includes(reg)||
      r.accounts.includes(matched)||Boolean(prefix&&parsed.pathname.startsWith(prefix));
    const text=[channel,title,body].join(" ");
    const signals=r.markers.filter(m=>text.includes(m));
    const page=!text.trim()?"待补内容":signals.length?"D":
      grade==="A"||r.authority.some(x=>channel.includes(x))?"A":grade==="B"?"B":"C";
    return {signals,info:{
      "主机名":host,"主域名":main,"注册域名":reg,"规范网址":normalize(parsed,host,origin,problem),
      "域名级（自动）":grade,"按账号补定":account,"未覆盖U类":grade==="待定"&&!account,
      "包装链接问题":problem,"页面判定（规则初判）":page,
      "是否评级错配":!account&&["A","B"].includes(grade)&&["A","B","C","D"].includes(page)&&page>grade
    }};
  }
  // Match app.logic.decide: only simulation can obtain an offline frontier.
  function decide({cap=.5,budget=.04,simulation=null}){
    if(![cap,budget].every(Number.isFinite)||cap<0||cap>1||budget<0||
      (simulation!==null&&(!Number.isFinite(simulation)||simulation<0||simulation>1)))
      throw Error("约束超出实验范围");
    const rows=report.rows.map(row=>{
      const drop=simulation===null?null:row.strategy_id==="N0"?0:simulation;
      const reasons=[];
      if(row.oracle)reasons.push("人工上界");
      if(row.clean_false_block_rate>cap)reasons.push("误拦");
      if(row.est_cost_cny_per_q>budget)reasons.push("预算");
      if(drop===null)reasons.push("缺盲评");
      else if(drop>.10)reasons.push("正确率");
      return {...row,acc_drop:drop,reasons,feasible:!reasons.length,frontier:false};
    });
    for(const a of rows){
      a.frontier=a.feasible&&!rows.some(b=>b.feasible&&b.exposure<=a.exposure&&
        b.est_cost_cny_per_q<=a.est_cost_cny_per_q&&
        (b.exposure<a.exposure||b.est_cost_cny_per_q<a.est_cost_cny_per_q));
    }
    return rows;
  }
  return async function(operation,fields={}){
    if(fields.run)throw Error("公开版仅展示离线开发集");
    if(operation==="report")return report;
    if(operation==="decision")return decide(fields);
    if(operation==="audit")return audit(fields);
    throw Error("此操作仅在本机版提供");
  };
})();
