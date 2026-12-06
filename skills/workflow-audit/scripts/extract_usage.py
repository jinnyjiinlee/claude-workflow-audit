#!/usr/bin/env python3
"""클로드코드 로그(~/.claude/projects/*/*.jsonl)에서 스킬·에이전트 사용 통계 + 사용자 발화를 추출.

산출물 (--out-dir):
  stats.json      스킬/에이전트별 호출 횟수·마지막 사용일·세션 수 + 인벤토리 대조(미사용 목록)
  digest.md       사람이 읽는 요약 표
  utterances.txt  기간 내 사용자 발화 전체 (세션별 구분, 메시지당 600자 컷,
                  바로 앞 Claude 답변 첫 160자를 「↳직전:」으로 붙여 무엇에 대한 지적인지 보이게)
  utterances_partN.txt  --parts N 이면 기간을 시간순 N등분한 파일 (병렬 분석용)

사용: python3 extract_usage.py --days 90 --part-kb 700 --out-dir ~/.claude/workflow-audit/2026-01-01_90d
걸러낼 자동 메시지 머리말을 더 넣으려면 ~/.claude/workflow-audit/config.json 의 "noise_prefixes" 에 적는다.
"""
import argparse
import collections
import datetime
import glob
import json
import os
import re


NOISE_PREFIX = (
    "Another Claude session", "This session is being continued", "Caveat:",
    "[Artifact comment", "Base directory for this skill", "<<autonomous",
    "Stop hook feedback", "You previously flagged",
    "A session-scoped Stop hook", "Background (from the session",
)
CONFIG_PATH = os.path.expanduser("~/.claude/workflow-audit/config.json")


def load_noise_prefixes():
    try:
        with open(CONFIG_PATH) as f:
            extra = json.load(f).get("noise_prefixes") or []
    except (OSError, ValueError):
        extra = []
    return NOISE_PREFIX + tuple(p for p in extra if isinstance(p, str) and p)
IMG_RE = re.compile(r"\[Image: source: [^\]]*\]")


