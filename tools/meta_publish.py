"""예약표(schedule/queue.json)를 보고 시간이 된 릴스를 인스타·스레드에 직접 올린다.
깃허브 액션 '릴스 자동 게시'가 15분마다 실행한다. Metricool 없이 무료, 한도는 메타 기준(인스타 하루 100개).

예약표 한 줄 예:
{"id": "20261207_boston", "time": "2026-12-07 20:50", "video": "reels/leju_bostonroll_s_20261130.mp4",
 "caption": "...", "first_comment": "도매·입점 문의는 DM 주세요 🙂", "threads": true, "threads_text": null}

스레드만 올리기: "ig": false. 영상 없이 글만 스레드에: "video" 칸을 빼면 됨(글만 게시).
영상 파일이 아직 저장소에 없으면 올리지 않고 '영상 대기'로 남겨 둔다(파일이 들어오면 자동 게시).

결과는 같은 줄의 "ig"(인스타) / "th"(스레드) 칸에 status·id·link·error 로 남긴다(한 번 성공한 곳은 다시 안 올림).
실행 옵션: --dry (실제 게시 없이 확인), --only ID (그 줄만, 시간 무시)
"""
import json, os, sys, time, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meta_common import ROOT, FB, TH, call, load_tokens, save_tokens, wait_ready, MetaError

KST = dt.timezone(dt.timedelta(hours=9))
QUEUE = os.path.join(ROOT, "schedule", "queue.json")
RAW = "https://raw.githubusercontent.com/gogi492-star/lejunev-reels/main/"
LATE_LIMIT_H = 6  # 예정 시간보다 6시간 넘게 늦으면 올리지 않고 '지남'으로 표시(밤늦게 엉뚱하게 올라가는 것 방지)


def now():
    return dt.datetime.now(KST)


def due(item, t):
    at = dt.datetime.strptime(item["time"], "%Y-%m-%d %H:%M").replace(tzinfo=KST)
    return at <= t, (t - at).total_seconds() / 3600


def post_ig(tok, item, dry):
    url = item.get("video_url") or RAW + item["video"]
    if dry: return {"status": "dry", "video_url": url}
    T, ig = tok["ig_page_token"], tok["ig_user_id"]
    c = call("POST", f"{FB}/{ig}/media", media_type="REELS", video_url=url, caption=item["caption"],
             share_to_feed="true", access_token=T)["id"]
    wait_ready(lambda: call("GET", f"{FB}/{c}", fields="status_code", access_token=T).get("status_code"))
    mid = call("POST", f"{FB}/{ig}/media_publish", creation_id=c, access_token=T)["id"]
    link = call("GET", f"{FB}/{mid}", fields="permalink", access_token=T).get("permalink")
    res = {"status": "published", "id": mid, "link": link, "at": now().strftime("%Y-%m-%d %H:%M")}
    if item.get("first_comment"):
        try:
            call("POST", f"{FB}/{mid}/comments", message=item["first_comment"], access_token=T)
            res["first_comment"] = "ok"
        except MetaError as e:
            res["first_comment"] = f"실패: {e}"
    return res


def post_threads(tok, item, dry):
    text = item.get("threads_text") or item["caption"]
    if len(text) > 480:  # 스레드 글 500자 제한(이모지는 더 크게 셈) — 줄 단위로 자름
        text = text[:480].rsplit("\n", 1)[0]
    url = item.get("video_url") or (RAW + item["video"] if item.get("video") else None)
    if dry: return {"status": "dry", "chars": len(text), "kind": "video" if url else "text"}
    T, uid = tok["threads_token"], tok["threads_user_id"]
    if url:
        c = call("POST", f"{TH}/{uid}/threads", media_type="VIDEO", video_url=url, text=text, access_token=T)["id"]
        wait_ready(lambda: call("GET", f"{TH}/{c}", fields="status,error_message", access_token=T).get("status"))
    else:
        c = call("POST", f"{TH}/{uid}/threads", media_type="TEXT", text=text, access_token=T)["id"]
        time.sleep(10)
    mid = call("POST", f"{TH}/{uid}/threads_publish", creation_id=c, access_token=T)["id"]
    link = call("GET", f"{TH}/{mid}", fields="permalink", access_token=T).get("permalink")
    return {"status": "published", "id": mid, "link": link, "at": now().strftime("%Y-%m-%d %H:%M")}


def refresh_threads(tok):
    """스레드 장기 토큰(60일)을 20일마다 연장."""
    if not tok.get("threads_token"): return False
    if time.time() - tok.get("threads_refreshed_at", 0) < 20 * 86400: return False
    j = call("GET", "https://graph.threads.net/refresh_access_token", grant_type="th_refresh_token",
             access_token=tok["threads_token"])
    tok["threads_token"] = j["access_token"]; tok["threads_refreshed_at"] = int(time.time())
    print("스레드 토큰 연장 완료")
    return True


def main():
    dry = "--dry" in sys.argv
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    q = json.load(open(QUEUE))
    tok = {} if dry else load_tokens()
    changed = False
    if not dry:
        try: changed = refresh_threads(tok)
        except MetaError as e: print(f"스레드 토큰 연장 실패: {e}")
        if changed: save_tokens(tok)
    t = now(); qchanged = False
    for it in q["posts"]:
        if only and it["id"] != only: continue
        ok, late = due(it, t)
        if not only and not ok: continue
        if it.get("video") and not it.get("video_url") and not os.path.exists(os.path.join(ROOT, it["video"])):
            print(f"[{it['id']}] 영상 파일 대기 중({it['video']}) — 파일이 올라오면 게시"); continue
        targets = ([("ig", post_ig, "ig_user_id")] if it.get("ig", True) and it.get("video") else []) + \
                  ([("th", post_threads, "threads_user_id")] if it.get("threads", True) else [])
        for key, fn, need in targets:
            cur = it.get(key) or {}
            if cur.get("status") in ("published", "skipped_late"): continue
            if not only and late > LATE_LIMIT_H:
                it[key] = {"status": "skipped_late", "note": f"예정보다 {late:.0f}시간 늦어 건너뜀"}; qchanged = True; continue
            if not dry and not tok.get(need):
                print(f"[{it['id']}] {key}: 연결 안 됨 — 건너뜀"); continue
            tries = cur.get("tries", 0)
            if tries >= 3 and not only: continue
            try:
                res = fn(tok, it, dry)
                print(f"[{it['id']}] {key}: {res.get('status')} {res.get('link', '')}")
            except Exception as e:
                res = {"status": "error", "error": str(e)[:300], "tries": tries + 1}
                print(f"[{it['id']}] {key}: 실패 — {res['error']}")
            if not dry: it[key] = res; qchanged = True
    if qchanged:
        json.dump(q, open(QUEUE, "w"), ensure_ascii=False, indent=1)
    errs = [p["id"] for p in q["posts"] for k in ("ig", "th") if (p.get(k) or {}).get("status") == "error"]
    if errs: print("::warning::게시 실패가 있습니다: " + ", ".join(sorted(set(errs))))


if __name__ == "__main__":
    main()
