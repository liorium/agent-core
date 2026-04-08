#!/bin/bash
set -euo pipefail

# 사용법: ./.codex/skills/chat-to-md/scripts/chat_to_md.sh "URL" [출력파일명]

URL="${1:-https://developers.openai.com/codex/cli/reference}"
OUTPUT_ARG="${2:-}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_EXPORTER="$SCRIPT_DIR/chat_to_md_export.py"
PROJECT_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || (cd "$SCRIPT_DIR/../../../.." && pwd))"
DOCS_DIR="$PROJECT_ROOT/docs"

IS_CHATGPT_SHARE=0
if [[ "$URL" =~ ^https?://(chatgpt\.com|chat\.openai\.com)/share/ ]]; then
  IS_CHATGPT_SHARE=1
fi

to_display_path() {
  local path="$1"
  if [[ "$path" == "$PROJECT_ROOT/"* ]]; then
    printf '%s' "${path#$PROJECT_ROOT/}"
  else
    printf '%s' "$path"
  fi
}

echo "Fetching $URL..."
HTML="$(curl -Ls "$URL")"

TITLE="$(printf '%s' "$HTML" | sed -n 's/.*<title[^>]*>\(.*\)<\/title>.*/\1/ip' | head -n1 | sed -E 's/[[:space:]]+/ /g; s/^ +| +$//g')"
DOMAIN="$(echo "$URL" | sed -E 's#(https?://[^/]+).*#\1#')"
EXCLUDE_SELECTOR='nav,header,footer,aside,script,style,noscript,form,button,input,select,textarea,svg,canvas,dialog,iframe,video,audio,a[href^="#"],a[href*="skip"],.toc,[class*=toc],[id*=toc],[class*=sidebar],[id*=sidebar],[class*=nav],[id*=nav],[class*=breadcrumb],[class*=search],[class*=menu],[class*=cookie],[class*=modal]'

mkdir -p "$DOCS_DIR"

RAW_FILENAME="$TITLE"
if [[ "$RAW_FILENAME" =~ ^ChatGPT[[:space:]]*-[[:space:]]*(.+)$ ]]; then
  RAW_FILENAME="${BASH_REMATCH[1]}"
fi
RAW_FILENAME="${RAW_FILENAME:-page}"

SAFE_FILENAME="$(printf '%s' "$RAW_FILENAME" | sed -E 's#[/\\:*?"<>|]# #g; s/[[:space:]]+/ /g; s/^ +| +$//g')"
SAFE_FILENAME="${SAFE_FILENAME:-page}"

if [[ -n "$OUTPUT_ARG" ]]; then
  if [[ "$OUTPUT_ARG" = /* ]]; then
    OUTPUT_FILE="$OUTPUT_ARG"
  else
    OUTPUT_FILE="$DOCS_DIR/$OUTPUT_ARG"
  fi
else
  OUTPUT_FILE="$DOCS_DIR/$SAFE_FILENAME.md"
fi

if [[ "$IS_CHATGPT_SHARE" -eq 1 ]]; then
  CHAT_HTML_FILE="$(mktemp)"
  CHAT_PATH_FILE="$(mktemp)"
  trap 'rm -f "$CHAT_HTML_FILE" "$CHAT_PATH_FILE"' EXIT

  printf '%s' "$HTML" > "$CHAT_HTML_FILE"

  if python3 "$PYTHON_EXPORTER" \
    "$URL" \
    "$OUTPUT_FILE" \
    "$CHAT_HTML_FILE" \
    "$OUTPUT_ARG" \
    "$DOCS_DIR" \
    "$CHAT_PATH_FILE" \
    "$PROJECT_ROOT"; then
    if [[ -s "$CHAT_PATH_FILE" ]]; then
      OUTPUT_FILE="$(cat "$CHAT_PATH_FILE")"
    fi
    trap - EXIT
    rm -f "$CHAT_HTML_FILE" "$CHAT_PATH_FILE"
    echo "Done! Saved to $(to_display_path "$OUTPUT_FILE")"
    exit 0
  else
    echo "Failed to parse ChatGPT share payload. Falling back to generic HTML conversion..."
  fi
fi

{
  [ -n "$TITLE" ] && printf '# %s\n\n' "$TITLE"

  printf '%s' "$HTML" \
  | html2markdown --domain="$DOMAIN" \
    --plugin-table \
    --opt-table-cell-padding-behavior="minimal" \
    --opt-table-header-promotion \
    --include-selector="main,article,body" \
    --exclude-selector="$EXCLUDE_SELECTOR" \
  | sed -E \
      -e '/^[[:space:]]*(Skip to|Back to top|Jump to|Table of contents)[[:space:]]*$/Id' \
      -e 's/([^!])\[([^\]\[]+)\]\([^)]+\)/\1\2/g' \
      -e 's/^\[([^\]\[]+)\]\([^)]+\)/\1/g' \
      -e 's/<(https?:\/\/[^>]+)>/\1/g' \
  | sed -E ':a; /^\s*$/ { N; s/^\s*\n\s*$//; ta; }' \
  | sed -E 's/[[:space:]]+$//'
} > "$OUTPUT_FILE"

echo "Done! Saved to $(to_display_path "$OUTPUT_FILE")"
