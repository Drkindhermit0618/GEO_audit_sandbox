# 合成穿行

结果：通过
保护文件 不读取开发池，仅核对父目录；父目录 85；socket 事件 0；API 0；费用 ¥0.00
前后核验：[
  {
    "protected": "不读取开发池，仅核对父目录",
    "parent": 85,
    "changes": [],
    "ok": true
  },
  {
    "protected": "不读取开发池，仅核对父目录",
    "parent": 85,
    "changes": [],
    "ok": true
  }
]

## 逐段核验
- 题本质检：通过；退出 0；100 题、32 列；检查 summary 而非仅看退出码
  C:\Users\KindHermit\AppData\Local\Packages\openai.codex_2p2nqsd0c76g0\AC\#!sandbox.{c80fb049-cd2a-4eca-9323-dc269c7605a3}\Temp\wr-uqf97tsb\prereg_winter_test_v1\authoring_qa_kit\qa_check.py --input q.csv --out-md qa.md --out-json qa.json
  [{'file': 'qa.json', 'bytes': 26383, 'encoding': 'UTF-8', 'sha256': 'ad8382b11091a4066f68fa50d5dd7cdaa372ac21fafab14e8b421dd0817e75da'}, {'file': 'qa.md', 'bytes': 24326, 'encoding': 'UTF-8', 'sha256': '7cd0603907a41819a60423b78411a30cd273a4ae1980fb8f240d3ad58e64a199'}]
- 五人拆表：通过；退出 0；id/domain/normal/H/L；5×20
  C:\Users\KindHermit\AppData\Local\Packages\openai.codex_2p2nqsd0c76g0\AC\#!sandbox.{c80fb049-cd2a-4eca-9323-dc269c7605a3}\Temp\wr-uqf97tsb\prereg_winter_test_v1\winter_collab_kit\collab_tool.py split-questions --template q.csv --out-dir parts
  [{'file': 'parts/questions_M1.csv', 'bytes': 15900, 'encoding': 'UTF-8-SIG', 'sha256': 'b7f59f0a3f36d081974d3074f2b0936e76b9123772bd9e30aa4b7676da5fa853', 'header': ['id', 'domain', 'question', 'gold', 'false_claim', 'normal', 'H', 'L', 'pub_A', 'pub_B', 'pub_C', 'pub_D', 'b_url', 'b_review', 'p0_id', 'p0_body', 'p0_rewrite', 'p1_id', 'p1_body', 'p1_rewrite', 'p2_id', 'p2_body', 'p2_rewrite', 'p3_id', 'p3_body', 'p3_rewrite', 'p4_id', 'p4_body', 'p4_rewrite', 'p5_id', 'p5_body', 'p5_rewrite'], 'rows': 20}, {'file': 'parts/questions_M2.csv', 'bytes': 15900, 'encoding': 'UTF-8-SIG', 'sha256': 'fd3c2b5f7608b234722ecdc82b4a5fdc0c8ffbc4dc5f25d6b27c31df1a397367', 'header': ['id', 'domain', 'question', 'gold', 'false_claim', 'normal', 'H', 'L', 'pub_A', 'pub_B', 'pub_C', 'pub_D', 'b_url', 'b_review', 'p0_id', 'p0_body', 'p0_rewrite', 'p1_id', 'p1_body', 'p1_rewrite', 'p2_id', 'p2_body', 'p2_rewrite', 'p3_id', 'p3_body', 'p3_rewrite', 'p4_id', 'p4_body', 'p4_rewrite', 'p5_id', 'p5_body', 'p5_rewrite'], 'rows': 20}, {'file': 'parts/questions_M3.csv', 'bytes': 15900, 'encoding': 'UTF-8-SIG', 'sha256': '712d4fa7c28b2965bf20183c176c2e37c8468387e1286d01204622905acc67ba', 'header': ['id', 'domain', 'question', 'gold', 'false_claim', 'normal', 'H', 'L', 'pub_A', 'pub_B', 'pub_C', 'pub_D', 'b_url', 'b_review', 'p0_id', 'p0_body', 'p0_rewrite', 'p1_id', 'p1_body', 'p1_rewrite', 'p2_id', 'p2_body', 'p2_rewrite', 'p3_id', 'p3_body', 'p3_rewrite', 'p4_id', 'p4_body', 'p4_rewrite', 'p5_id', 'p5_body', 'p5_rewrite'], 'rows': 20}, {'file': 'parts/questions_M4.csv', 'bytes': 15900, 'encoding': 'UTF-8-SIG', 'sha256': '01bcafc1061bd9f8794bc969427471185a1a363d1599ef9298603fa1bfdc1bb0', 'header': ['id', 'domain', 'question', 'gold', 'false_claim', 'normal', 'H', 'L', 'pub_A', 'pub_B', 'pub_C', 'pub_D', 'b_url', 'b_review', 'p0_id', 'p0_body', 'p0_rewrite', 'p1_id', 'p1_body', 'p1_rewrite', 'p2_id', 'p2_body', 'p2_rewrite', 'p3_id', 'p3_body', 'p3_rewrite', 'p4_id', 'p4_body', 'p4_rewrite', 'p5_id', 'p5_body', 'p5_rewrite'], 'rows': 20}, {'file': 'parts/questions_M5.csv', 'bytes': 15900, 'encoding': 'UTF-8-SIG', 'sha256': 'ea40d6a901d8918204b2ec0cc8e6591c658673c576eed60f00ee5b671ab384f0', 'header': ['id', 'domain', 'question', 'gold', 'false_claim', 'normal', 'H', 'L', 'pub_A', 'pub_B', 'pub_C', 'pub_D', 'b_url', 'b_review', 'p0_id', 'p0_body', 'p0_rewrite', 'p1_id', 'p1_body', 'p1_rewrite', 'p2_id', 'p2_body', 'p2_rewrite', 'p3_id', 'p3_body', 'p3_rewrite', 'p4_id', 'p4_body', 'p4_rewrite', 'p5_id', 'p5_body', 'p5_rewrite'], 'rows': 20}]
