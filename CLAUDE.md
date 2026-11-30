# 작업 규칙

- 답변은 한국어로.
- 코드 주석도 한국어로.
- 커밋 메시지는 한국어로, 무엇을 왜 바꿨는지 적는다.
- `web/index.html` 을 고친 뒤에는 반드시 `node --check` 로 문법을 확인한다.
- `web/data/al*.json` 이나 `text/` 를 고친 뒤에는 `python3 tools/selfcheck.py` 를 돌린다.
- `text/` 의 본문을 고쳤으면 `python3 tools/pack_texts.py` 도 돌린다. 앱은 `text/` 가
  아니라 `web/data/{언어}_{묶음}.json` 을 읽으므로, 안 돌리면 고친 것이 앱에 보이지 않는다.
- 낱말 연결을 손으로 고칠 때는 `tools/fix_links.py` 에 적고 그 도구를 돌린다.
  고친 것을 `al*.json` 에 바로 쓰지 않는다 — 정렬을 다시 만들면 지워진다.
- 파일 이름의 책 번호는 두 자리로 쓴다 (`al00.json`, `ko00.json`). `%d` 를 쓰면 0~9 번 책이 조용히 빠진다.
- 배포 뒤에는 `applicationId` 를 바꾸지 않는다. 바꾸면 기존 설치본이 업데이트를 못 받는다.
- 개역한글 본문은 인쇄된 것과 한 글자도 달라서는 안 된다. 오타로 보여도 확인하기
  전에는 고치지 않는다. `tools/typo_names.py` 로 의심되는 데를 찾을 수 있다.
