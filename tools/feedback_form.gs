/**
 * Connect Bible · 오류 신고 및 의견 — 구글 폼과 관리 시트를 한 번에 만든다.
 *
 * 쓰는 법
 *   1. https://script.google.com → 새 프로젝트 → 이 파일 내용을 통째로 붙여 넣고 저장
 *   2. 위쪽 함수 고르기에서 setup 을 고르고 ▶ 실행 → 권한 허용(폼·시트·메일·트리거)
 *   3. 아래 '실행 로그'에 나오는 CONFIG {...} 한 줄을 복사해 Claude 에게 준다
 *      → 앱의 신고 단추들이 이 폼을 칸이 미리 채워진 채로 연다.
 *   setup 은 한 번만 돌린다(다시 돌리면 폼과 시트가 또 생긴다).
 *
 * 만들어지는 것
 *   - 폼: 한·영 병기, 로그인·이메일 수집 없음, 신고 유형에 따라 A~D 로 갈라졌다가 마지막 쪽(이메일, 선택)으로
 *   - 시트 'Connect Bible 오류 접수': 응답 + 관리 칸(접수번호·우선순위·처리 상태·중복·처리 내용·반영 버전·완료일·회신)
 *   - 트리거: 응답이 들어오면 접수번호(CB-00001)와 '신규'를 적고 관리자에게 메일,
 *             월요일 아침 주간 보고 메일, 시트를 열면 'Connect Bible' 메뉴(완료 건 회신 메일 보내기)
 * 파일 올리기 질문은 넣지 않는다 — 넣으면 구글 로그인이 필요해진다.
 */

const ADMIN_EMAIL = '';   // 비우면 이 스크립트를 실행한 계정으로 보낸다
const PRIVACY_URL = 'https://connectbible.app/legal/privacy.html';
const TZ = 'Asia/Seoul';

const TYPES = {
  content: '성경 본문 및 콘텐츠 오류 / Content error',
  align:   '단어 연결 및 번역 매칭 오류 / Word alignment error',
  tech:    '앱 기능 및 작동 오류 / Technical issue',
  ui:      '화면 및 사용성 개선 / UI & UX feedback',
  feature: '새로운 기능 제안 / Feature request',
  other:   '기타 의견 / Other feedback'
};
const CTYPES = {
  bible:   '성경 본문 / Bible text',
  dict:    '사전 및 어휘 해설 / Dictionary & vocabulary',
  atlas:   '도감 / Encyclopedia',
  geo:     '성경 지리 및 지도 / Geography & maps',
  people:  '인물 및 관계도 / People & relationships',
  history: '역사 및 연대표 / History & timeline',
  xref:    '관주 및 인용 구절 / Cross-references',
  other:   '기타 / Other'
};
const PLATS = { ios: 'iOS', android: 'Android', web: 'Web' };
const FREQ = ['항상 / Always', '간헐적으로 / Sometimes', '한 번 발생 / Only once'];
const ADMIN_COLS = ['접수번호', '우선순위', '처리 상태', '중복 신고', '처리 내용', '반영 버전', '처리 완료일', '회신 여부'];
const PRIORITY = ['Critical', 'High', 'Normal', 'Low'];
const STATUS = ['신규', '검토 중', '수정 중', '완료', '보류'];

