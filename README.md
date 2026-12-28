<p align="center">
  <a href="https://www.geodesia.ai"><img src="https://raw.githubusercontent.com/geodesia-ai/geodesia-eos-ragflow/main/assets/banner.png" alt="Geodesia EOS for RAGFlow: every sentence of an AI answer, checked against your documents" width="100%"></a>
</p>

<p align="center">
  <a href="https://www.geodesia.ai"><img src="https://img.shields.io/badge/website-www.geodesia.ai-0b1b3a?style=for-the-badge" alt="www.geodesia.ai"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/plugin_licence-Apache_2.0-e8b756?style=for-the-badge" alt="Apache 2.0"></a>
</p>

## What is Geodesia EOS?

**EOS, the Epistemic Operating System**, is self-hosted software that stands between your AI assistant and its user. An assistant can sound sure and be wrong: a value taken from a similar product, a rule from the wrong article, a fact that is not in your documents at all. EOS checks the answer before anyone relies on it.

| Step | What EOS does |
|---|---|
| Before the answer | Says whether the passages found are enough, and what to search for |
| After the answer | Judges every sentence: **supported**, **contradicted** or **not in your documents**, with the source |
| When something is wrong | Has the answer rewritten, then checks it again |
| For the record | Can keep a signed receipt of each check |

It works with any language model and runs on your own server, so your documents stay with you. This repository is the **RAGFlow** integration. It needs a running EOS service.

