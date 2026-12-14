# Testing

## Pilot 04 · reproduce from a full Git clone

Use the demo environment with `requirements-demo.txt` installed. The first command regenerates three synthetic sessions and a comparison branch in memory, then compares them to the static viewer. No student store, browser service or API key is required.

```bash
python -B scripts/build_web_replays.py --check
python -B -m demo.synthetic_scenarios.validate
python -B -m demo.synthetic_scenarios.replay --output /tmp/yher-synthetic-check
node --test tests/test_study_text.cjs
```

To refresh the viewer after a reviewed change, omit `--check` and open `docs/pages/replay.html`. The question summaries and commentary are editorial. The choices, scoring events, state weights and outcomes come from `SessionService`. Review the captions and technical notes whenever the paths change.

Use unused output paths for the following local builds. The optional mirror build requires PyArrow; it does not publish anything.

```bash
python -B deploy/build_trial.py deploy/materials YHer-Chemistry-Pilot-04.zip
python -B scripts/make_hf_dataset.py --build --output dist/hf-v4.1
```

The pilot archive includes the runtime bank. Automatic GitHub source archives omit it via `.gitattributes`. See [technical note sources](paper/README.md) and [third-party rights](../NOTICE).

## Full suite and historical assets

```bash
python3 -m venv .venv-pub
.venv-pub/bin/pip install -r requirements-dev.txt -r requirements-demo.txt pyarrow
.venv-pub/bin/python -m pytest            # markers and config come from pytest.ini
```

- Use a full Git clone on `main`, not a source archive or shallow clone. The historical simulation checks read commits and compare their contents.
- Seven checks also failed on the pre-pilot snapshot `6148b54` without historical data: one block-renderer baseline, three cross-node ion checks, one confirmatory census and two legacy tutor lookups. They depend on visual assets, a census summary, curated exam patterns or earlier quality data not shipped in the Git clone. The pilot uses a different runtime catalog. Do not lower a baseline or infer approval from a missing file.
- Two legacy tests have conflicting directory assumptions on macOS. Run `tests/test_llm_stress.py` under `/tmp`; for the rest use `--ignore=tests/test_llm_stress.py` and a fresh `--basetemp` outside `/tmp`. Pytest clears the chosen base directory, so never point it at an existing data directory.
- No paid external calls: the default run skips tests marked `paid` (live-provider, network, or remote-store tests) via `-m "not paid"`.
- `faiss` has no wheel for some interpreters: the retrieval layer treats it as optional (`FAISS_AVAILABLE` fallback), and vector-retrieval tests skip themselves when faiss is absent. On Python 3.11/3.12, `faiss-cpu` installs normally and the coverage is fuller.

## Engine contracts (no large data needed)

```bash
.venv-pub/bin/python -m pytest tests/test_mastery.py tests/test_selector.py \
  tests/test_planner.py tests/test_recommender.py tests/test_memory.py \
  tests/test_event_log.py -q
```

## Paid / network tests (excluded by default)

```bash
PYTHONDONTWRITEBYTECODE=1 .venv-pub/bin/python -B -m pytest -q --timeout=120 \
  --override-ini="addopts="
```

This runs live-provider tests and incurs API cost; it is not part of the public CI baseline.