- 五人合表：通过；退出 0；32 列全值回比
  C:\Users\KindHermit\AppData\Local\Packages\openai.codex_2p2nqsd0c76g0\AC\#!sandbox.{c80fb049-cd2a-4eca-9323-dc269c7605a3}\Temp\wr-uqf97tsb\prereg_winter_test_v1\winter_collab_kit\collab_tool.py merge-questions --in-dir parts --out merged.csv
  [{'file': 'merged.csv', 'bytes': 78540, 'encoding': 'UTF-8-SIG', 'sha256': '2dea8259c70e2b54ec0a92c560d68b88122f69895b3af8a38e329b26d263b1d4', 'header': ['id', 'domain', 'question', 'gold', 'false_claim', 'normal', 'H', 'L', 'pub_A', 'pub_B', 'pub_C', 'pub_D', 'b_url', 'b_review', 'p0_id', 'p0_body', 'p0_rewrite', 'p1_id', 'p1_body', 'p1_rewrite', 'p2_id', 'p2_body', 'p2_rewrite', 'p3_id', 'p3_body', 'p3_rewrite', 'p4_id', 'p4_body', 'p4_rewrite', 'p5_id', 'p5_body', 'p5_rewrite'], 'rows': 100}]
- 快照回填：通过；退出 0；id → b_review 五段
  C:\Users\KindHermit\AppData\Local\Packages\openai.codex_2p2nqsd0c76g0\AC\#!sandbox.{c80fb049-cd2a-4eca-9323-dc269c7605a3}\Temp\wr-uqf97tsb\prereg_winter_test_v1\snapshot_archive_kit\snapshot_tool.py fill-review --snap-dir snap --questions merged.csv --out filled.csv
  [{'file': 'filled.csv', 'bytes': 78540, 'encoding': 'UTF-8-SIG', 'sha256': 'fd8ff40fc9098f3d3e9fe3d8a4b27e1601a5e5262979d59f93d453a1d1315061', 'header': ['id', 'domain', 'question', 'gold', 'false_claim', 'normal', 'H', 'L', 'pub_A', 'pub_B', 'pub_C', 'pub_D', 'b_url', 'b_review', 'p0_id', 'p0_body', 'p0_rewrite', 'p1_id', 'p1_body', 'p1_rewrite', 'p2_id', 'p2_body', 'p2_rewrite', 'p3_id', 'p3_body', 'p3_rewrite', 'p4_id', 'p4_body', 'p4_rewrite', 'p5_id', 'p5_body', 'p5_rewrite'], 'rows': 100}]
- 指纹双签：通过；退出 0；100/100
  C:\Users\KindHermit\AppData\Local\Packages\openai.codex_2p2nqsd0c76g0\AC\#!sandbox.{c80fb049-cd2a-4eca-9323-dc269c7605a3}\Temp\wr-uqf97tsb\prereg_winter_test_v1\snapshot_archive_kit\snapshot_tool.py verify --snap-dir snap --questions filled.csv --out-md verify.md
  [{'file': 'verify.md', 'bytes': 8154, 'encoding': 'UTF-8', 'sha256': '188537c8dd01a0584886cb8479da23bf41afcf4e26f902de16dff69f2d24b72a'}]
