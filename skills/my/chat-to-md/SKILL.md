---
name: chat-to-md
description: Convert ChatGPT shared conversation URLs into Markdown files by running `./scripts/chat_to_md.sh`. Use when the user asks to export, archive, summarize, or save a ChatGPT share link (chatgpt.com/share or chat.openai.com/share) as a `.md` file in `docs/` or with a custom filename.
---

# Chat to MD

Convert ChatGPT share pages into Markdown using `./scripts/chat_to_md.sh`.

## Workflow

1. Validate input URL is a ChatGPT share URL:
   - `https://chatgpt.com/share/...`
   - `https://chat.openai.com/share/...`
2. Run from repository root:
   - `./scripts/chat_to_md.sh "<URL>"`
   - `./scripts/chat_to_md.sh "<URL>" "custom-name.md"` (optional output name)
3. Ensure output file exists under `docs/`:
   - default: `docs/<chat-title>.md`
   - custom: `docs/custom-name.md`
4. Report:
   - saved file path
   - short preview (first 10~20 lines)
   - attachment extraction result (e.g., PDF filename, mime type, size, file id)
5. If share payload does not expose file body:
   - try local fallback by matching attachment filename in:
     - project root
     - `docs/`
     - `attachments/`
     - `files/`
6. If assistant text is `The output of this plugin was redacted.`:
   - recover report text from deep-research widget state embedded in share payload (when present)

## Command examples

```bash
# default filename from chat title
./scripts/chat_to_md.sh "https://chatgpt.com/share/xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"

# custom filename
./scripts/chat_to_md.sh "https://chatgpt.com/share/xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx" "my-chat.md"
```

## Validation checklist

- [ ] `./scripts/chat_to_md.sh` exists
- [ ] command exits successfully
- [ ] `.md` file is created in `docs/`
- [ ] file begins with expected title/header
- [ ] user message attachments (PDF/image/file) are listed when present
- [ ] when attachment body is accessible, extracted file text is included
- [ ] redacted assistant output is replaced with recovered report text when payload contains it
- [ ] output path is shared back to the user

## Notes

- If script is not executable, run: `chmod +x ./scripts/chat_to_md.sh`
- Prefer keeping output filename extension as `.md`
- Use custom filename when user asks for a specific save name
- Wrapper script: `chat_to_md.sh`
- Core parser/exporter: `chat_to_md_export.py` (modify this file for parsing/format changes)
