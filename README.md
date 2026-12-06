# workflow-audit

> A Claude Code plugin that audits your recent conversations, fixes small config issues right away, and asks the rest on a one-page decision board. (Documentation in Korean.)

Claude Code를 쓰면서 내가 반복해 온 패턴을 대화 기록에서 찾아, 설정(CLAUDE.md·스킬·에이전트·메모리)을 고쳐 주는 플러그인이에요.

- 같은 수정 지시를 2번 이상 한 것(예: 「글자 키워」, 「로고 넣어」)
- 내가 먼저 물어봐야 했던 것(예: 「배포했어?」, 「테스트해봤어?」)
- 규칙에 적어 뒀는데 안 지켜진 것, 설정 파일끼리 서로 다른 말을 하는 곳
- 오래 안 쓴 스킬·에이전트

작은 문제는 알아서 고치고, 판단이 필요한 것만 **결정 보드**(브라우저에서 여는 HTML 한 장)로 물어봐요. 보드에서 고른 뒤 「선택 결과 복사」를 눌러 채팅에 붙여넣으면 한 번에 반영돼요.

## 설치 3단계

Claude Code가 설치돼 있어야 해요. 터미널(또는 Claude Code 채팅창)에서 순서대로 입력하세요.

**1단계. 마켓플레이스 추가**

```bash
claude plugin marketplace add jinnyjiinlee/claude-workflow-audit
```

(저장소를 내려받아 쓰려면 주소 대신 그 폴더 경로를 넣어도 돼요.)

**2단계. 플러그인 설치**

```bash
claude plugin install workflow-audit@dayfocuslab-plugins
```

**3단계. Claude Code를 다시 열고 실행**

```
/workflow-audit
```

처음 실행하면 질문 3개(알림 받을 곳, 세션 정리 여부, 세션 제목 규칙)를 하나씩 물어봐요. 잘 모르겠으면 1번(추천)을 고르면 돼요.

## 업데이트·삭제

새 버전이 나오면:

```bash
claude plugin marketplace update dayfocuslab-plugins
claude plugin update workflow-audit@dayfocuslab-plugins
```

그만 쓰고 싶으면:

```bash
claude plugin uninstall workflow-audit@dayfocuslab-plugins
```

지워도 감사 결과 폴더(`~/.claude/workflow-audit/`)는 남아 있어요. 필요 없으면 직접 지우면 돼요.

## 이렇게 쓰면 돼요

| 하고 싶은 것 | 이렇게 말하기 |
|---|---|
| 최근 30일 점검 | `/workflow-audit` |
| 처음이라 길게(90일) 점검 | `/workflow-audit 90` |
| 보드에서 고른 결과 반영 | 「선택 결과 복사」 버튼을 누르고 채팅에 붙여넣기 |
| 「잘 모르겠어」 고른 항목 | 더 쉬운 설명판이 새로 열려요. 거기서 다시 고르고 붙여넣기 |

## 설정 바꾸기

설정은 파일 하나에 모여 있어요: `~/.claude/workflow-audit/config.json` (첫 실행 때 자동으로 만들어져요)

| 항목 | 뜻 | 기본값 |
|---|---|---|
| `default_days` | 평소 점검 기간(일) | 30 |
| `first_run_days` | 첫 점검 기간(일) | 90 |
| `auto_apply_hours` | 보드를 안 고르고 두면 추천안대로 반영하기까지 시간. 0이면 자동 반영 안 함 | 48 |
| `notify.type` | 결과 알림 위치. `chat`(채팅) 또는 `slack` | chat |
| `notify.slack_channel_id` / `slack_user_id` | 슬랙으로 받을 때 채널 ID와 태그할 내 ID | 비어 있음 |
| `sessions.enabled` | 세션 이름·섹션·보관 정리도 할지 (Claude 데스크톱 앱에서만 동작) | true |
| `sessions.title_rule_client` / `title_rule_other` | 세션 제목 규칙 | 「고객사 (담당자) · 지금 단계」 / 「주제 · 내용」 |
| `sessions.client_status_file_glob` | 고객별 현황 파일 위치(있다면) | 비어 있음 |
| `sessions.sections` | 세션을 나눌 섹션 이름 | 앱에 이미 있는 섹션 사용 |
| `sessions.recurring_title_patterns` | 정기 실행 세션 제목. 최신 1개만 남기고 보관 | 비어 있음 |
| `board_accent_color` | 보드 강조색 | #1F3A5F |
| `protected_skills` | 안 써도 정리 후보에서 뺄 스킬 이름 | 비어 있음 |
| `noise_prefixes` | 내 말이 아닌 자동 메시지의 앞부분(분석에서 제외) | 비어 있음 |

## 안심하고 써도 되는 이유

- **지우지 않아요.** 스킬·에이전트 정리는 `~/.claude/skills-archive/`, `~/.claude/agents-archive/`로 옮기기만 해요. 은퇴는 하나씩 직접 고른 것만, 자동으로는 절대 안 해요.
- **고치기 전에 사본을 남겨요.** 바로 고친 작은 수정은 보드 「이미 고친 것」 탭에서 체크하면 되돌려져요.
- **밖으로 내보내지 않아요.** 결정 보드는 내 컴퓨터의 파일로만 열려요. 인용 속 전화번호·메일은 가려서 보여 줘요.
- **대화 기록 원본은 읽지 않아요.** 스크립트가 내 발화만 뽑아 요약본을 만들고, 분석은 그 요약본으로만 해요.

## 들어 있는 것

```
.claude-plugin/plugin.json        플러그인 정보
.claude-plugin/marketplace.json   마켓플레이스 정보(이 폴더 하나로 설치 가능)
skills/workflow-audit/SKILL.md    감사 절차
skills/workflow-audit/scripts/extract_usage.py   대화 기록에서 발화·사용 통계 추출 (Python 3, 외부 패키지 없음)
skills/workflow-audit/config.example.json        설정 파일 견본
agents/workflow-auditor.md        조각별 분석 담당 에이전트
```

## 필요한 것

- Claude Code
- Python 3 (macOS·대부분의 Linux에는 기본으로 있어요)
- 선택: Claude 데스크톱 앱(세션 정리·자동 반영 예약), 슬랙 연결(슬랙 알림)

## 문의·제안

쓰다가 막히거나 고칠 점이 보이면 [Issues](https://github.com/jinnyjiinlee/claude-workflow-audit/issues)에 남겨 주세요.

## 라이선스

MIT. 자유롭게 쓰고 고치고 나눠도 돼요. 자세한 내용은 `LICENSE` 파일을 보세요.
