---
name: "lejunev-reel-maker"
description: "대표님이 리쥬네브 자사몰(le-junev.com) 상품 링크를 주며 인스타 릴스를 만들어 달라거나 올려 달라고 할 때 사용. 드라이브 사진→풀스크린 릴스(음악 포함)→캡션→GitHub→Metricool 예약→링크 페이지·ManyChat 안내까지 한 번에 진행."
---

# 리쥬네브 상품 링크 → 인스타 릴스 자동 제작·게시 (2026.12.31 v5 — 할수록 나아지기)

대표님이 상품 링크(+시간)를 주면 아래 순서로 **풀스크린 9:16 릴스(음악 포함) + 캡션 + 예약 + 링크 페이지 갱신**까지 끝내고, 대표님께는 ManyChat 복제만 부탁한다. 규칙은 저장소의 배움노트가 기준이다.

## 가장 먼저: 배움노트
- 0단계에서 저장소를 받은 뒤 `CLAUDE.md`, `docs/배움노트.md`, `docs/릴스_배움노트.md`를 읽는다.
- **이 스킬과 부딪히면 배움노트가 우선이다.** 이 스킬에 적힌 형식·문구·횟수·시간은 고정 규칙이 아니라 출발점이다. 바꾸지 않는 것은 배움노트의 '지킬 선'뿐이다.
- 만들 때마다 지난번과 다른 것을 한 가지 정하고 예상 숫자를 먼저 적는다. 끝나면 배움노트를 고쳐 저장한다.
- 휴대폰으로 찍은 실제 영상을 먼저 쓴다. 없으면 15초 촬영 목록을 먼저 보내고, 대표님이 "사진으로 해"라고 할 때 사진 릴스를 만든다.

## 지금 쓰는 원칙 (지킬 선이 아닌 것은 숫자를 보고 바꾼다)
- 순서: **착용컷 → 가방컷 → 착용컷**. 착용(모델)컷이 없으면 만들지 말고 대표님께 알린다.
- **풀스크린**: 배경·카드 없이 사진이 화면을 꽉 채움. 요즘스럽고 세련되게(얇은 글씨, 로고). 굵은 테두리 자막 같은 옛날 스타일 금지.
- **가격 금지**(영상·캡션). **"동대문", "2004년부터 직접 만드는" 같은 연혁 문구 금지.**
- **음악 필수.** 매번 형식·음악을 다르게. 목표는 공유·저장·좋아요.
- 페이지에 있는 사실만. 방수·노트북 인치·"최저가" 등 확인 안 된 표현 금지. 캐릭터를 AI로 만들거나 로고 편집 금지(정품 사진만).
- 상품페이지의 "SOLD OUT" 글자는 숨은 템플릿 문구다. 품절로 판단하지 않는다.

## 0단계. 작업 환경
1. `mcp__claude-code-remote__add_repo` owner `gogi492-star`, repo `lejunev-reels`, access `push` → 안내된 명령으로 `/home/claude/lejunev-reels`에 clone(이미 있으면 `git pull`).
2. 엔진: `tools/reel_engine.py`, 기록: `history.json`, 링크 페이지: `index.html` + `img/`, 영상 보관: `reels/`.
3. 로고: `img/logo.png` (LEJUNEV 검정 이탤릭 워드마크).

## 1단계. 상품 정보
- WebFetch로 상품 링크를 열어 상품명("리쥬 ~~"), 사이즈, 스트랩, 무게, 색상, 라이선스 확인.
- 상품번호(product_no)를 찾아 직접 링크를 만든다: `https://le-junev.com/product/detail.html?product_no=NNNN`
- 작업 공간 셸에서 le-junev.com은 403으로 막힌다. 사진은 2단계 드라이브로.

## 2단계. 사진 (구글 드라이브)
- 대표님 Apps Script가 매시간 "리쥬네브 상품사진/상품명_상품번호/" 폴더에 저장한다. `01_…`=상품 갤러리, `상세_NN_…`=상세페이지(착용컷은 주로 `상세_NN_02_model.jpg` 같은 세로로 긴 이미지).
- Drive 커넥터 search_files로 폴더·파일 찾기 → download_file_content. 결과가 크면 tool-results JSON에 base64 `content`로 저장됨 → python으로 디코드.
- 약 8MB 넘는 파일은 다운로드 실패 → 같은 폴더 `_조각/파일명.partNN`(1.5MB 조각)을 순서대로 받아 이어 붙인다.
- 긴 상세 이미지는 흰 줄(행 표준편차<4, 평균>235) 기준으로 잘라 높이 200px 넘는 조각만 개별 사진으로 쓴다. 조각들을 이어 붙인 미리보기를 Read로 보고 착용컷·가방컷·디테일컷을 고른다.
- 폴더나 착용컷이 없으면: 대표님께 "Apps Script에서 syncProducts(새 상품) 또는 splitAll(큰 사진) 실행"을 부탁한다.

