# Compared with the Dify plugin

The Dify plugin is the reference: same functions, words, marks and outcomes, as far as RAGFlow allows.

| Dify plugin | Here | What differs, and why |
|---|---|---|
| Check the context | yes | Runs inside every answer (*Was there enough information?*), and as the tool `check_context` |
| Clean the context | yes | Runs inside every answer, before the model; also in the tool `check_context` (`documents`, `removed`) |
| Verify the answer | yes | Runs on every answer without adding a node; also the tool `verify_answer` |
| One rewrite of what does not hold | yes | Done by the plugin; in Dify you draw the branch |
| Correct the prompt | yes | Tool `correct_prompt` (MCP or Invoke) |
| Memory and receipts | yes | Tool `memory_and_receipts`, and the Memory page |
| EOS status | yes | Tool `eos_status` |
| Knowledge graph built from the documents | yes | Read with the RAGFlow API key |
| Tables and scans read from the original file | yes | The plugin downloads the file from RAGFlow and sends it with the pieces |
| EOS on / off, in the chat | yes | An image with a link that opens a small confirmation page; then *Regenerate*. RAGFlow gives no way to send a message from a link |
| Think deeper, in the chat | yes | As above |
| Online check, in the chat | yes | As above |
| Buttons side by side | no | One under the other: the RAGFlow chat draws each image on its own line |
| Evaluate as of a date | tool only | `verify_answer`; in the chat it is always today, because RAGFlow has no field for it |
| Report under the answer | yes | Same words and marks |
| Pages: Answer panel, Knowledge, Chat, Lab, Memory, Dashboard | yes | Same pages, served by the container |
| Languages | English, Italian | `EOS_LANGUAGE`; one for the whole installation |
| Installed from the plugin menu | no | RAGFlow 1.1.0 has no plugin system: this is one extra container |
