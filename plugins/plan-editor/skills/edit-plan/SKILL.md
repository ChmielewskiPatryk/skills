---
name: edit-plan
description: Use when the user wants to view and interactively edit an implementation plan (or any Markdown file) in the browser — "otwórz plan w edytorze", "edytuj plan w przeglądarce", /plan-editor:edit-plan. Starts a local page where selected text → right click → Edytuj sends a change request to headless Claude Code, which edits the file or asks back.
argument-hint: "[ścieżka do .md] [port]"
---

# Edit plan

The server script lives next to this file (the skill's base directory, shown when the skill loads).

1. Pick the file: the path from the arguments; otherwise the newest `IMPLEMENTATION_PLAN/*.md` under the current directory (`ls -t`). None found → ask for the path.
2. Start the server with the Bash tool, `run_in_background: true`:
   `python3 <skill base dir>/plan-editor.py <absolute path> [port]` (default port 8765; if busy, use the next free one).
3. Check it serves: `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:<port>/` → 200.
4. Reply in 2-3 lines: URL `http://127.0.0.1:<port>`, how to use (zaznacz tekst → prawy przycisk → Edytuj), stop by asking to stop the editor (then stop that background task).

How it works (for answering questions): the page renders the Markdown (marked from CDN, falls back to raw text). Each "Edytuj" opens a console-style dialog; every message runs `claude -p --resume <session>` in the plan's directory with tools Read, Grep, Glob, Edit and the prompt "edit only this file, or answer starting with PYTANIE:". Conversations stay in a side panel and in browser localStorage (per plan file). Light/dark toggle in the top bar. Server binds 127.0.0.1 only and rejects POSTs from other origins.

Limits: parallel conversations run separate Claude processes on the same file and may overwrite each other's edits; closing the dialog does not stop a running request.
