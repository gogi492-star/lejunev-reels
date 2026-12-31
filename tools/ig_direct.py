"""인스타 직접 연결 — 깃허브 비밀값 IG_TOKEN 하나로 쓴다.

- 열쇠가 "Instagram 로그인" 방식이면 graph.instagram.com, 페이스북 로그인 방식이면 graph.facebook.com 을 쓴다(자동 판별).
- 60일짜리 열쇠는 20일마다 연장하고, 연장한 열쇠는 secrets/ig.enc 에 암호화해 둔다(잠금은 IG_TOKEN 원본).
- IG_TOKEN 을 새로 바꾸면 옛 파일은 열리지 않으므로 새 열쇠로 다시 시작한다.
"""
import base64, hashlib, json, os, time
from meta_common import ROOT, FB, GV, call, mask, MetaError

IGH = f"https://graph.instagram.com/{GV}"
FILE = os.path.join(ROOT, "secrets", "ig.enc")
RENEW_S = 20 * 86400


def _box(raw):
    from cryptography.fernet import Fernet
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(f"lejunev-ig|{raw}".encode()).digest()))


def _save(raw, d):
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    with open(FILE, "wb") as f: f.write(_box(raw).encrypt(json.dumps(d).encode()))


def _discover(raw):
    """열쇠 종류와 계정을 알아낸다."""
    try:
        me = call("GET", f"{IGH}/me", fields="user_id,username", access_token=raw)
        return {"host": IGH, "token": raw, "uid": me["user_id"], "username": me.get("username"), "at": int(time.time())}
    except (MetaError, KeyError) as e:
        first = e
    try:
        pages = call("GET", f"{FB}/me/accounts", access_token=raw,
                     fields="name,access_token,instagram_business_account{id,username}")["data"]
    except (MetaError, KeyError) as e:
        raise MetaError(f"IG_TOKEN 으로 계정을 찾지 못했습니다. 인스타 방식: {first} / 페이스북 방식: {e}")
    want = os.environ.get("IG_USERNAME", "junevk_kyj_")
    for p in pages:
        ig = p.get("instagram_business_account") or {}
        if ig.get("username") == want:
            mask(p["access_token"])
            return {"host": FB, "token": p["access_token"], "uid": ig["id"], "username": want, "at": int(time.time())}
    raise MetaError(f"IG_TOKEN 이 볼 수 있는 페이지 {len(pages)}개 가운데 @{want} 가 없습니다.")


def connect():
    """{'host','token','uid','username'} 또는 IG_TOKEN 이 없으면 None."""
    raw = (os.environ.get("IG_TOKEN") or "").strip()
    if not raw: return None
    mask(raw)
    d = None
    if os.path.exists(FILE):
        from cryptography.fernet import InvalidToken
        try:
            with open(FILE, "rb") as f: d = json.loads(_box(raw).decrypt(f.read()))
        except InvalidToken:
            print("IG_TOKEN 이 바뀌어 새로 연결합니다")
    if d is None:
        d = _discover(raw); _save(raw, d)
    mask(d["token"])
    if d["host"] == IGH and time.time() - d["at"] > RENEW_S:
        try:
            j = call("GET", "https://graph.instagram.com/refresh_access_token",
                     grant_type="ig_refresh_token", access_token=d["token"])
            d.update(token=j["access_token"], at=int(time.time())); mask(d["token"]); _save(raw, d)
            print("인스타 열쇠 연장 완료")
        except MetaError as e:
            print(f"::warning::인스타 열쇠 연장 실패: {e}")
    return d


if __name__ == "__main__":
    c = connect()
    if not c: raise SystemExit("깃허브 비밀값 IG_TOKEN 이 없습니다.")
    print(f"인스타 연결 완료: @{c['username']}")
