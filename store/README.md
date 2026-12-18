# 스토어 출시 준비 — Google Play · App Store

이 폴더에 올릴 것이 다 있다. 그림은 `python3 tools/build_store.py` 로 다시 만든다.

| 파일 | 쓰는 곳 |
|---|---|
| `play-icon-512.png` | 플레이 › 앱 아이콘 (512×512) |
| `play-feature-ko.png` · `-en.png` | 플레이 › 그래픽 이미지 (1024×500) |
| `screenshots/play-phone/{ko,en}/` | 플레이 › 휴대전화 스크린샷 (1080×1920, 8장) |
| `screenshots/play-foldable/{ko,en}/` | 플레이 › 폴더블 스크린샷 — 펼친 1:1(1840×1840)·펼친 4:3(1920×1440)·접은 바깥 화면 10:16(1080×1728) 한 장씩 |
| `screenshots/play-tablet/{ko,en}/` | 플레이 › 7인치·10인치 태블릿 스크린샷 (1200×1920) |
| `ios-icon-1024.png` | 앱 아이콘(앱에 이미 들어 있음 — `ios/…/AppIcon.appiconset`) |
| `screenshots/ios-phone/{ko,en}/` | App Store › iPhone 6.9″ (1290×2796) |
| `screenshots/ios-ipad/{ko,en}/` | App Store › iPad 13″ (2048×2732) |
| `listing/ko.md` · `listing/en.md` | 이름·짧은 설명·자세한 설명·키워드·새 소식 |

---

## 1. Google Play

### 올릴 파일
GitHub › Releases › **latest** 의 `ConnectBible-1.0.N.aab` (업로드 키로 서명돼 있다).
- 앱 ID: `kr.bible.connect` — 한 번 올리면 바꿀 수 없다.
- 대상 API 36 (2026-08-31 기준 충족).
- 첫 업로드 때 **Play 앱 서명** 사용에 동의한다(업로드 키는 지금 쓰는 키 그대로).

### 계정에 따라 다른 것
- **개인 계정(2023-11-13 이후 만듦):** 정식 출시 전에 **비공개 테스트 — 테스터 12명 이상이 14일 연속** 참여해야 한다.
  테스트 › 비공개 테스트 트랙에 AAB 를 올리고 테스터 이메일 목록(구글 그룹도 됨)을 넣은 뒤, 14일이 지나면 '프로덕션 액세스 신청'.
- **조직 계정:** 이 조건이 없다. 대신 D-U-N-S 번호가 필요하다.

### 앱 콘텐츠(정책) 답변
- **개인정보처리방침:** https://connectbible.app/legal/privacy.html
- **광고:** 없음 (앱에는 광고가 없다. 광고는 웹사이트에만)
- **앱 액세스:** 모든 기능을 로그인 없이 쓸 수 있음
- **콘텐츠 등급(IARC):** 범주 '참고·뉴스·교육'. 폭력·성·약물·도박·사용자 간 소통·위치 공유 모두 '아니요' → 전체이용가 예상
- **타겟 연령:** 만 13세 이상 (아동용으로 만들지 않았다 — 가족 정책 대상 아님)
- **뉴스 앱:** 아니요 · **정부 앱:** 아니요 · **금융 기능:** 없음 · **건강:** 없음
- **데이터 보안:**
  - 데이터를 수집하나요? **예** · 공유하나요? **아니요**
  - 전송 중 암호화: **예**(HTTPS) · 사용자가 삭제를 요청할 수 있나요? **예**(설정에서 통계를 끄면 기기의 보관분도 지움 / 문의 메일로 요청)
  - 수집 항목 — 모두 '분석' 목적, 선택 사항(사용자가 끌 수 있음), 사용자 신원과 연결 안 됨
    - 앱 활동: 앱 상호작용, 앱 내 검색 기록
    - 앱 정보 및 성능: 비정상 종료 로그(오류 메시지), 기타 앱 성능 데이터
    - 기기 또는 기타 ID: 앱이 만든 무작위 익명 ID
    - 대략적인 위치: IP 로 나라만 정하고 IP 는 버림 (보수적으로 신고)
  - 묵상 내용·하이라이트는 기기에만 저장 → 수집 아님
  - 오류 신고(구글 폼)·의견(메일)은 사용자가 누를 때 **기기 브라우저·메일 앱**으로 열리고, 사용자가 그 밖에서 직접 제출한다.
    앱이 보내는 것이 아니므로 보통은 신고하지 않아도 되지만, 보수적으로 하려면 다음을 더한다 —
    '개인 정보 › 이메일 주소'(선택, 목적: 개발자 커뮤니케이션), '앱 활동 › 기타 사용자 생성 콘텐츠'(선택, 목적: 앱 기능),
    '앱 정보 및 성능 › 기타 앱 성능 데이터'(운영체제·앱 버전). 애플 영양 성분표도 같은 기준(연락처 정보 › 이메일 주소, 사용자 콘텐츠 › 기타, 목적 '앱 기능').