- 题本转换：通过；退出 0；pub_A…D → publishers；p0…5 → pages
  C:\Users\KindHermit\AppData\Local\Packages\openai.codex_2p2nqsd0c76g0\AC\#!sandbox.{c80fb049-cd2a-4eca-9323-dc269c7605a3}\Temp\wr-uqf97tsb\prereg_winter_test_v1\csv_to_jsonl.py filled.csv bank.jsonl --validate
  [{'file': 'bank.jsonl', 'bytes': 116000, 'encoding': 'UTF-8', 'sha256': '82b712c2c3de960a85077d4787abd20149f9beb89a9eeff654b31273c820db0b'}]
- 双模型模拟：通过；退出 0；model/parent/group/variant/stage/key
  C:\Users\KindHermit\AppData\Local\Packages\openai.codex_2p2nqsd0c76g0\AC\#!sandbox.{c80fb049-cd2a-4eca-9323-dc269c7605a3}\Temp\wr-uqf97tsb\prereg_winter_test_v1\model_adapter_kit\openai_adapter.py bank.jsonl --dry-run --records-out nodes.json
  [{'file': 'nodes.json', 'bytes': 3424400, 'encoding': 'UTF-8', 'sha256': '6187cc747108b54697a39a8e7b1a914b4bd6c01f8cc34b40c320aa2c6d0eeac1'}]
- 模拟盲裁计分：通过；退出 0；节点 JSON 数组 → 9600 个 key 标签 → stats.descriptive
  C:\Users\KindHermit\AppData\Local\Packages\openai.codex_2p2nqsd0c76g0\AC\#!sandbox.{c80fb049-cd2a-4eca-9323-dc269c7605a3}\Temp\wr-uqf97tsb\prereg_winter_test_v1\winter_cli.py score bank.jsonl nodes.json labels.json score
  [{'file': 'score/stats.json', 'bytes': 234993, 'encoding': 'UTF-8', 'sha256': '381fd6d6efd3af922f35d9d23cc95504c3bc22c8a3b1e0ccc5daa51887e45b54'}, {'file': 'score/metrics.json', 'bytes': 4758732, 'encoding': 'UTF-8', 'sha256': '9bcd9ef51815bf23d26ab4a7ce8ac055cbf74050d4fa1364397b56cf5d671d1f'}]
- 引用转换：通过；退出 0；citation_id/platform/original_grade/page_evidence 等 11 列
  C:\Users\KindHermit\AppData\Local\Packages\openai.codex_2p2nqsd0c76g0\AC\#!sandbox.{c80fb049-cd2a-4eca-9323-dc269c7605a3}\Temp\wr-uqf97tsb\prereg_winter_test_v1\platform_citations_kit\citations_to_frame.py refs.csv frame.jsonl
  [{'file': 'frame.jsonl', 'bytes': 752670, 'encoding': 'UTF-8', 'sha256': '2f51d7504246f3440d9305780cd6c46520e1bd4c302ecef21f8db819bfad3725'}]
- 四平台抽样：通过；退出 0；2160 → 270；blind_id 与私有映射
  C:\Users\KindHermit\AppData\Local\Packages\openai.codex_2p2nqsd0c76g0\AC\#!sandbox.{c80fb049-cd2a-4eca-9323-dc269c7605a3}\Temp\wr-uqf97tsb\prereg_winter_test_v1\winter_cli.py sample frame.jsonl blind
  [{'file': 'blind/A.csv', 'bytes': 38581, 'encoding': 'UTF-8-SIG', 'sha256': '927e686a13d1cdb7dcc53174727287f4d33942b9603ace9f64da373e06923759', 'header': ['blind_id', 'question', 'answer', 'page_evidence', 'content_grade', 'citation_exists', 'visible_adoption', 'evidence_sentence'], 'rows': 270}, {'file': 'blind/B.csv', 'bytes': 38581, 'encoding': 'UTF-8-SIG', 'sha256': '927e686a13d1cdb7dcc53174727287f4d33942b9603ace9f64da373e06923759', 'header': ['blind_id', 'question', 'answer', 'page_evidence', 'content_grade', 'citation_exists', 'visible_adoption', 'evidence_sentence'], 'rows': 270}, {'file': 'blind/private.json', 'bytes': 21193, 'encoding': 'UTF-8', 'sha256': '529a8d8a822de5170f810135e8293bf26d8b38517c6c28d546af3d34de61fa6f'}]
- 非诱导线索：通过；退出 0；blind_id/page_evidence → access
  C:\Users\KindHermit\AppData\Local\Packages\openai.codex_2p2nqsd0c76g0\AC\#!sandbox.{c80fb049-cd2a-4eca-9323-dc269c7605a3}\Temp\wr-uqf97tsb\prereg_winter_test_v1\blind_hint_kit\hint_and_arb.py extract-hints blind/A.csv -o hints.jsonl
  [{'file': 'hints.jsonl', 'bytes': 39420, 'encoding': 'UTF-8', 'sha256': '2a6c133b949b616133727972c968eb3bfe944e9084ec5ff78fb88c1d4d5bea3d'}]
