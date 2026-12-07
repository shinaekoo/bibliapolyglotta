# 구약 인용 성구 — 데이터 검증 보고서

만든 날: 2026-12-07 · 도구: `tools/build_quotes.py` (같은 원자료로 다시 돌리면 같은 결과)

## 원자료와 라이선스

| 자료 | 받은 판 | 라이선스 | 앱 탑재 |
|---|---|---|---|
| Bible Quotation Database (Luke Plant) | commit 4ef8a134be76284c7b17f1bfd4f79379c50b3d1a (2026-11-13) | 코드·DB 퍼블릭 도메인 선언 (LICENSE.txt: DB 는 창작물이 아닌 사실 자료이며 보호하는 곳을 위해 퍼블릭 도메인으로 둔다) | 장·절 연결만 앱에 탑재 |
| kalvesmaki.com NT Chart (A 안의 갈래) | A 에 담긴 것만 사용 (원 페이지 직접 받지 않음 — 작업 환경에서 403) | 확인하지 못함 | A 를 거쳐 장·절 연결만 |
| bible-researcher.com quote02 (A 안의 갈래) | A 에 담긴 것만 사용 (원 페이지 직접 받지 않음 — 작업 환경에서 403) | 확인하지 못함 | A 를 거쳐 장·절 연결만. 이 갈래 하나뿐인 관계는 앱에 넣지 않는다(암시가 섞임) |
| World English Bible — USFX (open-bibles 저장소 판) | commit 3c3298f0e12b14f279c3080851e07745d8403d0a (2026-11-27) | 퍼블릭 도메인 (World English Bible) | 인용 출처 교차 검증. 번역문은 쓰지 않음 |
| CrossWire QuotingPassages | 받지 못함 (작업 환경에서 403) | 퍼블릭 도메인으로 안내됨 (직접 확인 못 함) | 쓰지 않음 |
| 손 검토 목록 (tools/build_xref.py 의 Q) | 이 저장소 | 이 저장소 | 사람이 본문을 대조해 적은 히브리서 인용 36곳과 칠십인역 설명 |

- **Bible Quotation Database (Luke Plant)**: 레코드는 kalvesmaki.com 과 bible-researcher.com 의 표를 긁어 만든 것이다. 그 두 사이트의 선택·편집에 권리가 남는지는 확인하지 못했다. 두 사이트의 문장·번역문·표는 옮기지 않았다.
- **World English Bible — USFX (open-bibles 저장소 판)**: ebible.org 원본은 작업 환경에서 닿지 않아(403) 같은 본문을 담은 GitHub 판을 썼다. WEB 의 <x> 는 인용이 끝나는 절에 붙고, 암시도 일부 섞여 있다.

## 결과

| 항목 | 결과 |
|---|---|
| 원본 데이터 수 | A 1046행(range) · WEB 교차참조 449개 · 손 검토 36개 |
| 출처별 데이터 수 | kalvesmaki 327 · bible-researcher 719 · WEB 422(정경 66권 안, 모든 방향. 외경 27개 뺌) · 손 36 |
| 중복 제거 후 관계 수 | 703 (신약 범위·구약 범위가 겹치는 기록을 하나로) |
| 직접 인용 수 (앱) | 214 |
| 복합 인용 단락 수 (앱) | 26 (구약 출처 64곳) |
| 간접 인용 후보 수 | 237 (앱에 넣지 않음) |
| 검증 완료 수 | 278 (사람 확인 36 · 자동 본문 대조 242) |
| 검토 필요 수 | needs_review 344 · corroborated 78 · disputed 3 |
| 오류 제외 수 | 8 — 신약 → 신약 (이번 기능 범위 밖) 7, 구약 → 구약 (이번 기능 범위 밖) 1 |
| 실제 앱 탑재 수 | 관계 278 · 인용 단락 240 · 개별 장절 연결 683 |
| 인용에 사용된 구약 책 수 | 24 |
| 구약을 인용한 신약 책 수 | 16 |
| 언어별 부분 강조 지원 범위 | 없음 — 모든 언어에서 절 단위로만 강조한다(아래 「부분 강조」 참고) |
| 추가 DB 용량 | xref.json 31,546 바이트 (이전 손 목록만일 때 2,948) |
| 앱 용량 증가량 | 위 파일 증가분과 같음. 코드 증가는 커밋 차이 참고 |
| 검색 성능 | 장을 열 때 한 번 읽어 신약→기록, 구약→기록 두 찾기표를 만든다. 절마다는 표 한 번 찾기 |
| 라이선스 미확인 자료 | kalvesmaki.com·bible-researcher.com 원 표(A 를 거쳐서만 씀), CrossWire QuotingPassages(받지 못함) |

