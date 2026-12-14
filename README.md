# YHer Chemistry

上海高中化学结构化题库、知识图谱与自适应诊断引擎。

[English](README.en.md) · [项目页](https://chris-tlc.github.io/YHer-Chemistry/) · [Hugging Face 数据集](https://huggingface.co/datasets/Chris-TLC/yher-chemistry-question-bank) · [中文技术说明](docs/pages/paper/YHer-Chemistry-zh.pdf) · [试用记录](docs/PILOT.md) · [开发记录](docs/writeup/chemistry.md)

**30 秒看一次诊断**　[化学计量回放](https://chris-tlc.github.io/YHer-Chemistry/replay.html#mole)：配液题填 82 和 8.2，下一题有什么不同？另有[提前结束](https://chris-tlc.github.io/YHer-Chemistry/replay.html#redox)和[验证未通过](https://chris-tlc.github.io/YHer-Chemistry/replay.html#iron)两个案例。回放采用引擎模拟作答，免安装。

**Pre-alpha**　适合高三专题复习和开发者复现。不按年级筛题。10 位同学试用，其中 5 位复测了 03 版。04 版只做了工程回归。没有测量学习效果，诊断不能替代教师判断。

## 本地试用

使用完整试用包或 `git clone` 得到的仓库。GitHub 自动生成的源码压缩包会省略部分数据。安装 Python 3.11–3.14，首次启动需要联网安装依赖。

```bash
git clone https://github.com/Chris-TLC/YHer-Chemistry.git
cd YHer-Chemistry
```

| 系统 | 入口 |
| --- | --- |
| Windows | 双击 `Start-Windows.bat`。安装 Python 时勾选 Add Python to PATH。 |
| macOS | 双击 `Start-Mac.command`，或在项目目录执行 `bash Start-Mac.command`。 |
| Linux | 在项目目录执行 `bash deploy/run_demo.sh`。 |

打开 [本地页面](http://127.0.0.1:8700)，选择「氧化还原反应」和「30 分钟」。无需 API Key。核心流程离线运行，外部视频按需访问。按 `Ctrl+C` 停止服务。作答记录保存在本机 `data/local_store/`。

## 数据与诊断

155 组试卷整理为 3,329 道题，知识图谱包含 135 个节点。2,526 道题进入可用性审核，1,202 道通过，其中 973 道有可信对齐。399 道支持确定性判分，暂停待核题族后剩 376 道候选，含前置题和未开放专题的题。当前开放 24 个知识点。见[题目样例](data/samples/sample_55.jsonl)和[数据说明](data/README.md)。

[选题器](engine/selector.py)用预期信息增益选择下一题。[诊断模型](engine/mastery.py)根据作答更新四种状态的概率，分别对应已掌握、前置知识欠缺、推理不稳定和未掌握。[会话服务](core/learning/session_service.py)按题族隔离诊断、练习和验证。

在项目根目录读取通过审核的题目。

```python
from core.data.item_bank_v4 import load_service_pool
pool = load_service_pool()
print(len(pool), next(iter(pool.values()))["group_key"])
```

服务启动后，新建一次本地诊断并读取首题。

```python
import json, urllib.request
url = 'http://127.0.0.1:8700/api/demo/sessions'
body = {'user_id': 'demo01', 'node': '氧化还原反应', 'budget_tier': '30min', 'learning_purpose': '薄弱突破'}
req = urllib.request.Request(url, json.dumps(body).encode(), {'Content-Type': 'application/json'})
with urllib.request.urlopen(req) as res:
    print(json.load(res)['assignment']['question']['stem_text'])
```

[接口文档](http://127.0.0.1:8700/docs) · [测试和复现](docs/TESTING.md) · [历版报告](docs/paper/README.md)

项目原创代码采用 [MIT](LICENSE)。试题、插图、答案、解析和第三方视频资料的权利说明见 [NOTICE](NOTICE)。
