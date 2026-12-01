# 낱말 연결 평가 자료

Connect Bible 의 핵심 기능인 **영어(KJV) ↔ 한국어(개역한글) 낱말 연결**이 얼마나 정확한지
다른 AI(Gemini, ChatGPT 등)나 사람이 평가할 수 있도록 내보낸 자료다.

- [passages.md](passages.md) — 잘 알려진 본문 110절 (창 1, 시 23, 사 53, 마 5:1-12, 요 1:1-18, 롬 8:28-39, 히 11:1-6, 고전 13)
- [random.md](random.md) — 성경 전체에서 무작위로 뽑은 100절 (시드 고정, 편향 없는 표본)
- 전체판 웹페이지: https://shinaekoo.github.io/bibliapolyglotta/full/ (gh-pages 브랜치의 full/ — 한국어 낱말을 누르면 연결된 낱말이 표시된다)

다시 만들기: `python3 tools/export_eval.py`

참고 수치 (2026-12-02 기준, 낱말 수 기준): 한국어 낱말의 75.3% 에 영어 짝이 있고,
영어 낱말의 52.4% 에 한국어 짝이 있다. 연결이 '있는' 비율이지 '맞는' 비율이 아니다.
