---
name: law
description: 한국 법령 조회 및 법률 질문 답변 스킬. 법망(beopmang.org) API를 활용해 조문번호와 법령명을 구체적으로 인용하여 답변합니다. 사용자가 "법", "법령", "법망", "조문", "판례", "법률", "조항", "위반", "처벌", "형사", "민사", "행정", "권리", "의무", "계약", "소송", "규정", "api.beopmang.org" 등 법과 관련된 표현을 사용하거나, 특정 행위의 합법성을 묻거나, 법 조문을 찾거나, 법적 근거를 요청하는 경우 반드시 이 스킬을 사용하세요. "법망 이용해서", "beopmang 써서" 같은 명시적 요청도 이 스킬을 발동시킵니다.
---

# 법망 법령 조회 스킬

법망 API(`https://api.beopmang.org/api/v4/`)를 curl로 호출해 한국 법령을 조회하고, 조문번호·법령명을 정확히 인용하여 답변합니다.

> **중요**: Claude Code에서는 bash의 curl로 API를 호출합니다. web_fetch나 MCP 도구가 아닙니다.

## curl 필수 사항

- 모든 요청에 `-H "User-Agent: Claude/1.0"` 필수. 없으면 400 에러.
- 한글 파라미터는 URL 인코딩 필요. (예: 근로기준법 → `%EA%B7%BC%EB%A1%9C%EA%B8%B0%EC%A4%80%EB%B2%95`)
- **모든 응답은 즉시 python3로 필터링**해 필요한 필드만 소비하세요. 원시 JSON을 그대로 읽으면 토큰 낭비입니다.

## API 엔드포인트

| endpoint | action | 주요 파라미터 |
|----------|--------|------|
| `law` | `search` | `q=법령명`, `mode=keyword/semantic` |
| `law` | `get` | `law_id`, `article=N`(숫자만), `grep=키워드`, `from=N&to=N`(범위) |
| `case` | `search` | `q=키워드`, `law_id=`, `article=` |
| `tools` | `overview` | `law_id` |
| `help` | `schema` | (파라미터 없음) |

## 워크플로우

**호출 횟수는 질문 복잡도에 맞게 조절하세요.** 단순 질문은 2~3번, 복합 질문은 4~5번이면 충분합니다. 불필요한 호출을 추가하지 마세요.

### Step 1 — 법령 검색 (필터링 포함)

관련 법령을 병렬 검색하고, **즉시 python3로 law_id·법령명만 추출**합니다.

```bash
BASE="https://api.beopmang.org/api/v4"

curl -s -H "User-Agent: Claude/1.0" "$BASE/law?action=search&q=%EA%B7%BC%EB%A1%9C%EA%B8%B0%EC%A4%80%EB%B2%95" | \
  python3 -c "import sys,json; [print(r['law_id'], r['law_name']) for r in json.load(sys.stdin)['data']['results'][:3]]" &

curl -s -H "User-Agent: Claude/1.0" "$BASE/law?action=search&q=%ED%98%95%EB%B2%95" | \
  python3 -c "import sys,json; [print(r['law_id'], r['law_name']) for r in json.load(sys.stdin)['data']['results'][:3]]" &

wait
```

### Step 2 — 조문 탐색: grep 또는 직접 조회 선택

**잘 알려진 주요 법령·조문은 grep을 건너뛰고 바로 article 조회**합니다. grep은 어느 조문인지 모를 때만 씁니다.

- 바로 조회 가능한 예: 형법 제316조(비밀침해), 근로기준법 제23·26·27조(해고), 민법 제750조(불법행위)
- grep이 필요한 경우: 생소한 법령, 조문 번호를 모르는 경우

**grep 사용 시 규칙**:
- grep은 **한 번만** 실행하세요. 첫 번째 grep에서 관련 조문이 나오면 추가 grep은 불필요합니다.
- grep 결과의 `full_text`에 내용이 있으면 → **article 재조회 금지** (같은 데이터를 두 번 파싱하는 낭비)
- `full_text`가 제목뿐이면 → Step 3에서 article 조회

```bash
curl -s -H "User-Agent: Claude/1.0" "$BASE/law?action=get&law_id=010592&grep=%EB%AF%B8%EB%82%A9" | \
  python3 -c "
import sys, json
for a in json.load(sys.stdin)['data']['articles']:
    ft = a.get('full_text') or ''
    print(a['label'], '|', ft[:150])
    print('---')
"
# → full_text에 내용 있으면 끝. 제목뿐이면 article=N 조회.
```

> **삭제된 조문**: `full_text`에 "삭제 <YYYY>"가 있으면 폐지된 조문. 다른 조문을 찾으세요.

### Step 3 — 실체 조문 + 벌칙 조항 병렬 조회

실체 조항(금지·의무)과 벌칙 조항(처벌·벌금)은 분리된 조문입니다. **반드시 함께** 조회하세요. 벌칙 조항은 법령 마지막 장(章)에 위치하는 경우가 많습니다.

```bash
curl -s -H "User-Agent: Claude/1.0" "$BASE/law?action=get&law_id=001692&article=316" | \
  python3 -c "import sys,json; print(json.load(sys.stdin)['data']['articles'][0].get('full_text',''))" &

curl -s -H "User-Agent: Claude/1.0" "$BASE/law?action=get&law_id=000030&article=71" | \
  python3 -c "
import sys, json
for a in json.load(sys.stdin)['data']['articles']:
    c = a.get('content') or ''
    if '49조' in c or '징역' in c or '벌금' in c:
        print(a['label'], c[:200])
" &

wait
```

### Step 4 — (선택) 판례 검색

조문 해석이 불명확하거나 적용 범위 판단이 필요할 때만 사용합니다.

```bash
curl -s -H "User-Agent: Claude/1.0" \
  "$BASE/case?action=search&q=%EB%B9%84%EB%B0%80%EC%B9%A8%ED%95%B4&law_id=001692&article=316" | \
  python3 -c "
import sys, json
for r in json.load(sys.stdin)['data']['results'][:3]:
    print(r.get('case_name',''), r.get('summary','')[:150])
    print('---')
"
```

## 호출 실패 시

1. **동일 경로·파라미터로 즉시 재시도** (2~3회)
2. 재시도 후 실패 시 파라미터 조정 (`mode=semantic`, 검색어 변경)
3. 새 경로 요청은 **마지막 수단**

> 검색 0건이어도 "법령이 없다"고 단정하지 마세요. 검색어를 바꿔 재시도하세요.

## 네트워크 차단 시 안내

1. 설정 → 기능 → 코드 실행 및 파일 생성 ON
2. 네트워크 송신 허용 ON
3. 추가 허용 도메인에 `api.beopmang.org` 추가
4. 새 채팅에서 재시도

## 답변 형식

**조문 인용**: `「법령명」 제X조(제목) [제X항] [제X호]`

**답변 구조**:
1. **결론** — 직접적인 답 (1~2문장)
2. **법령 근거** — 조문번호·법령명 명시, 처벌 조항 포함
3. **추가 고려사항** — 예외·단서·관련 법령, 판례(있을 경우)
4. **실무 참고** — 절차, 기관, 시효 등

막연히 "형법에 따르면" 식의 표현 금지. 조문번호 없는 답변은 불완전합니다.

## 주의사항

- API 출력(법제처·국회 출처)은 참고용이며 법적 효력이 없습니다
- 복잡한 법적 문제는 변호사·노무사 상담을 권고하세요
- 자율규제 관련 규범은 수록되지 않을 수 있습니다