function setup() {
  const form = FormApp.create('Connect Bible · 오류 신고 및 의견 / Report an Issue & Feedback');
  form.setTitle('Connect Bible\n오류 신고 및 의견 보내기 · Report an Issue & Share Feedback');
  form.setDescription(
    'Connect Bible을 이용해 주셔서 감사합니다.\n이용 중 발견하신 오류나 불편 사항, 새로운 기능에 대한 제안을 보내주세요. ' +
    '여러분의 소중한 의견은 더 나은 Connect Bible을 만드는 데 활용됩니다.\n\n' +
    'Thank you for using Connect Bible. Please share any issues, corrections, or suggestions you may have. ' +
    'Your feedback helps us improve Connect Bible.');
  form.setCollectEmail(false);
  form.setLimitOneResponsePerUser(false);
  form.setAllowResponseEdits(false);
  form.setPublishingSummary(false);
  form.setProgressBar(true);
  form.setShuffleQuestions(false);
  try { form.setRequireLogin(false); } catch (e) { /* 개인 계정에서는 이 설정이 없다(기본이 로그인 없음) */ }
  form.setConfirmationMessage(
    '소중한 의견을 보내주셔서 감사합니다.\n여러분이 보내주신 의견 하나하나가 Connect Bible을 더 나은 서비스로 만들어 갑니다.\n\n' +
    'Thank you for sharing your feedback.\nEvery piece of feedback helps us make Connect Bible a better experience for everyone.\n\n' +
    'Connect Bible | Branch & Fruits');

  // ── 첫 쪽: 유형 + 앱이 채우는 정보 ──
  const type = form.addMultipleChoiceItem()
    .setTitle('어떤 의견을 보내고 싶으신가요? / What would you like to report?').setRequired(true);
  const info = form.addTextItem()
    .setTitle('앱 정보 · 자동 입력 / App info (auto-filled)')
    .setHelpText('앱에서 열면 자동으로 채워집니다. 그대로 두셔도 됩니다. / Filled in by the app. You can leave it as is.');

  // ── A. 콘텐츠 오류 ──
  const pA = form.addPageBreakItem().setTitle('A. 성경 본문 및 콘텐츠 오류 / Content error');
  const aRef = form.addTextItem().setTitle('성경 구절 / Bible reference').setHelpText('예: 요한복음 15:5 · e.g. John 15:5');
  const aLang = form.addTextItem().setTitle('언어 및 번역본 / Language & version');
  const aType = form.addMultipleChoiceItem().setTitle('오류가 발견된 콘텐츠 / Content type').setRequired(true);
  aType.setChoiceValues(Object.values(CTYPES));
  const aDesc = form.addParagraphTextItem().setTitle('오류 내용 / Error description').setRequired(true);
  const aFix = form.addParagraphTextItem().setTitle('올바른 내용 및 참고 출처 / Suggested correction & source');

  // ── B. 단어 연결 오류 ──
  const pB = form.addPageBreakItem().setTitle('B. 단어 연결 및 번역 매칭 오류 / Word alignment error');
  const bRef = form.addTextItem().setTitle('성경 구절 / Bible reference').setRequired(true);
  const bLang = form.addTextItem().setTitle('오류가 있는 언어 / Affected language').setRequired(true);
  const bWord = form.addTextItem().setTitle('오류가 있는 단어 / Affected word').setRequired(true);
  const bDesc = form.addParagraphTextItem().setTitle('연결 오류 설명 / Description').setRequired(true);
  const bFix = form.addParagraphTextItem().setTitle('올바른 연결 제안 / Suggested alignment');

  // ── C. 앱 기능 오류 ──
  const pC = form.addPageBreakItem().setTitle('C. 앱 기능 및 작동 오류 / Technical issue');
  const cPlat = form.addMultipleChoiceItem().setTitle('사용 환경 / Platform').setRequired(true);
  cPlat.setChoiceValues(Object.values(PLATS));
  const cModel = form.addTextItem().setTitle('기기 모델 / Device model');
  const cVer = form.addTextItem().setTitle('앱 버전 / App version');
  const cFeat = form.addTextItem().setTitle('오류가 발생한 기능 / Affected feature');
  const cSteps = form.addParagraphTextItem().setTitle('오류 발생 과정 / Steps to reproduce')
    .setHelpText('무엇을 했을 때 어떤 일이 일어났는지 적어 주세요. / What did you do, and what happened?').setRequired(true);
  const cFreq = form.addMultipleChoiceItem().setTitle('오류 발생 빈도 / Frequency');
  cFreq.setChoiceValues(FREQ);

  // ── D. 화면·기능 제안·기타 ──
  const pD = form.addPageBreakItem().setTitle('D. 의견 및 제안 / Feedback & suggestions');
  const dScreen = form.addTextItem().setTitle('관련 화면 또는 기능 / Screen or feature');
  const dText = form.addParagraphTextItem().setTitle('의견 및 제안 / Feedback & suggestions').setRequired(true);

  // ── 마지막 쪽 ──
  const pE = form.addPageBreakItem().setTitle('추가 정보 / Additional information').setHelpText(
    '회신을 원하시는 경우에만 이메일 주소를 입력해 주세요. 입력하신 주소는 문의 확인 및 회신 목적으로만 사용됩니다. ' +
    '신고 내용에 불필요한 개인정보를 넣지 않도록 주의해 주세요.\n' +
    'Please provide your email address only if you would like a response. It will only be used to review and respond ' +
    'to your submission. Please do not include unnecessary personal information.\n\n' +
    '개인정보 처리방침 / Privacy Policy: ' + PRIVACY_URL);
  form.addTextItem().setTitle('이메일 (선택) / Email address (optional)')
    .setValidation(FormApp.createTextValidation().requireTextIsEmail().build());

  // ── 갈래: 유형 → 해당 쪽, 각 쪽이 끝나면 마지막 쪽으로 ──
  type.setChoices([
    type.createChoice(TYPES.content, pA), type.createChoice(TYPES.align, pB), type.createChoice(TYPES.tech, pC),
    type.createChoice(TYPES.ui, pD), type.createChoice(TYPES.feature, pD), type.createChoice(TYPES.other, pD)]);
  pB.setGoToPage(pE);   // A 가 끝나면 → 마지막 쪽
  pC.setGoToPage(pE);   // B 가 끝나면 → 마지막 쪽
  pD.setGoToPage(pE);   // C 가 끝나면 → 마지막 쪽 (D 는 순서대로 마지막 쪽으로)

  // ── 관리 시트 ──
  const ss = SpreadsheetApp.create('Connect Bible 오류 접수');
  form.setDestination(FormApp.DestinationType.SPREADSHEET, ss.getId());
  SpreadsheetApp.flush();
  Utilities.sleep(3000);
  const sh = responseSheet_(ss);
  const last = sh.getLastColumn();
  const first = last + 1;
  sh.getRange(1, first, 1, ADMIN_COLS.length).setValues([ADMIN_COLS]).setFontWeight('bold').setBackground('#fff2c8');
  const rows = sh.getMaxRows() - 1;
  sh.getRange(2, first + 1, rows, 1).setDataValidation(SpreadsheetApp.newDataValidation().requireValueInList(PRIORITY).build());
  sh.getRange(2, first + 2, rows, 1).setDataValidation(SpreadsheetApp.newDataValidation().requireValueInList(STATUS).build());
  sh.getRange(2, first + 6, rows, 1).setNumberFormat('yyyy-mm-dd');
  sh.getRange(2, first + 7, rows, 1).insertCheckboxes();
  sh.setFrozenRows(1);
  PropertiesService.getScriptProperties().setProperties({ SHEET_ID: ss.getId(), ADMIN_COL: String(first), FORM_ID: form.getId() });

  // ── 트리거 ──
  ScriptApp.newTrigger('onFormSubmitted').forSpreadsheet(ss).onFormSubmit().create();
  ScriptApp.newTrigger('weeklyReport').timeBased().onWeekDay(ScriptApp.WeekDay.MONDAY).atHour(9).inTimezone(TZ).create();
  ScriptApp.newTrigger('onSheetOpen').forSpreadsheet(ss).onOpen().create();

  // ── 앱에 넣을 설정: 칸 번호(entry.…)를 미리 채운 주소에서 읽어 낸다 ──
  const r = form.createResponse()
    .withItemResponse(type.createResponse(TYPES.content))
    .withItemResponse(info.createResponse('@@info'))
    .withItemResponse(aRef.createResponse('@@aRef')).withItemResponse(aLang.createResponse('@@aLang'))
    .withItemResponse(aType.createResponse(CTYPES.bible)).withItemResponse(aDesc.createResponse('@@aDesc'))
    .withItemResponse(bRef.createResponse('@@bRef')).withItemResponse(bLang.createResponse('@@bLang'))
    .withItemResponse(bWord.createResponse('@@bWord')).withItemResponse(bDesc.createResponse('@@bDesc'))
    .withItemResponse(cPlat.createResponse(PLATS.android)).withItemResponse(cModel.createResponse('@@cModel'))
    .withItemResponse(cVer.createResponse('@@cVer')).withItemResponse(cFeat.createResponse('@@cFeat'))
    .withItemResponse(dScreen.createResponse('@@dScreen'));
  const url = r.toPrefilledUrl();
  const e = {};
  url.replace(/entry\.(\d+)=([^&]*)/g, (m, id, v) => {
    v = decodeURIComponent(v.replace(/\+/g, ' '));
    const k = v.indexOf('@@') === 0 ? v.slice(2) : v === TYPES.content ? 'type' : v === CTYPES.bible ? 'aType' : v === PLATS.android ? 'cPlat' : null;
    if (k) e[k] = 'entry.' + id;
    return m;
  });
  const config = { url: form.getPublishedUrl(), e: e, types: TYPES, ctypes: CTYPES, plats: PLATS };
  Logger.log('폼: ' + form.getPublishedUrl());
  Logger.log('폼 편집: ' + form.getEditUrl());
  Logger.log('시트: ' + ss.getUrl());
  Logger.log('CONFIG ' + JSON.stringify(config));
}

