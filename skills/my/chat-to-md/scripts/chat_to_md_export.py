#!/usr/bin/env python3
"""
Extract ChatGPT share conversation payload and export to Markdown.
"""

from __future__ import annotations

import json
import os
import re
import sys
from io import BytesIO
from urllib.request import Request, urlopen

try:
    from pypdf import PdfReader
except Exception:  # pragma: no cover - optional dependency
    PdfReader = None  # type: ignore[assignment]


def fail(message: str) -> None:
    raise SystemExit(message)


def fetch_url_bytes(url: str) -> bytes:
    req = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "*/*",
        },
    )
    with urlopen(req, timeout=30) as resp:
        return resp.read()


def extract_pdf_text(data: bytes, max_pages: int = 20, max_chars: int = 12000) -> str | None:
    if PdfReader is None:
        return None
    try:
        reader = PdfReader(BytesIO(data))
    except Exception:
        return None

    texts: list[str] = []
    page_count = min(len(reader.pages), max_pages)
    for i in range(page_count):
        try:
            page_text = reader.pages[i].extract_text() or ""
        except Exception:
            page_text = ""
        if page_text.strip():
            texts.append(page_text.strip())
        joined = "\n\n".join(texts).strip()
        if len(joined) >= max_chars:
            return joined[:max_chars].rstrip() + "\n\n...[truncated]"

    joined = "\n\n".join(texts).strip()
    return joined or None