## 가장 많이 인용한 신약 책 (인용 단락 / 관계)

| 책 | 단락 | 관계 |
|---|---|---|
| 마태복음 | 40 | 46 |
| 로마서 | 40 | 55 |
| 히브리서 | 39 | 41 |
| 사도행전 | 26 | 32 |
| 누가복음 | 19 | 21 |
| 마가복음 | 17 | 20 |
| 고린도전서 | 13 | 13 |
| 요한복음 | 11 | 12 |
| 갈라디아서 | 8 | 8 |
| 베드로전서 | 7 | 7 |

## 신약에서 가장 많이 인용된 구약 책 (관계)

| 책 | 관계 |
|---|---|
| 시편 | 80 |
| 이사야 | 50 |
| 신명기 | 31 |
| 출애굽기 | 28 |
| 창세기 | 27 |
| 레위기 | 12 |
| 예레미야 | 6 |
| 호세아 | 6 |
| 스가랴 | 6 |
| 잠언 | 4 |

## 신약에서 가장 많이 인용된 구약 구절 (그 절을 담은 관계 수)

| 구절 | 관계 |
|---|---|
| 레위기 19:18 | 7 |
| 출애굽기 20:12 | 6 |
| 시편 118:26 | 6 |
| 출애굽기 20:13 | 5 |
| 출애굽기 20:14 | 5 |
| 신명기 5:16 | 5 |
| 시편 110:1 | 5 |
| 시편 118:22 | 5 |
| 창세기 2:24 | 4 |
| 출애굽기 3:6 | 4 |
| 출애굽기 20:15 | 4 |
| 시편 110:4 | 4 |

## 필수 사례