function responseSheet_(ss) {
  const s = ss.getSheets().filter(x => x.getFormUrl());
  return s.length ? s[0] : ss.getSheets()[0];
}

function admin_() { return ADMIN_EMAIL || Session.getEffectiveUser().getEmail(); }

// 응답이 들어오면: 접수번호·상태를 적고 관리자에게 알린다
function onFormSubmitted(ev) {
  const p = PropertiesService.getScriptProperties();
  const ss = SpreadsheetApp.openById(p.getProperty('SHEET_ID'));
  const sh = ev && ev.range ? ev.range.getSheet() : responseSheet_(ss);
  const row = ev && ev.range ? ev.range.getRow() : sh.getLastRow();
  const col = Number(p.getProperty('ADMIN_COL'));
  const no = 'CB-' + ('0000' + (row - 1)).slice(-5);
  sh.getRange(row, col, 1, 3).setValues([[no, 'Normal', '신규']]);
  const head = sh.getRange(1, 1, 1, col - 1).getValues()[0];
  const vals = sh.getRange(row, 1, 1, col - 1).getValues()[0];
  const lines = head.map((h, i) => vals[i] !== '' ? h + ': ' + vals[i] : null).filter(Boolean);
  const kind = vals[head.findIndex(h => String(h).indexOf('어떤 의견') === 0)] || '';
  MailApp.sendEmail(admin_(), `[Connect Bible] ${no} ${String(kind).split(' / ')[0]}`, lines.join('\n') + '\n\n' + ss.getUrl());
}