## 3단계. 형식 고르기 (history.json 기준, 직전 3편과 겹치지 않게)
| 형식 | 첫 화면 후킹 | 노리는 반응 |
|---|---|---|
| lookbook | 어떤 룩에도 툭 / 가볍게 메는 ~ | 저장 |
| outfit3 | 가방 하나로 3가지 룩 | 저장 |
| whatfits | 이 정도는 들어가야죠 | 저장·댓글 |
| pickcolor | 너는 어떤 색? 댓글로 | 댓글 |
| sendfriend | 스누피 좋아하는 친구 태그 | 공유 |
| forwho | 통학러·출근러에게 추천 | 공유·저장 |
| realfit | (실제 영상) 이 작은 가방에 이게 다 들어갈까? | 저장·공유 |
| howto | (실제 영상) 작은 가방 짐 싸는 법 / 정품 구별법 | 저장 |
| store | (실제 영상) 매장의 하루, 대표님·직원이 고른 가방 | 공유·신뢰 |
| trend | (실제 영상) 그 주 유행 릴스 형식 따라하기 | 비팔로워 도달 |
- 실제 영상 형식(realfit/howto/store/trend)을 사진 형식보다 우선한다. 주간 구성은 배움노트의 실험과 지난 숫자를 보고 정한다.
- transition(stack/fade/whip/flash), text(bottom/center/top), music(lofi/upbeat/chill/acoustic)도 직전과 다르게.
- 일주일에 1~2편은 유행 인스타 음원: WebSearch로 그 주 릴스 인기 음원을 찾아 분위기 맞는 곡을 고르고 `music: none`으로 렌더 → Metricool `instagramData.audioConfiguration`에 곡을 넣는다(비즈니스 계정+FB 페이지 필요, 거절되면 자체 음악 버전으로). 게시 후엔 음원 변경 불가.

## 4단계. 영상 만들기
### 실제 영상이 있을 때 (우선)
- ffmpeg로 1080×1920으로 자르고, 좋은 2~5초 구간만 골라 박자에 맞춰 잇는다. 전체 7~15초.
- 현장 소리를 살리고 음악은 낮게 섞는다(유행 음원 버전이면 현장 소리만).
- 글씨는 첫 장면 질문 하나 + 필요한 곳만. 매 영상 상단 고정 로고는 넣지 않는다. 색·밝기만 가볍게 보정.
- 상품 영상은 착용 → 가방 → 착용 순서, 한 영상에 한 가방만.
### 사진만 있을 때 (reel_engine.py, 대표님이 사진으로 하라고 했을 때만)
- 장면 5~7개 + 엔딩, 15~20초. 첫 장면=착용컷+후킹, 가운데=가방컷(흰 배경은 `focus: "contain", light: true`), 끝 장면 앞=착용컷.
- 라벨은 짧은 영문(WEAR, SIZE, STRAP, COLORS, STYLE), head 12자 안팎, sub 20자 안팎.
- end: `en` 영문 상품명, `kr` 한글 상품명, `cta` "프로필 링크에서 구매  →" 또는 "댓글에 '링크' 남기면 DM  →", `url` le-junev.com.
- config 키와 예시는 엔진 파일 맨 위 docstring 참고. `python3 tools/reel_engine.py config.json` (1~3분).

## 5단계. 검수 (보내기 전 반드시)
- ffprobe: 1080×1920, 길이, 오디오 트랙(음원 버전이면 없음).
- `ffmpeg -i out.mp4 -vf "fps=0.5,scale=270:-1,tile=5x2" -frames:v 1 contact.png` → Read로 확인.
- 확인: 착용→가방→착용 순서, 글씨가 가방을 가리거나 흰 배경에서 안 보이지 않는지, 이웃 사진 조각·글자 남음 없는지, 가격·연혁 문구 없음.

