# What was tested

| What | Result |
|---|---|
| `tests/test_plugin.py`: the code of the EOS service with a fake engine, a fake model, a fake RAGFlow, and EOS failures (down, broken replies, unknown action) | 29 of 29 passed, 26 December 2026 |
| A real RAGFlow 1.1.0 chat with EOS 1.11.1 and a real language model, one test document, one question in four modes: EOS, Think deeper, Online check, EOS off | all four answered as expected, 26 December 2026 |

Screenshots of a real RAGFlow are in `screenshots/`. They were taken on 25 December 2026 with a fake engine behind EOS, so their judgements are only examples.

## Not tested

- RAGFlow versions other than 1.1.0.
- A RAGFlow with many users and large datasets.

## Run the tests again

    pip install httpx pytest
    python -m pytest tests -q

Without the code of the EOS service most tests are skipped. With it, and with its Python packages installed:

    EOS_SOURCE=/path/to/eos/service python -m pytest tests -q

`tests/live_ragflow*.py` and `tests/screenshots.mjs` need a running RAGFlow of your own. They use the environment variables `RF` (address), `SECRETS` (file with `TEST_PASSWORD` and `PLUGIN_KEY`), `STATE` (file where they keep their state) and `EOS_ENV` (the `eos.env` of the plugin).

## 27 December 2026: new fields of EOS
Parts of the question without an answer, suggestion, exception, required check that did not run, sentence not sent online, old text kept until the last piece of a document is in: all tested without network, with the shared cases. The shared Python client was also run on a real EOS that has these fields. Later the same day, with a test build of EOS 1.14 that sends them: inside a real RAGFlow 1.1.0, with real models: On, Think deeper, Online check and Off, a true answer accepted in the first three, Off said as not checked.

## 28 December 2026: the original file
The file goes with the passages (PDF, HTML, Markdown); an older EOS, a file too large, of another kind or that cannot be downloaded leaves the text alone and never stops the loading: tested without network.

## 28 December 2026: two versions of a document, an exception left out

A sentence that is true only in the older version of a document is shown as not confirmed, with the reason. An answer that leaves out an exception of the source is shown with a warning and with what it leaves out. Tested without network, with the shared cases.