| 신약 | 구약 | 앱 | 상태 | 출처 | 메모 |
|---|---|---|---|---|---|
| MAT 1:23 | ISA 7:14 | MAT 1:23 ← ISA 7:14 | verified (direct_quote) | WEB · bible_researcher · kalvesmaki |  |
| MAT 2:15 | HOS 11:1 | MAT 2:15 ← HOS 11:1 | verified (direct_quote) | WEB · bible_researcher · kalvesmaki |  |
| MAT 3:3 | ISA 40:3 | MAT 3:3 ← ISA 40:3 | verified (direct_quote) | WEB · bible_researcher · kalvesmaki | 출처마다 구약 범위가 달라(3, 3-5) 본문 대조로 3 로 정함 |
| MAT 4:4 | DEU 8:3 | MAT 4:4 ← DEU 8:3 | verified (direct_quote) | WEB · bible_researcher · kalvesmaki |  |
| MAT 4:7 | DEU 6:16 | MAT 4:7 ← DEU 6:16 | verified (direct_quote) | WEB · bible_researcher · kalvesmaki |  |
| MAT 4:10 | DEU 6:13 | MAT 4:10 ← DEU 6:13 | verified (direct_quote) | WEB · bible_researcher · kalvesmaki |  |
| LUK 3:4-6 | ISA 40:3-5 | LUK 3:4-6 ← ISA 40:3-5 | verified (direct_quote) | WEB · bible_researcher · kalvesmaki | 출처마다 구약 범위가 달랐으나 본문 대조로 넓은 쪽이 맞음 |
| MAT 12:18-21 | ISA 42:1-4 | MAT 12:18-21 ← ISA 42:1-4 | verified (direct_quote) | WEB · bible_researcher · kalvesmaki | 출처마다 구약 범위가 달랐으나 본문 대조로 넓은 쪽이 맞음 |
| MAT 22:37 | DEU 6:5 | MAT 22:37 ← DEU 6:5 | verified (direct_quote) | WEB · bible_researcher · kalvesmaki |  |
| MAT 22:39 | LEV 19:18 | MAT 22:39 ← LEV 19:18 | verified (direct_quote) | WEB · bible_researcher · kalvesmaki |  |
| ACT 8:32-33 | ISA 53:7-8 | ACT 8:32-33 ← ISA 53:7-8 | verified (direct_quote) | WEB · bible_researcher · kalvesmaki | 출처마다 구약 범위가 달랐으나 본문 대조로 넓은 쪽이 맞음 |
| ROM 4:3 | GEN 15:6 | ROM 4:3 ← GEN 15:6 | verified (direct_quote) | WEB · bible_researcher · kalvesmaki |  |
| GAL 3:6 | GEN 15:6 | GAL 3:6 ← GEN 15:6 | verified (direct_quote) | bible_researcher · kalvesmaki |  |
| HEB 8:8-12 | JER 31:31-34 | HEB 8:8-12 ← JER 31:31-34 | verified (direct_quote) | WEB · bible_researcher · hand · kalvesmaki |  |
| HEB 10:5-7 | PSA 40:6-8 | HEB 10:5-7 ← PSA 40:6-8 | verified (direct_quote) | WEB · bible_researcher · hand · kalvesmaki |  |
| MRK 1:2 | MAL 3:1 | MRK 1:2 ← MAL 3:1 | verified (composite_quote) | WEB · bible_researcher · kalvesmaki |  |
| MRK 1:2 | EXO 23:20 | MRK 1:2 ← EXO 23:20 | needs_review (direct_quote) | bible_researcher | bible-researcher.com 하나뿐(그 표는 암시까지 담는다) — 본문은 겹침 |
| MRK 1:3 | ISA 40:3 | MRK 1:2-3 ← ISA 40:3 | verified (composite_quote) | WEB · bible_researcher · kalvesmaki | 출처마다 구약 범위가 달라(3, 3-5) 본문 대조로 3 로 정함 |

## 복합 인용 단락

평행 본문 표시(=)는 구약 출처끼리 KJV 에서 6낱말 이상 이어서 같은 경우 — 서로 다른 말을 엮은 것이 아니라 같은 말이 두 곳에 있는 것(십계명 등)일 수 있다.

- 마 15:4: 출 20:12, 출 21:17, 신 5:16 (=)
- 마 19:18-19: 출 20:12-16, 신 5:16-20, 레 19:18 (=)
- 마 21:13: 사 56:7, 렘 7:11
- 마 24:29: 사 13:10, 사 34:4
- 막 1:2-3: 사 40:3, 말 3:1
- 막 7:10: 출 20:12, 신 5:16 (=)
- 막 11:17: 사 56:7, 렘 7:11
- 눅 10:27: 레 19:18, 신 6:5
- 눅 18:20: 출 20:12-16, 신 5:16-20 (=)
- 요 15:25: 시 35:19, 시 69:4 (=)
- 행 3:22-23: 신 18:15-16, 신 18:18-19
- 행 3:25: 창 22:18, 창 26:4, 창 28:14 (=)
- 행 7:32-34: 출 3:5-8, 출 3:10
- 행 7:40: 출 32:1, 출 32:23 (=)
- 행 13:22: 삼상 13:14, 시 89:20
- 롬 2:6: 시 62:12, 잠 24:12 (=)
- 롬 3:10-18: 시 5:9, 시 10:7, 시 14:1-3, 시 36:1, 시 53:1-3, 시 140:3, 사 59:7-8 (=)
- 롬 9:9: 창 18:10, 창 18:14 (=)
- 롬 9:25-28: 호 1:10, 호 2:23, 사 10:22 (=)
- 롬 11:3: 왕상 19:10, 왕상 19:14 (=)
- 롬 13:9: 출 20:13-15, 출 20:17, 레 19:18, 신 5:17-19
- 롬 15:9: 삼하 22:50, 시 18:49 (=)
- 고후 6:16: 레 26:12, 렘 32:38, 겔 37:27 (=)
- 엡 6:2-3: 출 20:12, 신 5:16 (=)
- 히 1:5: 삼하 7:14, 시 2:7
- 히 13:5: 신 31:6, 수 1:5 (=)

