// 오류 신고·의견 구글 폼 주소 — 이 파일 한 곳에서만 관리한다. 화면마다 주소를 따로 적지 않는다.
//
// 폼의 '미리 채워진 링크'를 바탕으로 종류별 주소를 만든다. 주소 안의 자리표시
// (CB_REFERENCE, CB_VERSION, CB_LANGUAGE, CB_WORD, CB_STRONG, CB_OS, CB_APP_VERSION, CB_FEATURE, CB_CTYPE)는
// 앱이 신고하는 순간의 실제 값으로 바꾸고, 값이 없으면 그 칸을 뺀다.
// 비워 둔 종류는 GENERAL 을, GENERAL 도 비었으면 FALLBACK(빈 폼)을 연다.
//
// 폼의 칸 번호(entry.…) — 2026-12-13 미리 채워진 링크에서 옮김
//   신고 유형 1745216910
//   A 콘텐츠 오류:  구절 1431909293 · 번역본 1255695421 · 콘텐츠 종류 430390363
//   B 단어 연결:    구절 1531152381 · 번역본 1703104905 · 단어 115446644 · Strong 2050879481
//   C 앱 기능 오류: 운영체제 622628760 · 앱 버전 1906061374
//   D 의견·제안:    화면 또는 기능 2122513871
(function () {
  var F = "https://docs.google.com/forms/d/e/1FAIpQLSezHzuW_BIs2ZsZXo0rpu-fkFK7jWTkZmb9LSlaT3SXtvOHsg/viewform";
  var T = {   // 신고 유형 — 폼의 선택지 글자와 한 글자도 달라서는 안 된다
    content: "성경 본문 및 콘텐츠 오류 / Content error",
    align:   "단어 연결 및 번역 매칭 오류 / Word alignment error",
    tech:    "앱 기능 및 작동 오류 / Technical issue"
  };
  var e = encodeURIComponent;
  var A = F + "?usp=pp_url&entry.1745216910=" + e(T.content) +
          "&entry.1431909293=CB_REFERENCE&entry.1255695421=CB_VERSION&entry.430390363=CB_CTYPE";
  var B = F + "?usp=pp_url&entry.1745216910=" + e(T.align) +
          "&entry.1531152381=CB_REFERENCE&entry.1703104905=CB_VERSION&entry.115446644=CB_WORD&entry.2050879481=CB_STRONG";
  var C = F + "?usp=pp_url&entry.1745216910=" + e(T.tech) +
          "&entry.622628760=CB_OS&entry.1906061374=CB_APP_VERSION";
  window.CB_FORMS = {
    FALLBACK:        F,
    GENERAL:         F + "?usp=pp_url&entry.2122513871=CB_FEATURE",
    BIBLE_TEXT:      A,
    WORD_ALIGNMENT:  B,
    DICTIONARY:      A,
    ENCYCLOPEDIA:    A,
    CROSS_REFERENCE: A,
    BUG_IOS:         C,
    BUG_ANDROID:     C,
    BUG_WEB:         C
  };
  // A 쪽 '콘텐츠 종류' 선택지 (CB_CTYPE). 폼의 글자와 같아야 골라진다 — 다르면 그 칸만 비어 열린다.
  window.CB_CTYPES = {
    bible:   "성경 본문 / Bible text",
    dict:    "사전 및 어휘 해설 / Dictionary & vocabulary",
    atlas:   "도감 / Encyclopedia",
    geo:     "성경 지리 및 지도 / Geography & maps",
    people:  "인물 및 관계도 / People & relationships",
    history: "역사 및 연대표 / History & timeline",
    xref:    "관주 및 인용 구절 / Cross-references",
    other:   "기타 / Other"
  };
})();