## 6단계. 캡션
```
[첫 화면과 같은 후킹 + 검색어] 🎒

리쥬 [상품명]
[사이즈] / [핵심 1가지]
[컬러 나열]

💬 댓글에 '링크' 남기면 DM으로 바로 보내드려요
👉 프로필 링크에서도 구매 가능

📌 [상황] 찾고 있었다면 저장해두고
💌 [캐릭터] 좋아하는 친구한테 보내주세요

#[제품종류] #[캐릭터가방] #리쥬네브 #[타깃] #[스타일]
```
- 해시태그 관련 있는 5개. 저장·공유 문장은 매번 표현을 바꾼다(형식에 맞춰: pickcolor면 "댓글로 색 골라주세요").
- 위 틀은 판매 글에만 쓴다. 판매 글이 아닌 영상(매장·정보·사람)은 이야기 한두 줄 + 질문 하나, '나'의 말투, 링크 안내 없이.
- 링크 안내 문구도 매번 표현을 바꾸고, 같은 문장을 2편 연속 쓰지 않는다.
- 캡션 링크는 인스타에서 눌리지 않으므로 URL을 캡션에 넣지 않는다. 상품 링크는 ManyChat DM과 링크 페이지로 보낸다.
- 첫 댓글: "도매·입점 문의는 DM 주세요 🙂"

## 7단계. 업로드·예약
1. 영상을 `reels/상품영문_YYYYMMDD.mp4`로 저장.
2. 링크 페이지 `index.html`의 `<!-- 새 릴스 상품은 맨 위에 추가 -->` 바로 아래에 카드 추가(기존 카드 형식 복사: href=상품 직접 링크, img=img/상품영문.jpg 착용컷 800px 내외 jpg, tag, name, desc 한 줄, "구매하러 가기 →").
3. `history.json`에 date, product, format, transition, text, music, hook, cta, video 추가.
4. commit(메시지 끝에 지정된 Co-Authored-By/Claude-Session 줄) → push.
5. 영상 URL: `https://raw.githubusercontent.com/gogi492-star/lejunev-reels/main/reels/파일명.mp4` (push 후 1분 내 열림).
6. Metricool createScheduledPost: blogId 7325165, 시간대 Asia/Seoul, providers instagram, instagramData {type: "REEL", showReelOnFeed: true}, media [raw URL], text 캡션, firstCommentText, publicationDate. 대표님이 시간+"올려줘"면 승인된 것. 시간 없으면 평일 저녁 8~9시 제안. 하루 1편(저녁 8시 50분)을 넘기지 않고, 이미 예약된 글(getScheduledPosts)과 같은 가방·같은 형식이 붙지 않게 날짜를 잡는다.
7. 게시 확인은 getScheduledPosts의 status PUBLISHED, publicUrl.

## 8단계. 대표님께 전달 (짧게)
- SendUserFile로 MP4, 캡션은 코드블록, 예약 시간.
- ManyChat 안내(무료 플랜은 게시물마다 따로): "게시되면 ManyChat → Automation → 조쿨백팩 자동화 ⋯ → Duplicate → 새 릴스 선택 → DM 문구 상품명과 '보러가기' 버튼 링크를 [상품 직접 링크]로 → Set Live. 테스트는 다른 계정으로 '링크' 댓글(내 계정 댓글엔 반응 안 함)."
- 링크 페이지에 새 상품이 올라갔다고 한 줄.

## 9단계. 배우고 고치기 (게시 7일 후, 매주 점검 때)
- `docs/릴스_배움노트.md`의 '매주 도는 순서'대로 메트리쿨 숫자를 받아 `tools/reel_learn.py`로 기록하고 실험을 판정한다.
- 결과에 따라 배움노트의 규칙을 바꿔 쓴다. 틀린 규칙은 지우고 이유를 기록에 남긴다.
- 이 스킬의 내용이 틀린 것으로 드러나면 대표님께 스킬도 고치자고 알린다.

## 도매용 요청일 때
- 소비자용과 섞지 않는다. 라인업·컬러 위주, 엔딩 cta "도매·입점 문의 DM  →", 캡션에도 도매 문의 안내. 도매 가격·최소수량은 대표님이 준 값만.

## 참고 주소
- 인스타 @junevk_kyj_ · 링크 페이지 https://gogi492-star.github.io/lejunev-reels/ · 전체 가방 https://le-junev.com/product/list.html?cate_no=74 · 도매 DM https://ig.me/m/junevk_kyj_