// 오류 신고·의견 구글 폼 주소 — 이 파일 한 곳에서만 관리한다. 화면마다 주소를 따로 적지 않는다.
//
// Apps Script 실행 로그에 찍힌 '미리 채우기' 주소를 종류별로 그대로 붙여 넣는다.
// 주소 안의 자리표시(CB_REFERENCE, CB_VERSION, CB_LANGUAGE, CB_WORD, CB_STRONG, CB_OS,
// CB_APP_VERSION, CB_FEATURE)는 앱이 신고하는 순간의 실제 값으로 바꾸고, 값이 없으면 그 칸을 뺀다.
//
// 비워 둔 종류는 GENERAL 을, GENERAL 도 비었으면 FALLBACK(빈 폼)을 연다.
window.CB_FORMS = {
  FALLBACK:        "https://docs.google.com/forms/d/e/1FAIpQLSezHzuW_BIs2ZsZXo0rpu-fkFK7jWTkZmb9LSlaT3SXtvOHsg/viewform",
  GENERAL:         "",
  BIBLE_TEXT:      "",
  WORD_ALIGNMENT:  "",
  DICTIONARY:      "",
  ENCYCLOPEDIA:    "",
  CROSS_REFERENCE: "",
  BUG_IOS:         "",
  BUG_ANDROID:     "",
  BUG_WEB:         ""
};
