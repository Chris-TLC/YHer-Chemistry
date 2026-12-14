# Data Assets

当前服务读取 **v4.1**。完整题库保留所有 3,329 行。诊断另按质量和判分条件筛选。权利范围见 [NOTICE](../NOTICE)。

The current local catalog reads v4.1. See the [55-item sample](samples/), [source and filter notes](#sources-and-filters) and [candidate dataset card](../docs/hf_dataset_card.md). The [Hugging Face dataset](https://huggingface.co/datasets/Chris-TLC/yher-chemistry-question-bank) may differ from the local export.

## File manifest

| File | Size | Description |
|---|---|---|
| `item_bank/v4/chemistry_v4_3329.jsonl` | 20 MB / 3,329 items | Historical v4 snapshot |
| `item_bank/v4/chemistry_v4_1_3329.jsonl` | 20 MB / 3,329 items | Current service source, v4.1 |
| `item_bank/chemistry_v3_6695.jsonl` | 6,438 rows | Historical metadata used for alignment |
| `item_bank/v4/usability_r5_v1.jsonl` | 660 KB / 2,526 rows | **R5 usability whitelist**: per-item service permission (1,202 items serviceable) |
| `item_bank/v4/service_exclusions.jsonl` | 4 KB | Permanent exclusion list for items unrecoverable at the source |
| `item_bank/v4/ws2_asset_transcripts_v1.jsonl` | 8.8 MB / 10,102 rows | Figure-asset transcriptions (formulas → LaTeX, illustrations → structured descriptions) |
| `item_bank/v4/ws2_media_ref_map_v1.jsonl` | 3.0 MB / 13,171 rows | Media references in items → asset hash mapping |
| `item_bank/v4/ws2_omml_latex_cache_v1.jsonl` | 196 KB / 1,561 entries | OMML→LaTeX pre-conversion cache (`katex_ok` on 1,559 / 99.9%) |
| `knowledge_graph_150.jsonl` + `_enriched.jsonl` | 360 KB + 680 KB | 135-node chemistry knowledge graph (prerequisites, question types, exam points, video recommendations) |
| `raw_papers/shanghai_all.jsonl` | 5.9 MB | Raw item-slicing output (6,083 items, noisy and uncleaned; provenance only) |
| `samples/` | 55 items | Deterministic readable sample from the R5 whitelist (with schema notes) |

## Schema (v4, block-level)

One item object per line:

```
{
  "item_id":        "sha1-derived; the downstream unique key",
  "group_key":      "paper identifier (e.g. 2023 上海高考化学卷)",
  "section_num":    "section number within the paper",
  "q_num":          "question number within the paper",
  "local_question_id": "local count within the group",
  "source_path":    "relative path of the source Word/PDF document",
  "answer_source_path": "source of the answer key (may differ from the stem source)",
  "schema_version": "ws3_schema_v4_candidate_1",
  "service_eligible": true/false,
  "answer_available": true/false,
  "analysis_blocks": [{"para":[{"type":"text","text":"solution..."}]}],
  "answer_blocks_effective": [{"para":[{"type":"text","text":"A"}]}],
  "quality_flags": [],
  "rubric": [{"point_id","desc","keywords","must_have","score","kg_node"}],
  "alignment": {...},        # alignment info inherited from v3
  "answer_verification": {...},  # answer-credibility verdict (e.g. 0.89; from the v3.4 pipeline)
  "kg_nodes": [...],         # linked knowledge-graph nodes
  "knowledge_points": [...]
}
```

**Block types** (`para[].type`): `text` / `latex` / `omml` (WMF images; the LaTeX lives in `ws2_omml_latex_cache`) / `image` (asset hash) / `table`.

## Sources and filters

| Source directory | Groups | Items |
| --- | ---: | ---: |
| Shanghai gaokao exams | 18 | 537 |
| Mock exams | 129 | 2,546 |
| Other high school papers | 8 | 246 |

The 6,083 raw slices and the v4.1 Word extraction come from different pipelines. Use `item_id` within this snapshot. Paper, section and question numbers can repeat. `source_path` identifies the original file. 926 rows have no separate `answer_source_path`. This field alone cannot establish whether an answer is correct.

Of 3,329 records, 2,526 appear in the R5 review ledger. `load_service_pool()` returns the 1,202 allowed rows. Missing decisions default to excluded. The catalog retains 973 trusted alignments across 963 families, with deterministic grading available for 399 items. `ItemCatalog.from_default_data().for_study()` holds back families pending review, leaving 376 deterministic candidates. The demo opens 24 nodes with at least five independent deterministic families each.

## Local export

From the repository root, choose a new output directory for each run. The sample needs only Python. The full build also needs `pyarrow`.

```bash
python3 scripts/make_hf_dataset.py --sample-only --output dist/sample-v4.1
python3 scripts/make_hf_dataset.py --build --output dist/hf-v4.1
```

The full build writes JSONL, a checksum manifest and separate `items_v4` and `knowledge_graph` Parquet configurations. The [dataset card](../docs/hf_dataset_card.md) documents the JSON-encoded block columns. Both commands run locally without uploading files. Check permissions for the intended use before redistributing source material, including samples. The MIT license covers original software and processing scripts.