- **스토어 설정:** 카테고리 '도서/참고자료', 연락처 이메일(필수), 웹사이트 https://connectbible.app

---

## 2. App Store (iOS)

### 앱은 준비됐다
`ios/` — 안드로이드와 같은 방식으로 `web/` 을 통째로 담아 WKWebView 로 띄운다(인터넷 없이 동작).
- 번들 ID: `kr.bible.connect` · iPhone·iPad 모두 · iOS 15 이상
- 바깥 링크(지도·사전 사이트·구글 폼)는 Safari 로 연다. 사용 통계의 platform 은 `ios`.
- 수출 규정(암호화) 질문은 Info.plist 에 '아니요'로 답해 두었다.
- 빌드: GitHub Actions **iOS build** — ios/ 가 바뀌면 서명 없이 빌드만 확인하고,
  **Run workflow › upload 켜기** 로 돌리면 서명해서 App Store Connect(TestFlight)에 올린다.

### 대표님이 하실 일
1. **Apple Developer Program 가입** (연 99달러). 개인사업자는 '개인'으로 가입한다 — 스토어에 판매자 이름이 대표자 실명으로 보인다.
   회사 이름(Branch & Fruits)으로 보이려면 '조직'으로 가입해야 하고 법인·D-U-N-S 번호가 필요하다.
2. **App Store Connect › 앱 › +** 로 새 앱 만들기: 플랫폼 iOS, 이름 Connect Bible, 기본 언어 한국어, 번들 ID `kr.bible.connect`
   (번들 ID 가 목록에 없으면 developer.apple.com › Identifiers 에서 먼저 등록), SKU 아무거나(예: connectbible).
3. **API 키 만들기:** App Store Connect › 사용자 및 액세스 › 통합 › App Store Connect API › 키 생성(접근 권한 'App 관리').
   `.p8` 파일을 받고 **키 ID**·**Issuer ID** 를 적어 둔다. Team ID 는 developer.apple.com › Membership.
4. GitHub 저장소 › Settings › Secrets › Actions 에 넣기:
   `APPLE_TEAM_ID`, `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8_BASE64`(p8 파일을 base64 로 — 맥: `base64 -i AuthKey_XXXX.p8 | pbcopy`)
   — 이 값들은 채팅에 붙이지 말고 GitHub 에 직접 넣는다.
5. Actions › **iOS build** › Run workflow › upload 켜기 → TestFlight 에 빌드가 올라온다.
6. App Store Connect 에서 스크린샷·설명(listing)·아래 답변을 넣고 **심사 제출**.

### 앱 개인정보(영양 성분표) 답변
- 추적(Tracking)에 쓰는 데이터: **없음**
- 사용자와 연결되지 않은 데이터(모두 '분석' 목적):
  - 사용 데이터 › 제품 상호작용 · 검색 기록
  - 진단 › 기타 진단 데이터(오류 메시지)
  - 식별자 › 기기 ID(앱이 만든 무작위 ID)
  - 위치 › 대략적인 위치(나라만)
- 연령 등급: 모든 질문 '없음' → 4+
- 카테고리: 주 '참고', 보조 '도서' · 가격 무료 · 저작권: 2026 Branch & Fruits

### 심사 메모(App Review Information › Notes)에 넣을 글
```
Connect Bible is a parallel Bible for study. All texts, dictionaries and maps are bundled in the app and work offline; no login is required.
How to try the main features:
1. Tap any word once — the matching words in the other languages are highlighted.
2. Tap the same word again — a dictionary (Hebrew/Greek/Latin/English), a place with a map, or a person opens.
3. Tap the light bulb next to the book name for book information and a timeline.
4. Settings tab: menu language (10 languages), text size, text languages, notes backup.
The app collects anonymous usage statistics (PostHog), which the user can turn off in Settings › About & sources.
```
애플은 '웹을 감싸기만 한 앱'(지침 4.2)을 반려하기도 한다. 반려되면 위 메모처럼 앱에 담긴 자료와 오프라인 동작,
웹에 없는 기능(묵상·백업·하이라이트·언어 순서)을 다시 설명해 이의를 제기한다.
