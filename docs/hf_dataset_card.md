---
license: other
license_name: yher-source-specific
license_link: https://github.com/Chris-TLC/YHer-Chemistry/blob/main/NOTICE
language: [zh]
tags: [chemistry, education, adaptive-testing, gaokao]
pretty_name: YHer Chemistry Question Bank
configs:
- config_name: items_v4
  default: true
  data_files:
  - split: train
    path: items_v4/train-00000-of-00001.parquet
- config_name: knowledge_graph
  data_files:
  - split: train
    path: knowledge_graph/train-00000-of-00001.parquet
---

# YHer Chemistry Question Bank

[GitHub](https://github.com/Chris-TLC/YHer-Chemistry) · [Project page](https://chris-tlc.github.io/YHer-Chemistry/)

上海高中化学试题与知识图谱。`items_v4` 包含完整 v4.1 题库，`knowledge_graph` 存放知识节点。题目按来源整理，诊断使用更小的审核子集。

This snapshot contains 3,329 structured items from 155 groups of Shanghai high school chemistry exams and school papers. The graph contains 135 nodes. Neither configuration includes student responses.

```python
from datasets import load_dataset
repo = 'Chris-TLC/yher-chemistry-question-bank'
items = load_dataset(repo, 'items_v4', split='train')
graph = load_dataset(repo, 'knowledge_graph', split='train')
```

## Reading the data

- `data/chemistry_v4_1_3329.jsonl` retains native nested blocks and all source fields. In Parquet, decode `stem_blocks`, `analysis_blocks` and `answer_blocks_effective` with `json.loads` to preserve mixed block types. Other fields use native columns. The configuration name stays `items_v4` for compatibility.
- `item_id` identifies one record in this snapshot. Paper and question numbers can repeat. `source_path` and `answer_source_path` are provenance references. 926 records have no separate answer source path.
- Of 2,526 reviewed items, 1,202 have `r5_serve=true`. Missing ledger entries default to false. Trusted alignment reduces the catalog to 973 items. Of the 399 that support deterministic grading, 376 remain after the student app holds back families pending review. These counts describe engineering filters. They do not measure student outcomes.
- `knowledge_graph` links nodes to prerequisites, topics and resources. `manifest.json` provides file hashes and counts.

## Rights and scope

The [project](https://github.com/Chris-TLC/YHer-Chemistry) licenses its own software under MIT. Exam questions, diagrams, answer keys, explanations and third-party media retain their respective rights. Check permissions for the material you intend to reuse. No blanket license is granted for third-party content, including the sample.