def iter_jsonl(path):
    try:
        with open(path, errors="ignore") as f:
            for line in f:
                try:
                    yield json.loads(line)
                except ValueError:
                    continue
    except OSError:
        return


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--parts", type=int, default=1)
    ap.add_argument("--part-kb", type=int, default=0, help="조각 하나 목표 크기(KB). 주면 --parts를 자동 계산")
    args = ap.parse_args()

    out_dir = os.path.expanduser(args.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    cutoff = (datetime.datetime.now() - datetime.timedelta(days=args.days)).timestamp()
    cutoff_iso = (datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(days=args.days)).strftime("%Y-%m-%dT%H:%M:%S")
    base = os.path.expanduser("~/.claude/projects")
    noise = load_noise_prefixes()

    files = [
        f
        for f in glob.glob(os.path.join(base, "*", "*.jsonl"))
        if os.path.getmtime(f) > cutoff
    ]
    files.sort(key=os.path.getmtime)

    skill_counts = collections.Counter()
    skill_last = {}
    agent_counts = collections.Counter()
    agent_last = {}
    session_count = 0
    utter_count = 0

    blocks = []
    seen = collections.Counter()
    utter_path = os.path.join(out_dir, "utterances.txt")
    with open(utter_path, "w") as out:
        for f in files:
            session_msgs = []
            last_asst = ""
            first_ts = ""
            for obj in iter_jsonl(f):
                ts_full = obj.get("timestamp") or ""
                if ts_full and ts_full[:19] < cutoff_iso:
                    continue  # mtime는 통과했어도 메시지 자체가 기간 밖이면 제외
                ts = ts_full[:10]
                if obj.get("type") == "assistant":
                    content = obj.get("message", {}).get("content")
                    if not isinstance(content, list):
                        continue
                    for c in content:
                        if isinstance(c, dict) and c.get("type") == "text" and c.get("text", "").strip():
                            last_asst = " ".join(c["text"].split())[:160]
                        if not (isinstance(c, dict) and c.get("type") == "tool_use"):
                            continue
                        name = c.get("name", "")
                        inp = c.get("input", {}) or {}
                        if name == "Skill":
                            s = inp.get("skill")
                            if s:
                                skill_counts[s] += 1
                                skill_last[s] = max(skill_last.get(s, ""), ts)
                        elif name in ("Task", "Agent"):
                            a = inp.get("subagent_type")
                            if a:
                                agent_counts[a] += 1
                                agent_last[a] = max(agent_last.get(a, ""), ts)
                elif obj.get("type") == "user":
                    content = obj.get("message", {}).get("content")
                    text = ""
                    if isinstance(content, str):
                        text = content
                    elif isinstance(content, list):
                        for c in content:
                            if isinstance(c, dict) and c.get("type") == "text":
                                text += c.get("text", "")
                    text = text.strip()
                    # 도구 결과·시스템 리마인더·로컬 커맨드 에코는 발화가 아님
                    if not text or text.startswith("<") or text.startswith("[Request"):
                        continue
                    # 사람 발화 아님: 다른 세션·자동 실행·훅이 넣은 메시지
                    if any(text.startswith(p) for p in noise) or "<cross-session-message" in text[:300]:
                        continue
                    text = IMG_RE.sub("[이미지]", text).strip()
                    if not text or text == "[이미지]":
                        continue
                    key = text[:120]
                    seen[key] += 1
                    if seen[key] > 2:
                        continue  # 같은 정기 프롬프트 반복은 2번까지만
                    first_ts = first_ts or (obj.get("timestamp") or "")
                    line = f"[{(obj.get('timestamp') or '')[:16]}] {text[:600]}"
                    if last_asst:
                        line = f"  ↳직전: {last_asst}\n" + line
                    session_msgs.append(line)
                    last_asst = ""
            if session_msgs:
                session_count += 1
                utter_count += len(session_msgs)
                block = (
                    f"\n===== SESSION {os.path.basename(f)} ({len(session_msgs)} msgs) =====\n"
                    + "\n".join(session_msgs) + "\n"
                )
                out.write(block)
                blocks.append((first_ts, block))

    # 인벤토리 스캔 (현재 설치본)
    home = os.path.expanduser("~/.claude")
    skills_dir = os.path.join(home, "skills")
    agents_dir = os.path.join(home, "agents")
    inv_skills = sorted(
        d for d in os.listdir(skills_dir)
        if os.path.isdir(os.path.join(skills_dir, d)) and not d.startswith(".")
    ) if os.path.isdir(skills_dir) else []
    inv_agents = sorted(
        f[:-3] for f in os.listdir(agents_dir) if f.endswith(".md")
    ) if os.path.isdir(agents_dir) else []
    cmd_dir = os.path.join(home, "commands")
    inv_commands = sorted(
        f[:-3] for f in os.listdir(cmd_dir) if f.endswith(".md")
    ) if os.path.isdir(cmd_dir) else []

    unused_skills = [s for s in inv_skills if skill_counts.get(s, 0) == 0]
    unused_agents = [a for a in inv_agents if agent_counts.get(a, 0) == 0]

    stats = {
        "period_days": args.days,
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "sessions_with_user_messages": session_count,
        "user_messages": utter_count,
        "jsonl_files_scanned": len(files),
        "skill_usage": [
            {"name": s, "count": c, "last_used": skill_last.get(s, "")}
            for s, c in skill_counts.most_common()
        ],
        "agent_usage": [
            {"name": a, "count": c, "last_used": agent_last.get(a, "")}
            for a, c in agent_counts.most_common()
        ],
        "inventory": {
            "skills": inv_skills,
            "agents": inv_agents,
            "commands": inv_commands,
        },
        "unused_skills": unused_skills,
        "unused_agents": unused_agents,
    }
    with open(os.path.join(out_dir, "stats.json"), "w") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)

    with open(os.path.join(out_dir, "digest.md"), "w") as f:
        f.write(f"# 사용 통계 다이제스트 (최근 {args.days}일)\n\n")
        f.write(f"- 세션 {session_count}개 · 사용자 발화 {utter_count}건 · 로그파일 {len(files)}개\n\n")
        f.write("## 스킬 사용 횟수\n\n| 스킬 | 호출 | 마지막 사용 |\n|---|---|---|\n")
        for s, c in skill_counts.most_common():
            f.write(f"| {s} | {c} | {skill_last.get(s, '')} |\n")
        f.write("\n## 에이전트 사용 횟수\n\n| 에이전트 | 호출 | 마지막 사용 |\n|---|---|---|\n")
        for a, c in agent_counts.most_common():
            f.write(f"| {a} | {c} | {agent_last.get(a, '')} |\n")
        f.write(f"\n## 기간 내 미사용 스킬 ({len(unused_skills)})\n\n")
        f.write(", ".join(unused_skills) or "(없음)")
        f.write(f"\n\n## 기간 내 미사용 에이전트 ({len(unused_agents)})\n\n")
        f.write(", ".join(unused_agents) or "(없음)")
        f.write("\n")

    if args.part_kb and blocks:
        total_kb = sum(len(b[1].encode()) for b in blocks) // 1024
        args.parts = max(1, -(-total_kb // args.part_kb))
    for old in glob.glob(os.path.join(out_dir, "utterances_part*.txt")):
        os.remove(old)
    if args.parts > 1 and blocks:
        blocks.sort(key=lambda b: b[0])
        total = sum(len(b[1]) for b in blocks)
        per = total / args.parts
        part, acc = 1, 0
        fh = open(os.path.join(out_dir, "utterances_part1.txt"), "w")
        for ts, blk in blocks:
            if acc >= per * part and part < args.parts:
                fh.close()
                part += 1
                fh = open(os.path.join(out_dir, f"utterances_part{part}.txt"), "w")
            fh.write(blk)
            acc += len(blk)
        fh.close()

    size_kb = os.path.getsize(utter_path) // 1024
    print(f"OK sessions={session_count} msgs={utter_count} utterances={size_kb}KB parts={args.parts} -> {out_dir}")


if __name__ == "__main__":
    main()
