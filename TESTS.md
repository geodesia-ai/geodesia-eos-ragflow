# What was tested

| What | Result |
|---|---|
| `tests/test_plugin.py`: the code of the EOS service with a fake engine, a fake model, a fake RAGFlow, and EOS failures (down, broken replies, unknown action) | 25 of 25 passed, 26 December 2026 |
| A real RAGFlow 1.1.0 chat with EOS 1.11.0 and a real language model, one test document, one question in four modes: EOS, Think deeper, Online check, EOS off | all four answered as expected, 26 December 2026 |

Screenshots of a real RAGFlow are in `screenshots/`. They were taken on 25 December 2026 with a fake engine behind EOS, so their judgements are only examples.

## Not tested

- RAGFlow versions other than 1.1.0.
- A RAGFlow with many users and large datasets.

## Run the tests again

    pip install httpx pytest
    python -m pytest tests -q

Without the code of the EOS service only 2 tests run and 23 are skipped. With it, and with its Python packages installed:

    EOS_SOURCE=/path/to/eos/service python -m pytest tests -q

`tests/prova_ragflow*.py` and `tests/schermate.mjs` need a running RAGFlow of your own. They use the environment variables `RF` (address), `SEGRETI` (file with `TEST_PASSWORD` and `PLUGIN_KEY`), `STATO` (file where they keep their state) and `EOS_ENV` (the `eos.env` of the plugin).
