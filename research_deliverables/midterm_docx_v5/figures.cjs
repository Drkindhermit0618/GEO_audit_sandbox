const fs=require('fs'),sharp=require('sharp');
(async()=>{let i=0;
for(let d of ['../drawio_diagrams_v1','../pub_figures_v1']){
for(let f of fs.readdirSync(d).filter(f=>d.includes('draw')?f.endsWith('cn.svg'):f.endsWith('.svg')).sort()){
let s=fs.readFileSync(d+'/'+f,'utf8');i++;
if(i<3)s=s.replace(/<text [^>]*>/g,t=>t.replace(/fill="[^"]*"/,'fill="black"').replace(/font-family="[^"]*"/,'font-family="Microsoft YaHei"')).replace(/<rect [^>]*>/g,t=>t.replace(/fill="#(24527A|334155|1E293B)"/gi,'fill="#D0D0D0"'))
.replace('四平台高风险实采与信源错配测量','四平台引用与页面评级比较').replace('平台视角三约束鲁棒运筹优化','在三项限制下选择核查方法').replace('实采错配暴露率及区间','引用错配率及其范围').replace('防假效果账单','选页错率').replace('核查成本账单','核查成本').replace('以暴露区间界定不确定性，用两份账单比较策略效果与成本','比较各方法的错选率、调用次数和串行轮次').replace('决策输出：按模型分配策略比例，最小化最坏域错误率','按模型分配核查方法，降低错率最高领域的错选率').replace('从官方原文到鲁棒决策：技术路线与质控闭环','从核对官方原文到选择核查方法').replace('去捷径受控考场','本地受控选页').replace('100/100 快照闭环','100 题均有出处').replace('记录错误采纳、正常题正确率与核查成本','记录选页错率、正常题正确率与核查成本').replace('全仓防篡改复现验收','复查输入与结果').replace('质控闭环：验收不一致时，回溯对应节点、复核输入并重新验收','若结果不一致，回到对应步骤检查输入并重新验证');
else s=s.replace(/<g style="fill: #[a-f0-9]+" transform="translate/g,'<g style="fill: #000000" transform="translate').replace(/fill: #24527a/g,i==3?'fill: #999999':'fill: #24527a');
await sharp(Buffer.from(s),{density:i<3?140:350}).flatten({background:'white'}).greyscale().png().toFile('fig'+i+'.png');
}}})();