def normalize_text(text: str | None) -> str:
    if not isinstance(text, str):
        return ""
    text = re.sub(r"(?:cite|filecite)[^]*", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text


def build_reference_urls_from_metadata(metadata: object) -> list[str]:
    if not isinstance(metadata, dict):
        return []

    urls: list[str] = []
    search_result_groups = metadata.get("search_result_groups")
    if isinstance(search_result_groups, list):
        for group in search_result_groups:
            if not isinstance(group, dict):
                continue
            entries = group.get("entries")
            if not isinstance(entries, list):
                continue
            for entry in entries:
                if not isinstance(entry, dict):
                    continue
                entry_url = entry.get("url")
                if isinstance(entry_url, str) and entry_url.startswith(("http://", "https://")):
                    urls.append(entry_url)

    safe_urls = metadata.get("safe_urls")
    if isinstance(safe_urls, list):
        for safe_url in safe_urls:
            if isinstance(safe_url, str) and safe_url.startswith(("http://", "https://")):
                urls.append(safe_url)

    dedup: list[str] = []
    seen: set[str] = set()
    for url in urls:
        if url in seen:
            continue
        seen.add(url)
        dedup.append(url)
    return dedup


def build_file_snippets_from_metadata(metadata: object) -> list[dict[str, str]]:
    if not isinstance(metadata, dict):
        return []

    content_references = metadata.get("content_references")
    if not isinstance(content_references, list):
        return []

    snippets: list[dict[str, str]] = []
    seen: set[str] = set()
    for ref in content_references:
        if not isinstance(ref, dict):
            continue
        if ref.get("type") != "file":
            continue
        snippet = ref.get("snippet")
        if not isinstance(snippet, str):
            continue
        snippet = snippet.strip()
        if not snippet or snippet in seen:
            continue
        seen.add(snippet)
        name = ref.get("name")
        snippets.append(
            {
                "name": name if isinstance(name, str) and name.strip() else "file",
                "snippet": snippet if len(snippet) <= 2000 else snippet[:2000].rstrip() + "\n...[truncated]",
            }
        )
    return snippets


def extract_report_bundle_from_state(state: object) -> tuple[str, list[str], list[dict[str, str]]] | None:
    if not isinstance(state, dict):
        return None
    report_message = state.get("report_message")
    if not isinstance(report_message, dict):
        return None
    content = report_message.get("content")
    if not isinstance(content, dict) or content.get("content_type") != "text":
        return None

    parts = content.get("parts")
    if not isinstance(parts, list):
        return None

    text = normalize_text("\n\n".join(p for p in parts if isinstance(p, str)))
    if not text:
        return None

    report_metadata = report_message.get("metadata")
    return (
        text,
        build_reference_urls_from_metadata(report_metadata),
        build_file_snippets_from_metadata(report_metadata),
    )


def extract_report_bundle_from_tool_metadata(metadata: object) -> tuple[str, list[str], list[dict[str, str]]] | None:
    if not isinstance(metadata, dict):
        return None
    chatgpt_sdk = metadata.get("chatgpt_sdk")
    if not isinstance(chatgpt_sdk, dict):
        return None
    tool_meta = chatgpt_sdk.get("tool_response_metadata")
    if not isinstance(tool_meta, dict):
        return None

    candidates: list[dict] = []
    venus_widget_state = tool_meta.get("venus_widget_state")
    if isinstance(venus_widget_state, dict):
        candidates.append(venus_widget_state)

    widget_state = tool_meta.get("widget_state")
    if isinstance(widget_state, str):
        try:
            widget_state = json.loads(widget_state)
        except Exception:
            widget_state = None
    if isinstance(widget_state, dict):
        candidates.append(widget_state)

    for state in candidates:
        bundle = extract_report_bundle_from_state(state)
        if bundle:
            return bundle
    return None


def extract_report_bundle_from_array_strings(array_values: list[object]) -> tuple[str, list[str], list[dict[str, str]]] | None:
    best_bundle: tuple[str, list[str], list[dict[str, str]]] | None = None
    for value in array_values:
        if not isinstance(value, str):
            continue
        if '"report_message"' not in value or '"content_type": "text"' not in value:
            continue
        try:
            parsed = json.loads(value)
        except Exception:
            continue
        bundle = extract_report_bundle_from_state(parsed)
        if not bundle:
            continue
        if best_bundle is None or len(bundle[0]) > len(best_bundle[0]):
            best_bundle = bundle
    return best_bundle


def extract_attachment_text(item: dict, project_root: str) -> str | None:
    for key in ("text", "snippet", "content", "extracted_text"):
        value = item.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()

    candidate_url = None
    for key in ("url", "download_url", "signed_url", "file_url", "content_url", "cdn_url"):
        value = item.get(key)
        if isinstance(value, str) and value.startswith(("http://", "https://")):
            candidate_url = value
            break

    data: bytes | None = None
    if candidate_url:
        try:
            data = fetch_url_bytes(candidate_url)
        except Exception:
            data = None

    if data is None:
        name = item.get("name")
        if isinstance(name, str) and name.strip():
            local_bases = [
                project_root,
                os.path.join(project_root, "docs"),
                os.path.join(project_root, "attachments"),
                os.path.join(project_root, "files"),
            ]
            for base in local_bases:
                local_path = os.path.join(base, name)
                if not os.path.isfile(local_path):
                    continue
                try:
                    with open(local_path, "rb") as fp:
                        data = fp.read()
                    break
                except Exception:
                    data = None
                    continue

    if data is None:
        return None

    mime_type = item.get("mime_type") or ""
    name = item.get("name") or ""
    lower_name = name.lower() if isinstance(name, str) else ""
    if mime_type == "application/pdf" or lower_name.endswith(".pdf"):
        return extract_pdf_text(data)

    try:
        decoded = data.decode("utf-8")
    except Exception:
        return None
    decoded = decoded.strip()
    if not decoded:
        return None
    if len(decoded) > 12000:
        return decoded[:12000].rstrip() + "\n\n...[truncated]"
    return decoded


def main() -> None:
    if len(sys.argv) != 8:
        fail("Usage: chat_to_md_export.py <url> <out_file> <html_file> <output_arg> <docs_dir> <path_file> <project_root>")

    url, out_file, html_file, output_arg, docs_dir, path_file, project_root = sys.argv[1:8]
    with open(html_file, "r", encoding="utf-8", errors="replace") as fp:
        html = fp.read()

    scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, flags=re.S | re.I)
    stream_script = next((s for s in scripts if "streamController.enqueue" in s), None)
    if not stream_script:
        fail("Chat payload script not found.")

    chunks = re.findall(r'streamController\.enqueue\("([\s\S]*?)"\);', stream_script)
    if not chunks:
        fail("No stream chunks found.")

    decoded_chunks = [json.loads(f'"{chunk}"') for chunk in chunks]
    payload = "".join(decoded_chunks)
    arr = json.loads(payload)

    cache: dict[int, object] = {}
    in_progress: set[int] = set()

    def resolve_idx(idx: int) -> object:
        if idx in cache:
            return cache[idx]
        if idx in in_progress:
            return None
        in_progress.add(idx)

        raw = arr[idx]
        if raw == -5:
            out: object = None
        elif isinstance(raw, dict):
            obj: dict[object, object] = {}
            cache[idx] = obj
            for key, value in raw.items():
                if isinstance(key, str) and key.startswith("_") and key[1:].isdigit():
                    real_key = resolve_idx(int(key[1:]))
                else:
                    real_key = key
                obj[real_key] = resolve_value(value)
            out = obj
        elif isinstance(raw, list):
            lst: list[object] = []
            cache[idx] = lst
            lst.extend(resolve_value(v) for v in raw)
            out = lst
        else:
            out = raw

        cache[idx] = out
        in_progress.remove(idx)
        return out

    def resolve_value(value: object) -> object:
        if isinstance(value, int):
            if value == -5:
                return None
            if 0 <= value < len(arr):
                return resolve_idx(value)
            return value
        if isinstance(value, list):
            return [resolve_value(v) for v in value]
        if isinstance(value, dict):
            obj: dict[object, object] = {}
            for key, val in value.items():
                if isinstance(key, str) and key.startswith("_") and key[1:].isdigit():
                    real_key = resolve_idx(int(key[1:]))
                else:
                    real_key = key
                obj[real_key] = resolve_value(val)
            return obj
        return value

    root = resolve_idx(0)
    if not isinstance(root, dict):
        fail("Conversation root is invalid.")

    fallback_report_bundle = extract_report_bundle_from_array_strings(arr)
    loader_data = root.get("loaderData", {})

    route_payload = None
    if isinstance(loader_data, dict):
        for key, value in loader_data.items():
            if isinstance(key, str) and key.startswith("routes/share."):
                route_payload = value
                break

    if not isinstance(route_payload, dict):
        fail("Share route payload not found.")

    server_response = route_payload.get("serverResponse")
    if not isinstance(server_response, dict):
        fail("Server response not found.")

    if server_response.get("type") == "data":
        data = server_response.get("data", {})
    else:
        data = server_response
    if not isinstance(data, dict):
        fail("Conversation data not found.")

    title = data.get("title") or "ChatGPT Shared Conversation"
    conversation_id = data.get("conversation_id")
    nodes = data.get("linear_conversation")

    if not output_arg:
        raw_name = re.sub(r"^ChatGPT\s*-\s*", "", title).strip() or "page"
        safe_name = re.sub(r'[\\/:*?"<>|]+', " ", raw_name)
        safe_name = re.sub(r"\s+", " ", safe_name).strip() or "page"
        out_file = f"{docs_dir}/{safe_name}.md"

    if not isinstance(nodes, list):
        mapping = data.get("mapping", {})
        if isinstance(mapping, dict):
            nodes = list(mapping.values())
        else:
            nodes = []

    messages: list[tuple[str, str, list[str], list[dict], list[dict[str, str]]]] = []
    for node in nodes:
        if not isinstance(node, dict):
            continue
        message = node.get("message")
        if not isinstance(message, dict):
            continue

        author = message.get("author", {})
        metadata = message.get("metadata", {})
        role = (author.get("role") or "").lower()

        if role == "tool":
            bundle = extract_report_bundle_from_tool_metadata(metadata) or fallback_report_bundle
            if bundle and messages:
                report_text, report_urls, report_snippets = bundle
                for i in range(len(messages) - 1, -1, -1):
                    msg_role, msg_text, msg_urls, msg_attachments, msg_snippets = messages[i]
                    if msg_role != "assistant":
                        continue
                    if msg_text not in {"", "The output of this plugin was redacted."}:
                        continue
                    merged_urls = msg_urls[:]
                    for ref_url in report_urls:
                        if ref_url not in merged_urls:
                            merged_urls.append(ref_url)
                    merged_snippets = msg_snippets + [s for s in report_snippets if s not in msg_snippets]
                    messages[i] = (msg_role, report_text, merged_urls, msg_attachments, merged_snippets)
                    fallback_report_bundle = None
                    break
            continue

        if role not in {"user", "assistant"}:
            continue
        if isinstance(metadata, dict) and metadata.get("is_visually_hidden_from_conversation"):
            continue

        content = message.get("content", {})
        content_type = content.get("content_type")
        if content_type == "text":
            parts = content.get("parts", [])
            text = "\n\n".join(p for p in parts if isinstance(p, str))
        elif content_type == "multimodal_text":
            parts = content.get("parts", [])
            text_parts: list[str] = []
            for part in parts:
                if isinstance(part, str):
                    text_parts.append(part)
                elif isinstance(part, dict):
                    part_text = part.get("text")
                    if isinstance(part_text, str):
                        text_parts.append(part_text)
            text = "\n\n".join(text_parts)
        elif content_type == "reasoning_recap":
            continue
        else:
            continue

        text = normalize_text(text)

        attachments: list[dict] = []
        if role == "user":
            raw_attachments = metadata.get("attachments") if isinstance(metadata, dict) else None
            if isinstance(raw_attachments, list):
                for item in raw_attachments:
                    if not isinstance(item, dict):
                        continue
                    name = item.get("name")
                    mime_type = item.get("mime_type")
                    size = item.get("size")
                    file_id = item.get("id")
                    file_url = item.get("url") or item.get("download_url")

                    if not isinstance(name, str):
                        name = "unnamed-file"
                    if not isinstance(mime_type, str):
                        mime_type = None
                    if not isinstance(size, int):
                        size = None
                    if not isinstance(file_id, str):
                        file_id = None
                    if not (isinstance(file_url, str) and file_url.startswith(("http://", "https://"))):
                        file_url = None

                    attachments.append(
                        {
                            "name": name,
                            "mime_type": mime_type,
                            "size": size,
                            "id": file_id,
                            "url": file_url,
                            "text": extract_attachment_text(item, project_root),
                        }
                    )

        if text == "Original custom instructions no longer available":
            continue
        if not text and not attachments:
            continue

        reference_urls: list[str] = []
        file_snippets: list[dict[str, str]] = []
        if role == "assistant":
            reference_urls = build_reference_urls_from_metadata(metadata)
            file_snippets = build_file_snippets_from_metadata(metadata)

        messages.append((role, text, reference_urls, attachments, file_snippets))

    if fallback_report_bundle:
        report_text, report_urls, report_snippets = fallback_report_bundle
        for i in range(len(messages) - 1, -1, -1):
            msg_role, msg_text, msg_urls, msg_attachments, msg_snippets = messages[i]
            if msg_role != "assistant":
                continue
            if msg_text not in {"", "The output of this plugin was redacted."}:
                continue
            merged_urls = msg_urls[:]
            for ref_url in report_urls:
                if ref_url not in merged_urls:
                    merged_urls.append(ref_url)
            merged_snippets = msg_snippets + [s for s in report_snippets if s not in msg_snippets]
            messages[i] = (msg_role, report_text, merged_urls, msg_attachments, merged_snippets)
            break

    lines = [f"# {title}", "", f"- Source: {url}"]
    if conversation_id:
        lines.append(f"- Conversation ID: `{conversation_id}`")
    lines.append(f"- Messages: {len(messages)}")
    lines.append("")

    turn_number = 0
    for role, text, reference_urls, attachments, file_snippets in messages:
        if role == "user":
            turn_number += 1
            heading_number = turn_number
            speaker = "🙋 User"
        else:
            if turn_number == 0:
                turn_number = 1
            heading_number = turn_number
            speaker = "Assistant"

        lines.append(f"## {heading_number}. {speaker}")
        lines.append("")
        lines.append(text if text else "(텍스트 없음)")

        if role == "user" and attachments:
            readable = [a for a in attachments if isinstance(a.get("text"), str) and a.get("text").strip()]
            unreadable = [a for a in attachments if a not in readable]

            if readable:
                lines.append("")
                lines.append("첨부 파일 내용:")
                for attachment in readable:
                    lines.append("")
                    lines.append(f'### {attachment.get("name") or "file"}')
                    lines.append("```text")
                    lines.append(attachment["text"].strip())
                    lines.append("```")

            if unreadable:
                names = [a.get("name") or "file" for a in unreadable]
                lines.append("")
                lines.append(
                    "첨부 파일 원문을 가져올 수 없음(공유 링크에 파일 본문 또는 다운로드 URL이 없음): "
                    + ", ".join(names)
                )

        if role == "assistant" and reference_urls:
            lines.append("")
            lines.append("참고 URL:")
            max_urls = 12
            for ref_url in reference_urls[:max_urls]:
                lines.append(f"- {ref_url}")
            if len(reference_urls) > max_urls:
                lines.append(f"- ... ({len(reference_urls) - max_urls}개 더)")

        if role == "assistant" and file_snippets:
            lines.append("")
            lines.append("파일 참고 스니펫:")
            for snippet in file_snippets:
                lines.append(f'- {snippet["name"]}')
                lines.append("```text")
                lines.append(snippet["snippet"])
                lines.append("```")

        lines.append("")

    with open(out_file, "w", encoding="utf-8") as fp:
        fp.write("\n".join(lines).rstrip() + "\n")
    with open(path_file, "w", encoding="utf-8") as fp:
        fp.write(out_file)


if __name__ == "__main__":
    main()