**Learn more at [www.geodesia.ai](https://www.geodesia.ai).**

---

# Geodesia EOS for RAGFlow

Every answer of your RAGFlow chat or agent is checked by Geodesia EOS, sentence by sentence, against your documents.
One small container next to RAGFlow. No change to RAGFlow's code, images or nginx. Tested with **RAGFlow v1.1.0**.

## Install

You need: a running EOS service and its key, an OpenAI-compatible language model, RAGFlow started with its official docker compose.

1. Copy this folder to `ragflow/docker/eos`.
2. `cp eos/eos.env.example eos/eos.env` and fill `EOS_URL`, `EOS_KEY`, `LLM_URL`, `LLM_KEY`, `PLUGIN_KEY` (a password you choose).
3. In RAGFlow: avatar > API, create an API key and put it in `RAGFLOW_KEY`.
4. From `ragflow/docker`:

       docker compose -f docker-compose.yml -f eos/docker-compose.eos.yml up -d --build eos-plugin

5. In RAGFlow: Model providers > **OpenAI-API-Compatible**, add an instance:
   - Base URL `http://eos-plugin:8780/v1`
   - API key: your `PLUGIN_KEY`
   - Model name: **the name your model server uses**, type chat, with its max tokens
6. In your chat (or Agent node) choose that model. Done.

`docker logs <project>-eos-plugin-1` prints a warning at start if EOS, the key or RAGFlow cannot be reached.

Recommended chat system prompt, so that the plugin finds the retrieved passages exactly (the default prompt works too):

    Answer using only the sources below.
    <sources>
    {knowledge}
    </sources>

## In the chat

Each answer starts with **With EOS** and its buttons, followed by the answer, *Was there enough information?*,
*What EOS corrected in the first draft* and the report, with the buttons *Open the panel with the sources* and *Open the graph*.

- **Turn EOS off / Think deeper**: the button opens a small confirmation page; then press *Regenerate* or ask the next question.
  The choice stays for that conversation. You can also start a question with `without eos:`, `with eos:` or `think deeper:`.
- **Search buttons** open the EOS Chat page with the search already written.
- To fix the mode for a chat, add the model also as `name@deep` or `name@off`, with `EOS_CHAT_SWITCH=false` to hide the buttons.

## True, but for another case

With EOS on, every accepted sentence is read once more together with the question. A sentence that the document does say, but about another product, patient, rule or condition, is shown as not verified, and the report says what it holds for when EOS can tell. This reading needs EOS 1.8 or newer. It can also stop a few true sentences: in our own small test, labelled by an AI, EOS accepted 83 true sentences out of 89 without it and 78 with it, while the sentences about another case that got through went from 15 to 5 out of 34.

## What EOS says beside the outcome

With a recent EOS the report also says:
- **The answer does not cover the whole question:** you asked two things and the answer has only one. It is not delivered as verified, and the part without an answer is named.
- **⚠️ The source adds…:** the sentence is right, but the source has an exception that the answer does not mention.
- **💡 The document gives…:** the value that the document has instead of the wrong one. It is a suggestion to check, not a verification.
- **A check that your rules require could not run:** the answer is not delivered as verified.
- **🔒 Not sent online:** the online check found private data (an e-mail address, a phone number, a key, a term on your list) and kept the sentence inside.

An older EOS does not say these things, and everything else works as before.

## The clean context

Before the model reads them, EOS takes out of the passages found those that are **repeated** or carry **hidden instructions**, and says which and why in the answer. The other citation numbers do not change.

- EOS decides, not the plugin. It needs EOS 1.12 or later: with an earlier one, or if EOS does not reply, nothing is taken out and `context_cleaned` is false.
- Passages that are off topic stay. Taking them out did not make the answers better in our test: out of 400 questions 19 answers got better and 24 got worse, read blind by an AI.
- A passage on the same subject but about another case (for example the dose for children when the question is about adults) counts as on topic. The check of the answer looks at that.

## Online check

**Online check** is a second look on the web, after the check on your documents. It needs EOS 1.10 with the online check switched on by its administrator.

- **References:** each entry of a bibliography is looked up in OpenAlex and Crossref: whether it exists, whether authors and year match, whether the article was retracted.
- **Sentences:** each one is searched on the web, and the same model that reads your documents reads the pages found.

It never changes the check on your documents. "Not found" and "not confirmed" do not mean false. If it fails, or EOS does not have it, the answer says so and keeps its outcome.

**What leaves your network:** only the question and the answer go to EOS; EOS sends to the web the references and search words made from the sentences and the question. Your documents are never sent. Each result lists exactly what was sent.

**In the chat:** the button **☐ Online check** next to *Think deeper* (they are independent), or start a question with `online check:`, or use the model `name@online` / `name@deep-online`. The result is under the report, and in the sources panel. When the draft is rewritten, only the rewritten answer is looked up. With EOS off nothing is looked up.

The administrator sets `ONLINE_CHECK`: `choose` (default) leaves it to the person, `always` checks every answer, `never` forbids it for everyone. With `always` and `never` there is no button. Any other value stops the plugin at start with a clear message.

## Pages

`http://127.0.0.1:8780` : Chat (with / without / side by side), Knowledge (graph), Lab, Memory, Dashboard, sources panel.

The pages have **no password**, as in the Dify plugin, and are published on 127.0.0.1 only. To open them from other
computers change the `ports` line in `docker-compose.eos.yml` and `PAGES_URL`, inside a trusted network only.

## Agents and tools (optional)

- `examples/agent.json`: import it in Agents (*Import JSON*), then choose the dataset in *Sources* and the EOS model in *Answer*.
  Keep *Cite* off.
- MCP: add a server `http://eos-plugin:8780/mcp`, type streamable-http, header `Authorization: Bearer <PLUGIN_KEY>`.
  `verify_answer` takes `online_check: true`.
  Tools: `check_context`, `verify_answer`, `correct_prompt`, `memory_and_receipts`, `eos_status`.
- Invoke node: `POST http://eos-plugin:8780/tools/<tool name>` with the same header and a JSON body.

MCP and Invoke need `ALLOW_ANY_HOST=true` in RAGFlow's `.env`, because RAGFlow blocks private addresses. That setting also
lets RAGFlow users reach other private hosts: turn it on only if you trust them. The model provider does not need it.

## Settings (`eos.env`)

| Name | Default | Meaning |
|---|---|---|
| `EOS_URL`, `EOS_KEY` | required | EOS service |
| `LLM_URL`, `LLM_KEY` | required | your language model |
| `PLUGIN_KEY` | required | password between RAGFlow and the plugin |
| `RAGFLOW_KEY`, `RAGFLOW_URL` | `http://ragflow-cpu:9380/api/v1` | builds the graph from your datasets |
| `PAGES_URL` | `http://127.0.0.1:8780` | address your browser uses for pages and buttons |
| `EOS_APPLICATION` | `ragflow` | name of the graph and memory in EOS |
| `EOS_LANGUAGE` | `en` | `en` or `it` |
| `PANEL_DAYS` | `30` | how long panels are kept |
| `EOS_CHAT_SWITCH` | `true` | the buttons and the written commands |
| `ONLINE_CHECK` | `choose` | Online check: `choose`, `always`, `never` |
| `RAGFLOW_CHAT` | first chat | chat used by the EOS Chat page |
| `SUGGESTED_QUESTIONS` | none | separated by `\|` |
| `EOS_PLUGIN_PORT` | `8780` | host port; set it in `ragflow/docker/.env` |

If you use the GPU profile of RAGFlow, set `RAGFLOW_URL=http://ragflow-gpu:9380/api/v1`.

## Tables and scans: the original file

In a passage of plain text a table loses its rows and columns. With the original file EOS reads headings, pages and tables cell by cell, and reads scanned pages with text recognition (OCR) on its own machine. EOS does not keep the file.

The plugin does it by itself: for each document of your knowledge bases it downloads the file from your RAGFlow and sends it to EOS together with the pieces. After the update, documents already in the graph are sent once more.

- It needs EOS 1.14 or later. With an older EOS, or a file it cannot use, the text is loaded alone, as before.
- **PDF, HTML and Markdown**, up to 11 MB and 2,000 passages for each document. Word and Excel files are not read: export them to PDF.
- What EOS cannot read with certainty is marked as not readable and never used to confirm a sentence.
- **Scans can still be misread.** On 44 scanned pages of public documents, the wrong numbers taken as certain were 0 in about 2,150 at 200 dpi, 3 in about 2,120 at 150 dpi and 11 in about 1,810 at 110 dpi. Between 5% and 19% of the numbers were not read. Below 140 dpi EOS says that the scan is coarse. In a scanned table without lines, rows can be misaligned.
- A scanned page takes 3 to 15 seconds, depending on the machine. After 4 minutes the remaining pages are left unread, and EOS says how many.

## Limits

- RAGFlow 1.1.0 has no plugin system: nothing can be added to its menus, settings or chat input.
- The chat shows no real buttons: they are images with links, one under the other. A button cannot send a message for you.
- The whole answer appears after the check (no word-by-word streaming of the draft).
- One graph for each `EOS_APPLICATION`, shared by all users. Passages taken from the graph are limited to the datasets of the question,
  but the Knowledge page shows everything read with `RAGFLOW_KEY`.
- A button choice is used by the next request of the same conversation within 2 minutes. Two conversations with identical
  questions cannot be told apart in that time.
- If EOS does not answer, the result is *not verified*, never *verified*.
- The Knowledge page needs EOS 1.7 or newer.

## Tests

See [TESTS.md](TESTS.md) for what was tested, and [PARITY.md](PARITY.md) for the differences from the Dify plugin.

Licence: **Apache 2.0**, see [LICENSE](LICENSE). It covers this integration only: the Geodesia EOS service it connects to is a commercial product, see [www.geodesia.ai](https://www.geodesia.ai).
