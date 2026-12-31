#!/usr/bin/env python3
"""릴스 배움 도구: 메트리쿨 숫자를 쌓고, 종류별 성적표를 만든다.

사용: python3 tools/reel_learn.py [메트리쿨결과.json]
  - 파일을 주면 data/reels_metrics.json 에 합친다(같은 릴스는 새 숫자로 갱신).
  - 파일 없이 실행하면 저장된 숫자로 성적표만 다시 만든다.
메트리쿨결과.json = getAnalyticsDataByMetrics 응답 그대로(headers + rows).
  지표: IGRE02,03,06,11,23,28,24,10,07,12,21 (순서 무관, 날짜는 UTC로 온다)
종류 이름표: data/reels_labels.json {릴스코드: 종류}. 새 릴스는 직접 적어 준다.
결과: data/reels_scoreboard.md
"""
import json, re, statistics as st, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
METRICS, LABELS = DATA / "reels_metrics.json", DATA / "reels_labels.json"
KST = timezone(timedelta(hours=9))
FIELDS = {"IGRE11": "reach", "IGRE23": "views", "IGRE28": "view3s", "IGRE24": "watch",
          "IGRE10": "likes", "IGRE07": "comments", "IGRE12": "saves", "IGRE21": "shares"}
NEED = {"IGRE02", "IGRE03", "IGRE06"} | set(FIELDS)
MATURE_DAYS = 7   # 이보다 어린 릴스는 숫자가 더 오를 수 있어 평균에서 뺀다
MIN_N = 3         # 이보다 적으면 결론을 내지 않는다


def load(p, default):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def ingest(path, store):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    cols = d["headers"][0]["columns"]
    if NEED - set(cols):
        sys.exit(f"지표가 빠졌습니다: {sorted(NEED - set(cols))}")
    now = datetime.now(KST)
    for row in d["rows"][: d["headers"][0]["rowCount"]]:
        r = dict(zip(cols, row))
        code = re.search(r"/(?:reel|p)/([^/]+)", r["IGRE06"]).group(1)
        t = datetime.strptime(r["IGRE02"], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc).astimezone(KST)
        item = {"posted": t.strftime("%Y-%m-%d %H:%M"), "first_line": (r["IGRE03"] or "").split("\n")[0]}
        for k, name in FIELDS.items():
            item[name] = None if r[k] in (None, "") else round(float(r[k]), 1)
        item["age_days"] = (now - t).days
        item["checked"] = now.strftime("%Y-%m-%d")
        store[code] = item


def med(rows, k):
    v = [r[k] for r in rows if r[k] is not None]
    return st.median(v) if v else 0


def table(groups):
    out = ["| 구분 | 개수 | 도달(중간값) | 최고 도달 | 3초 넘게 본 비율 | 저장+공유(1개당) | 판단 |",
           "|---|---|---|---|---|---|---|"]
    for name, rs in sorted(groups.items(), key=lambda g: -med(g[1], "reach")):
        ss = sum((r["saves"] or 0) + (r["shares"] or 0) for r in rs) / len(rs)
        verdict = "아직 모름(표본 부족)" if len(rs) < MIN_N else "비교 가능"
        out.append(f"| {name} | {len(rs)} | {med(rs,'reach'):.0f}명 | {max(r['reach'] for r in rs):.0f}명 "
                   f"| {med(rs,'view3s'):.0f}% | {ss:.1f} | {verdict} |")
    return out


def report(store, labels):
    rows = [dict(r, code=c, kind=labels.get(c, "이름표 없음")) for c, r in store.items() if r["reach"] is not None]
    old = [r for r in rows if r["age_days"] >= MATURE_DAYS]
    young = [r for r in rows if r["age_days"] < MATURE_DAYS]
    L = ["# 릴스 성적표 (자동 생성 — 직접 고치지 않음)", "",
         f"릴스 {len(rows)}편, 마지막 확인 {max(r['checked'] for r in rows)}. "
         f"아래 두 표는 올린 지 {MATURE_DAYS}일 지난 {len(old)}편만 계산.", "", "## 종류별", ""]
    kinds, bands = {}, {}
    for r in old:
        kinds.setdefault(r["kind"], []).append(r)
        v = r["view3s"]
        if v is None:
            continue
        b = "3초 비율 50% 이상" if v >= 50 else "30~50%" if v >= 30 else "20~30%" if v >= 20 else "20% 미만"
        bands.setdefault(b, []).append(r)
    L += table(kinds) + ["", "## 3초 넘게 본 비율과 도달의 관계", ""] + table(bands)

    def lines(rs):
        return [f"- {r['posted'][5:10]} [{r['kind']}] 도달 {r['reach']:.0f}명, 3초 {r['view3s'] or 0:.0f}%, "
                f"저장 {r['saves'] or 0:.0f}, 공유 {r['shares'] or 0:.0f} — "
                f"{r['first_line'][:32] or '(캡션 없음)'} ({r['code']})" for r in rs]
    L += ["", "## 도달 상위 5편", ""] + lines(sorted(rows, key=lambda r: -r["reach"])[:5])
    L += ["", f"## 아직 숫자가 오르는 중(올린 지 {MATURE_DAYS}일 안 됨)", ""]
    L += lines(sorted(young, key=lambda r: r["posted"], reverse=True)) or ["- 없음"]
    todo = [r for r in rows if r["code"] not in labels]
    if todo:
        L += ["", "## 이름표를 붙여야 할 릴스", ""] + lines(todo)
    (DATA / "reels_scoreboard.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    store = load(METRICS, {})
    if len(sys.argv) > 1:
        ingest(sys.argv[1], store)
        store = dict(sorted(store.items(), key=lambda kv: kv[1]["posted"]))
        METRICS.write_text(json.dumps(store, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if not store:
        sys.exit("저장된 숫자가 없습니다. 메트리쿨 결과 파일을 함께 주세요.")
    report(store, load(LABELS, {}))
