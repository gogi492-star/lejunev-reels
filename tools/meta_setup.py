"""처음 한 번(그리고 토큰을 새로 받을 때) 실행 — 깃허브 액션 '메타 연결 설정'.

입력(깃허브 비밀값):
  META_APP_ID, META_APP_SECRET   : 메타 앱 기본 설정의 앱 ID·시크릿
  FB_USER_TOKEN                  : 그래프 API 탐색기에서 받은 페이스북 사용자 토큰(짧은 것 OK)
  THREADS_APP_SECRET             : 메타 앱의 스레드 사용 사례 설정에 있는 스레드 앱 시크릿
  THREADS_TOKEN                  : 스레드 사용자 토큰(짧은 것 OK)
  FB_PAGE_ID(선택)                : 인스타와 연결된 페이스북 페이지 ID. 없으면 첫 번째 페이지

하는 일:
  1) 페이스북 토큰 → 장기 토큰 → 페이지 토큰(만료 없음) → 인스타 비즈니스 계정 ID
  2) 스레드 토큰 → 장기 토큰(60일, 게시 프로그램이 주기적으로 연장) → 스레드 사용자 ID
  3) 결과를 secrets/tokens.enc 에 암호화해 저장(토큰 값은 절대 출력하지 않음)
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meta_common import FB, TH, call, load_tokens, save_tokens, mask

env = os.environ.get
tok = load_tokens()

# 1) 인스타(페이스북 로그인 방식)
fb = env("FB_USER_TOKEN")
if fb:
    mask(fb)
    j = call("GET", f"{FB}/oauth/access_token", grant_type="fb_exchange_token",
             client_id=env("META_APP_ID"), client_secret=env("META_APP_SECRET"), fb_exchange_token=fb)
    long_user = j["access_token"]; mask(long_user)
    pages = call("GET", f"{FB}/me/accounts", access_token=long_user, fields="id,name,access_token,instagram_business_account")["data"]
    want = env("FB_PAGE_ID") or "175621155818502"  # Metricool에 연결된 리쥬네브 페이지
    page = next((p for p in pages if not want or p["id"] == want), None)
    if not page:
        raise SystemExit(f"페이스북 페이지를 찾지 못했습니다(받은 페이지 {len(pages)}개). 토큰 권한에 pages_show_list가 있는지 확인하세요.")
    mask(page["access_token"])
    ig = (page.get("instagram_business_account") or {}).get("id")
    if not ig:
        ig = call("GET", f"{FB}/{page['id']}", fields="instagram_business_account", access_token=page["access_token"]).get("instagram_business_account", {}).get("id")
    if not ig:
        raise SystemExit(f"페이지 '{page['name']}'에 연결된 인스타 비즈니스 계정이 없습니다.")
    me = call("GET", f"{FB}/{ig}", fields="username", access_token=page["access_token"])
    tok.update(ig_user_id=ig, ig_username=me.get("username"), page_id=page["id"], page_name=page["name"],
               ig_page_token=page["access_token"], ig_set_at=int(time.time()))
    print(f"인스타 연결 완료: @{me.get('username')} (페이지: {page['name']})")

# 2) 스레드
th = env("THREADS_TOKEN")
if th:
    mask(th)
    try:
        j = call("GET", "https://graph.threads.net/access_token", grant_type="th_exchange_token",
                 client_secret=env("THREADS_APP_SECRET"), access_token=th)
        long_th = j["access_token"]
    except Exception as e:  # 이미 장기 토큰이면 교환이 거절됨 → 그대로 사용
        print(f"스레드 토큰 교환 생략: {str(e)[:80]}")
        long_th = th
    mask(long_th)
    me = call("GET", f"{TH}/me", fields="id,username", access_token=long_th)
    tok.update(threads_user_id=me["id"], threads_username=me.get("username"), threads_token=long_th,
               threads_refreshed_at=int(time.time()))
    print(f"스레드 연결 완료: @{me.get('username')}")

if not fb and not th:
    raise SystemExit("FB_USER_TOKEN 또는 THREADS_TOKEN 비밀값이 필요합니다.")
save_tokens(tok)
print("secrets/tokens.enc 저장 완료(암호화). 이제 FB_USER_TOKEN·THREADS_TOKEN 비밀값은 지워도 됩니다.")
