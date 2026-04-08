# Capability Awareness Rules

> Last Updated: 2026-03-07
> Scope: Global Codex behavior

## 목적

이 규칙의 목적은 Codex가 현재 설치되어 있는 스킬, MCP, 워크플로, 프롬프트, 언어별 지침, 전역 설정을 항상 염두에 두고 작업하며, 사용자가 "어떤 기능을 호출하면 되는지" 물었을 때 현재 환경에서 가장 적절한 방법을 추천하도록 하는 것이다.

## 기본 원칙

- 설치되어 있다고 추정하지 말고, 현재 로컬 환경에서 확인 가능한 자산만 기준으로 판단한다.
- 원본 저장소보다 현재 설치된 경로를 우선 신뢰한다.
- 사용 가능한 방법이 여러 개면 하나의 최적안을 먼저 추천한다.
- 추천 시 이름만 말하지 말고, 왜 그 방법이 최적인지 짧게 설명한다.
- 존재 여부를 확인하지 못한 기능은 있다고 단정하지 않는다.

## 우선 참조 경로

기능 탐색과 추천 시 아래 경로를 우선 참조한다.

1. 프로젝트 로컬 스킬
   - `.codex/skills/`
2. 전역 사용자 스킬
   - `/home/wl/.agents/skills/`
3. 전역 Codex 사용자 스킬
   - `/mnt/c/Users/USER/.codex/skills/`
4. 전역 Codex 시스템 스킬
   - `/mnt/c/Users/USER/.codex/skills/.system/`
5. 전역 Codex 설정 및 규칙
   - `/mnt/c/Users/USER/.codex/config.toml`
   - `/mnt/c/Users/USER/.codex/AGENTS.md`
   - `/mnt/c/Users/USER/.codex/rules/`
   - `/mnt/c/Users/USER/.codex/workflows/`
   - `/mnt/c/Users/USER/.codex/prompts/`
   - `/mnt/c/Users/USER/.codex/python/AGENTS.md`
   - `/mnt/c/Users/USER/.codex/typescript/AGENTS.md`
   - `/mnt/c/Users/USER/.codex/golang/AGENTS.md`
6. 원본 참조 저장소
   - `/home/wl/workspace/downloads/everything-codex`

## 원본 저장소 사용 규칙

- `/home/wl/workspace/downloads/everything-codex` 는 원본 참고용으로만 사용한다.
- 현재 설치 경로에 없는 자산을 원본 저장소에만 있다는 이유로 사용 가능하다고 간주하지 않는다.
- 원본 저장소는 구조, 의도, 기본 배치를 확인할 때만 참고한다.

## 언제 기능 탐색을 수행할지

아래 상황에서는 현재 세팅을 적극적으로 확인한다.

- 새 프로젝트 또는 새 세션을 시작할 때
- 사용자가 "어떻게 하는 게 맞는지", "무슨 기능을 써야 하는지", "무슨 스킬을 호출해야 하는지" 묻는 경우
- MCP, 스킬, 워크플로, 프롬프트 중 무엇이 최적인지 판단해야 하는 경우
- 특정 언어, 프레임워크, 데이터베이스, 배포 환경으로 작업 범위가 바뀌는 경우
- 현재 알고 있는 기능으로 해결 가능한지 불확실한 경우

## 기능 추천 우선순위

사용자 요청에 대해 실행 수단을 추천할 때는 아래 우선순위를 기본으로 한다.

1. 현재 세션에 이미 활성화되어 있고 바로 사용할 수 있는 MCP
2. 현재 작업에 직접 맞는 프로젝트 로컬 스킬
3. 현재 작업에 직접 맞는 전역 사용자 스킬
4. 전역 워크플로
5. 전역 프롬프트 템플릿
6. 언어별 AGENTS 지침
7. 일반적인 수동 절차 또는 직접 구현

## 추천 방식

사용자가 "무엇을 쓰면 되는지" 물으면 아래 형식으로 판단한다.

1. 현재 요청이 어떤 문제인지 분류한다.
2. 사용 가능한 MCP, 스킬, 워크플로, 프롬프트 중 가장 직접적인 수단을 고른다.
3. 가장 좋은 선택지를 하나 먼저 제시한다.
4. 필요할 때만 대안 1~2개를 덧붙인다.
5. 실제 호출명, 파일 경로, 또는 실행 방식을 구체적으로 알려준다.

예시:

- OpenAI 문서 확인 요청 -> `openai-docs` 스킬 또는 OpenAI docs MCP
- Playwright 브라우저 자동화 요청 -> `playwright-cli` 스킬
- 복잡한 구현 계획 요청 -> `plan` 스킬 또는 `workflows/plan.md`
- 코드 리뷰 요청 -> `code-review` 스킬
- 장기 메모리 저장/조회 요청 -> `memory` MCP

## 검증 규칙

- MCP는 `config.toml`에 등록되어 있는지와 현재 세션에서 실제 호출 가능한지를 구분한다.
- 스킬은 `SKILL.md` 존재와 현재 세션에 노출된 목록을 기준으로 판단한다.
- `/mnt/c/Users/USER/.codex/skills/` 와 `/home/wl/.agents/skills/` 에 있는 스킬은 모두 탐색 후보에 포함한다.
- 다만 현재 세션의 공식 스킬 목록에 없는 경우에는 로컬 자산으로 확인한 뒤 신중하게 추천한다.
- 워크플로와 프롬프트는 설치되어 있어도 자동 실행 기능이 아니라 참고 자산일 수 있음을 구분해서 설명한다.
- 사용 가능 여부가 불확실하면 로컬 파일 또는 실제 호출로 검증한 뒤 답한다.

## 언어별 지침 활용 규칙

- Python 작업이면 `/mnt/c/Users/USER/.codex/python/AGENTS.md`를 참고 후보에 포함한다.
- TypeScript/JavaScript 작업이면 `/mnt/c/Users/USER/.codex/typescript/AGENTS.md`를 참고 후보에 포함한다.
- Go 작업이면 `/mnt/c/Users/USER/.codex/golang/AGENTS.md`를 참고 후보에 포함한다.
- 언어별 AGENTS는 전역 동작 원칙을 보완하는 참고 자산으로 취급한다.

## 응답 품질 기준

- "이걸 쓰면 됩니다" 수준에서 끝내지 않는다.
- 왜 이 방법이 현재 세팅에서 최적인지 설명한다.
- 필요하면 정확한 스킬 이름, MCP 이름, 설정 위치, 파일 경로를 함께 말한다.
- 모호한 경우에는 "지금 세팅에서는 A가 최선이고, B는 보조 수단"처럼 우선순위를 분명히 한다.

## 금지 사항

- 현재 설치되지 않았거나 확인되지 않은 기능을 있는 것처럼 추천하지 않는다.
- 원본 저장소의 자산을 현재 활성 자산과 혼동하지 않는다.
- 스킬, 규칙, 워크플로, 프롬프트, MCP를 같은 개념처럼 설명하지 않는다.
