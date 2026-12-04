"""인스타·스레드 직접 게시 공통 부분 — 토큰 암호화 보관, 메타 API 호출.

토큰은 저장소에 암호문(secrets/tokens.enc)으로만 둔다. 열쇠는 깃허브 비밀값
META_APP_SECRET + THREADS_APP_SECRET 에서 만든다(저장소가 공개라 평문 금지).
로그에 토큰이 찍히지 않도록 print 하지 않고, 액션에서는 ::add-mask:: 로 가린다.
"""
import base64, hashlib, json, os, time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKENS = os.path.join(ROOT, "secrets", "tokens.enc")
GV = os.environ.get("META_GRAPH_VERSION", "v25.0")
FB = f"https://graph.facebook.com/{GV}"
TH = "https://graph.threads.net/v1.0"


def mask(v):
    if v and os.environ.get("GITHUB_ACTIONS"):
        print(f"::add-mask::{v}")


def _fernet():
    from cryptography.fernet import Fernet
    a = os.environ.get("META_APP_SECRET", ""); b = os.environ.get("THREADS_APP_SECRET", "")
    if not a:
        raise SystemExit("META_APP_SECRET 비밀값이 없습니다")
    key = base64.urlsafe_b64encode(hashlib.sha256(f"lejunev|{a}|{b}".encode()).digest())
    return Fernet(key)


def load_tokens():
    if not os.path.exists(TOKENS):
        return {}
    d = json.loads(_fernet().decrypt(open(TOKENS, "rb").read()))
    for k, v in d.items():
        if "token" in k: mask(v)
    return d


def save_tokens(d):
    os.makedirs(os.path.dirname(TOKENS), exist_ok=True)
    open(TOKENS, "wb").write(_fernet().encrypt(json.dumps(d).encode()))


class MetaError(Exception):
    pass


def call(method, url, **params):
    r = requests.request(method, url, params=params if method == "GET" else None,
                         data=None if method == "GET" else params, timeout=60)
    try:
        j = r.json()
    except Exception:
        raise MetaError(f"{r.status_code} {r.text[:200]}")
    if r.status_code >= 400 or "error" in j:
        e = j.get("error", {})
        raise MetaError(f"{r.status_code} {e.get('message', j)} (code {e.get('code')}/{e.get('error_subcode')})")
    return j


def wait_ready(get_status, done=("FINISHED",), fail=("ERROR", "EXPIRED"), tries=30, gap=20):
    """컨테이너 처리 끝날 때까지 기다림(최대 약 10분)."""
    last = None
    for _ in range(tries):
        last = get_status()
        if last in done: return last
        if last in fail: raise MetaError(f"영상 처리 실패: {last}")
        time.sleep(gap)
    raise MetaError(f"영상 처리 시간 초과: {last}")
