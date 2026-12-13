"use strict";
const staticEdition=false;
async function api(operation, fields={}){
  const res=await fetch("/api/"+operation,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(fields)});
  const json=await res.json();
  if(!res.ok) throw Error(json.error || "数据读取失败");
  return json;
}
