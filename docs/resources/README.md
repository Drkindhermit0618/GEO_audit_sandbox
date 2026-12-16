# 研究资料与现场工具

| 现在要做什么 | 从这里开始 |
| --- | --- |
| 采一份回答、交一个批次 | [采集与标注操作卡](field-card.md) · [收件规则](../../data/pilot/inbox/README.md) |
| 给域名表补依据 | [106 项复核清单](domain-review.csv) · [主表](../../pilot/domain_map.csv) · [候选表](../../pilot/domain_todo.csv) |
| 整理综述与方法引文 | [36 条 RIS 题录](references.ris) · [中文阅读笔记](../cnki-notes.md) · [历史引文核验表](../archive/application-v3/引文与证据核验表.md) |
| 核对采纳定义和标注顺序 | [第二版标注手册](../archive/application-v3/附件导出_1107/附件3_GEO标注手册第二版.md) · [现行分析步骤](../../analysis/README.md) |

## 先查哪一批网站？

2026-12-15 按现有 CSV 重新盘点。课程分析用的两张底表与仓库版本逐字节一致；保留复核思路，不再放一套原始表或课程论文。主表 218 个不同域名，另有 35 个不重叠的候选域名。候选表不参加自动评级。

[复核清单](domain-review.csv) 是供分工用的快照，每个域名只列一次，等级和核实状态照抄主表。以下按优先级分配，不是新评级：

1. **先查 39 个 A/B 级网站**。主表 A、B 级共 116 条，其中 39 条标为“未在线核实”。这些站点影响后续页面复核范围。先核对主办单位和发布主体，记下公开出处与日期。
2. **单列 6 个依据为空的条目**。5 个“待定”交团队讨论；`mp.weixin.qq.com` 要看具体账号，不能替整个平台补一个统一等级。空白不自动补成 D。此组有 1 条也标为“未在线核实”，不重复派发。
3. **再核其余 61 条**。保留原表依据，逐项补充核查结果。修改时先在私有工作副本记录原等级、建议等级、证据、复核人代号；团队确认后再更新主表和清单。

主表中 117 条带“已核实”历史标记、101 条带“未在线核实”标记。本次只做文件核对，没有在线重评。**117/218 是网站条目标记比例**，与 [19.2 万条公开引用的自动定级覆盖率](../domain-coverage-zhen.md) 分母不同。

复查时在仓库根目录用 Python 运行以下只读检查：

```python
from pathlib import Path
import csv

def read(name):
    with Path(name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

rows = read("pilot/domain_map.csv")
todo = read("pilot/domain_todo.csv")
tasks = read("docs/resources/domain-review.csv")
main = {r["主域名"] for r in rows}
other = {r["候选域名"] for r in todo}
assert len(rows) == len(main) == 218 and len(todo) == len(other) == 35
assert not main & other
pending = {r["主域名"] for r in rows if r["核实情况"] != "已核实" or not r["依据"]}
assert {r["主域名"] for r in tasks} == pending
assert len(tasks) == len(pending) == 106
print("主表、候选、待复核：", len(main), len(other), len(pending))
```

## 写综述时怎么找文献？

下载 [references.ris](references.ris) 后按 RIS 格式导入文献管理器。题录来自 2026-10-22 的两批本地材料：基础库 32 条、方法补充库 10 条。按 DOI 和规范化标题比对，合并重复的 B01、B02、B04、B05、C01、C05，保留原编号与公开定位信息，删除内部评语。31 条含 DOI，其余 5 条保留来源链接。这里做的是题录去重，定稿时请核对出版版本、页码和引文原意。

| 编号 | 条数 | 适合回答的问题 |
| --- | ---: | --- |
| A01–A08 | 8 | 平台展示、引用和吸收信息有什么区别？ |
| B01–B08 | 8 | 说法正确与引用支持怎么分开判断？ |
| C01–C09 | 9 | 受控实验怎样比较信息失真与防御方法？ |
| D01–D07 | 7 | 读者能否识别推广内容，披露位置有何影响？ |
| M01–M04 | 4 | BM25 检索、一致性、聚类抽样与选参偏差怎么处理？ |

## 旧材料与当前项目怎么对应？

- 早期标注手册、预实验排班和周报用于追溯设计。当前四平台计划按[仓库首页](../../README.md)执行，早期样本量与正式计划不相加。
- 旧采集原型保留了“没有引用”和“来源栏没有展开”的区分，已整理到操作卡。原型的页面存档、历史台账、旧命令不能直接替换现有 [collector](../../collector/README.md)。
- 申报书修订材料见[过程归档](../archive/application-v3/)，早期复核与后续修复分开看，当前问题记录见 [v0.4 复核](../review-v04.md)。历史材料里的操作指令、人员和日期不作为本轮执行计划。
