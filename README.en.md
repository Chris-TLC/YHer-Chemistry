# YHer Chemistry

A structured question bank, knowledge graph, and adaptive diagnostic engine for Shanghai high school chemistry.

[中文](README.md) · [Project page](https://chris-tlc.github.io/YHer-Chemistry/) · [Hugging Face dataset](https://huggingface.co/datasets/Chris-TLC/yher-chemistry-question-bank) · [Technical note](docs/pages/paper/YHer-Chemistry-en.pdf) · [Pilot results (Chinese)](docs/PILOT.md) · [Development notes (Chinese)](docs/writeup/chemistry.md)

**30-second replay** · What changes when a student enters 82 instead of 8.2 mL? [Follow the next question](https://chris-tlc.github.io/YHer-Chemistry/replay.html#mole), or inspect [early stopping](https://chris-tlc.github.io/YHer-Chemistry/replay.html#redox) and [a failed verification](https://chris-tlc.github.io/YHer-Chemistry/replay.html#iron). These browser replays use the real engine with scripted answers. The interface is in Chinese.

**Pre-alpha.** Questions target final-year revision and are not filtered by grade. Ten students tried the app; five of them retested Pilot 03. Pilot 04 received engineering checks only. No learning outcomes were measured. The tool cannot replace teacher judgment.

## Run locally

Use the complete pilot archive or a Git clone. GitHub’s automatic source archives omit some data files. Install Python 3.11–3.14. The first launch needs an internet connection to install dependencies.

```bash
git clone https://github.com/Chris-TLC/YHer-Chemistry.git
cd YHer-Chemistry
```

| System | Start |
| --- | --- |
| Windows | Double-click `Start-Windows.bat`. Enable Add Python to PATH during installation. |
| macOS | Double-click `Start-Mac.command` or run `bash Start-Mac.command` from the project root. |
| Linux | Run `bash deploy/run_demo.sh` from the repository root. |

Open the [local interface](http://127.0.0.1:8700). Try 氧化还原反应 (redox reactions) with the 30-minute setting. No API key is required. The session runs offline. Optional videos require a connection. Press `Ctrl+C` to stop the server. Responses stay in `data/local_store/`.

## Data and diagnosis

The bank contains 3,329 items from 155 exam groups. The graph has 135 nodes. Of 2,526 items reviewed for usability, 1,202 passed. Of those, 973 have trusted alignment and 399 support deterministic grading. Withholding families pending review leaves 376 candidates, including prerequisites and items from closed topics. The demo offers 24 topics. See [sample items](data/samples/sample_55.jsonl) and [data notes](data/README.md).

The [selector](engine/selector.py) ranks items by expected information gain. The [model](engine/mastery.py) updates the probabilities of four states after each response: mastery, missing prerequisites, unstable reasoning and non-mastery. The [session service](core/learning/session_service.py) separates question families across diagnosis, practice and verification.

Read the approved pool from the project root.

```python
from core.data.item_bank_v4 import load_service_pool
pool = load_service_pool()
print(len(pool), next(iter(pool.values()))["group_key"])
```

With the server running, start a session and read its first question.

```python
import json, urllib.request
url = 'http://127.0.0.1:8700/api/demo/sessions'
body = {'user_id': 'demo01', 'node': '氧化还原反应', 'budget_tier': '30min', 'learning_purpose': '薄弱突破'}
req = urllib.request.Request(url, json.dumps(body).encode(), {'Content-Type': 'application/json'})
with urllib.request.urlopen(req) as res:
    print(json.load(res)['assignment']['question']['stem_text'])
```

[API reference](http://127.0.0.1:8700/docs) · [Tests and reproduction](docs/TESTING.md) · [Report archive](docs/paper/README.md)

Original software is licensed under [MIT](LICENSE). See [NOTICE](NOTICE) for exam content, diagrams, solutions and third-party media.