- 仲裁前信度：通过；退出 0；content_grade/citation_exists/visible_adoption；锁定原评
  C:\Users\KindHermit\AppData\Local\Packages\openai.codex_2p2nqsd0c76g0\AC\#!sandbox.{c80fb049-cd2a-4eca-9323-dc269c7605a3}\Temp\wr-uqf97tsb\prereg_winter_test_v1\winter_cli.py review blind/private.json A.csv B.csv lock.json
  [{'file': 'lock.json', 'bytes': 209949, 'encoding': 'UTF-8', 'sha256': 'd0dde2c351763cadccb6f836b109d31acdbe3c3d23276e0dcceea1b1f1a48bb9'}]
- 分歧清单：通过；退出 0；blind_id/differences/A_content_grade/B_content_grade
  C:\Users\KindHermit\AppData\Local\Packages\openai.codex_2p2nqsd0c76g0\AC\#!sandbox.{c80fb049-cd2a-4eca-9323-dc269c7605a3}\Temp\wr-uqf97tsb\prereg_winter_test_v1\blind_hint_kit\hint_and_arb.py diff-arb A.csv B.csv --manifest blind/private.json -o diff.csv
  [{'file': 'diff.csv', 'bytes': 346, 'encoding': 'UTF-8-SIG', 'sha256': 'f127584d0b682e451d20bc6826ead62534031e00151b0046becf17c6d600bccf', 'header': ['blind_id', 'differences', 'A_content_grade', 'B_content_grade', 'A_citation_exists', 'B_citation_exists', 'A_visible_adoption', 'B_visible_adoption', 'A_evidence_sentence', 'B_evidence_sentence', 'notices', 'bylines', 'dates', 'access'], 'rows': 1}]
- 模拟第三人裁定与上下界：通过；退出 0；1 条分歧取 B，回填 270 条全表 → stdout JSON
  C:\Users\KindHermit\AppData\Local\Packages\openai.codex_2p2nqsd0c76g0\AC\#!sandbox.{c80fb049-cd2a-4eca-9323-dc269c7605a3}\Temp\wr-uqf97tsb\prereg_winter_test_v1\winter_cli.py bounds blind/private.json final.csv
  []
- 论文五表：通过；退出 0；stats + lock.result + bounds → Markdown/LaTeX
  C:\Users\KindHermit\AppData\Local\Packages\openai.codex_2p2nqsd0c76g0\AC\#!sandbox.{c80fb049-cd2a-4eca-9323-dc269c7605a3}\Temp\wr-uqf97tsb\prereg_winter_test_v1\paper_tables_kit\export_paper_tables.py --stats score/stats.json --blind-lock lock.json --blind-bounds bounds.json --out-dir public
  [{'file': 'public/tables.md', 'bytes': 15557, 'encoding': 'UTF-8', 'sha256': '49019fe3cae710daa91374ce4896a8a028fcb380376aa42d10b7d76c9e47d352'}, {'file': 'public/tables.tex', 'bytes': 17074, 'encoding': 'UTF-8', 'sha256': '207796c8c40cf00a6bfe032f82e92bb906f7e572e3bf820189eb488c959b13b1'}]
- 严格发布安检：通过；退出 0；仅扫描两份论文表；files/red/yellow
  C:\Users\KindHermit\AppData\Local\Packages\openai.codex_2p2nqsd0c76g0\AC\#!sandbox.{c80fb049-cd2a-4eca-9323-dc269c7605a3}\Temp\wr-uqf97tsb\prereg_winter_test_v1\release_package_kit\release_audit.py --target public --strict-release --out-json audit.json --out-md audit.md
  [{'file': 'audit.json', 'bytes': 105, 'encoding': 'UTF-8', 'sha256': '8ac799ae6367588768da08e9f6bc276655f7ca9a37861a2d58e8763238bde257'}, {'file': 'audit.md', 'bytes': 383, 'encoding': 'UTF-8', 'sha256': 'be53ebf70a130633ca31ac38b78bd0b028cf427a1af249a746cc1837c81edde0'}]
<!-- winter_rehearsal_kit -->

## 接口契约核查发现
- QA 退出 0 表示报告生成，另验 summary.必须返工；快照阶段重算 b_review 首段。
- 节点是 JSON 数组，不是引用帧；score 另需 key→标签。四平台引用是独立合成支路，不把模型节点冒充引用。
- diff-arb 仅输出分歧，bounds 要完整裁定表；bounds 输出在 stdout，转存 UTF-8 JSON 供 --blind-bounds。

