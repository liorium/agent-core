# USER RULES

- 대화, 문서 작성 기타 등등 기본 언어는 한국어를 사용한다.
- 항상 `~/.codex/rules/` , `.codex/rules/` 안의 규칙을 확인하고, 규칙이 적용되는 범위 내에서는 해당 규칙을 우선 준수한다.(각 디렉토리가 없다면 스킵)
- `docs/` 안의 문서를 필수적으로 읽어라.(선택적 읽기 금지, `docs/`디렉토리가 없다면 스킵)
- 새로운 task를 시작시, 수행하기 전에 user/project 메모리를 읽어야한다.

## 작업 후 텔레그램 알림 명령어 실행하기

When a task is complete and I am finishing my reply while waiting for the user's response, run this command once if both environment variables are set:

```bash
bash -lc 'if [ -n "$LIORA_AGENTNOTIFY_TELEGRAM_BOT_TOKEN" ] && [ -n "$LIORA_AGENTNOTIFY_TELEGRAM_CHAT_ID" ]; then PROJECT_DIR="$(basename "$PWD")"; MESSAGE="$(printf '\''Codex\n📁 %s\n\n✅ 완료!'\'' "$PROJECT_DIR")"; curl -s -X POST "https://api.telegram.org/bot$LIORA_AGENTNOTIFY_TELEGRAM_BOT_TOKEN/sendMessage" --data-urlencode "chat_id=$LIORA_AGENTNOTIFY_TELEGRAM_CHAT_ID" --data-urlencode "text=$MESSAGE" >/dev/null 2>&1; fi'
```