// 월요일 아침: 지난 7일 접수와 아직 끝나지 않은 건
function weeklyReport() {
  const p = PropertiesService.getScriptProperties();
  const ss = SpreadsheetApp.openById(p.getProperty('SHEET_ID'));
  const sh = responseSheet_(ss);
  const col = Number(p.getProperty('ADMIN_COL'));
  const data = sh.getDataRange().getValues();
  const head = data.shift();
  const ki = head.findIndex(h => String(h).indexOf('어떤 의견') === 0);
  const since = Date.now() - 7 * 864e5;
  const byType = {}, open = [];
  data.forEach(r => {
    const t = String(r[ki]).split(' / ')[0];
    if (r[0] instanceof Date && r[0].getTime() >= since) byType[t] = (byType[t] || 0) + 1;
    const st = r[col + 1];
    if (st !== '완료' && st !== '보류') open.push(`${r[col - 1]} · ${st || '신규'} · ${r[col] || ''} · ${t}`);
  });
  const week = Object.keys(byType).map(k => `  ${k}: ${byType[k]}`).join('\n') || '  없음';
  MailApp.sendEmail(admin_(), '[Connect Bible] 주간 오류 접수 보고',
    `지난 7일 접수\n${week}\n\n처리 중인 건 (${open.length})\n${open.slice(0, 100).join('\n') || '  없음'}\n\n${ss.getUrl()}`);
}

function onSheetOpen() {
  SpreadsheetApp.getUi().createMenu('Connect Bible')
    .addItem('완료 건에 회신 메일 보내기', 'replyDone')
    .addItem('주간 보고 지금 받기', 'weeklyReport')
    .addToUi();
}

// 처리 상태가 '완료'이고 이메일이 있으며 아직 회신하지 않은 건에 감사 메일을 보내고 '회신 여부'를 체크한다
function replyDone() {
  const p = PropertiesService.getScriptProperties();
  const sh = responseSheet_(SpreadsheetApp.openById(p.getProperty('SHEET_ID')));
  const col = Number(p.getProperty('ADMIN_COL'));
  const data = sh.getDataRange().getValues();
  const head = data[0];
  const ei = head.findIndex(h => String(h).indexOf('이메일') === 0);
  let n = 0;
  for (let i = 1; i < data.length; i++) {
    const r = data[i], mail = String(r[ei] || '').trim();
    if (r[col + 1] !== '완료' || !mail || r[col + 6] === true) continue;
    const no = r[col - 1], note = r[col + 3], ver = r[col + 4];
    MailApp.sendEmail(mail, `[Connect Bible] ${no} 처리 안내 / Your report has been resolved`,
      `보내주신 의견(${no})을 확인하고 반영했습니다.${note ? '\n처리 내용: ' + note : ''}${ver ? '\n반영 버전: ' + ver : ''}\n감사합니다.\n\n` +
      `We have reviewed and resolved your report (${no}).${note ? '\nResolution: ' + note : ''}${ver ? '\nVersion: ' + ver : ''}\nThank you.\n\n` +
      'Connect Bible | Branch & Fruits');
    sh.getRange(i + 1, col + 7).setValue(true);
    n++;
  }
  try { SpreadsheetApp.getUi().alert(`회신 ${n}건을 보냈습니다.`); } catch (e) { Logger.log(n); }
}