복합 단락 26개 중 평행 본문이 섞인 것 16개.

## 사람이 확인해야 할 것

- **라이선스**: 저장소 A 는 DB 를 퍼블릭 도메인으로 선언하고 "창작물이 아닌 사실 자료"라고 밝힌다. 그러나 그 기록을 뽑아 온 kalvesmaki.com·bible-researcher.com 의 표(어떤 구절을 인용으로 골랐는지의 선택)에 원 작성자의 권리가 남는지는 이 도구로 판단할 수 없다. 앱에 넣은 것은 장·절 연결 정보뿐이고 두 사이트의 번역문·설명문·표는 하나도 옮기지 않았다. 유료 판을 내기 전에 확인을 권한다.
- **needs_review 344개, corroborated 78개, disputed 3개**: `review.csv` 에서 '검토 필요 사유' 로 걸러 볼 수 있다. 사람이 보고 맞으면 `tools/build_xref.py` 의 손 목록(Q)에 옮겨 적으면 verified 로 들어간다.
- **자동 검증의 한계**: verified 중 사람이 보지 않은 것은 원자료(kalvesmaki 또는 WEB) + KJV 본문 낱말 대조(공통 연속 4낱말, 또는 3낱말+내용어 3개)를 통과한 것이다. 칠십인역을 따른 인용처럼 KJV 구약과 말이 다른 곳은 대조에서 떨어져 corroborated 로 남는다.
- **부분 강조**: 신약 절 안에서 인용 도입부("기록되었으되")와 인용문을 가르는 위치 자료는 원자료에 없다. 영어 위치를 다른 언어에 옮겨 쓰지 않는다는 원칙에 따라, 이번에는 절 단위 강조만 넣었다. 자료 구조는 따로 둘 수 있게 비워 두었다.
- **칠십인역**: 앱에 칠십인역 본문이 없다. 손 목록의 칠십인역 설명(성격 g)은 그대로 두었고, 본문 추가는 라이선스 확인 뒤 따로 할 일이다.
- **받지 못한 자료**: CrossWire QuotingPassages, ebible.org 원본은 작업 환경의 네트워크에서 닿지 않았다(403). WEB 은 같은 퍼블릭 도메인 본문을 담은 open-bibles 저장소 판으로 대신했다. kalvesmaki.com·bible-researcher.com 원 페이지도 직접 받지 않았고 A 에 담긴 것만 썼다 — 그래서 이 둘과 A 는 독립된 검증 출처로 세지 않았다.

## 제외한 기록 (앞 30개)

- WEB: 2KI 12:4 ← EXO 30:12 — 구약 → 구약 (이번 기능 범위 밖)
- WEB: JHN 7:52 ← MAT 4:13 — 신약 → 신약 (이번 기능 범위 밖)
- WEB: JHN 15:20 ← JHN 13:16 — 신약 → 신약 (이번 기능 범위 밖)
- WEB: JHN 18:9 ← JHN 6:39 — 신약 → 신약 (이번 기능 범위 밖)
- WEB: 1TI 5:18 ← LUK 10:7 — 신약 → 신약 (이번 기능 범위 밖)
- WEB: 2PE 1:17 ← MAT 17:5 — 신약 → 신약 (이번 기능 범위 밖)
- WEB: 2PE 1:17 ← MRK 9:7 — 신약 → 신약 (이번 기능 범위 밖)
- WEB: 2PE 1:17 ← LUK 9:35 — 신약 → 신약 (이번 기능 범위 밖)
