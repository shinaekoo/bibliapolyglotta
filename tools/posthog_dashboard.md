# PostHog 대시보드 만들기 — 매일 볼 것

PostHog › SQL(또는 Insight › SQL)에 붙여 넣고, 각각 대시보드에 추가한다.
`platform` 으로 앱(android)·웹사이트(site)를 나눠 볼 수 있다.

## 1. 매일 검색어 순위 (최근 7일, 날마다 상위 20개)

```sql
SELECT toDate(timestamp) AS day, lower(trim(properties.query)) AS q,
       count() AS n, countIf(properties.zero) AS zero_n
FROM events
WHERE event = 'search' AND timestamp > now() - INTERVAL 7 DAY
GROUP BY day, q
ORDER BY day DESC, n DESC
LIMIT 20 BY day
```

결과가 0건인 검색어(`zero_n`)는 본문에 없는 낱말·오타·다른 번역의 표기를 알려 준다.

## 2. 하루 체류 시간 (사람당 평균·중앙값, 분)

`app_leave.visit_s` 는 한 번 들어와서 나갈 때까지 화면이 실제로 보인 시간이다.

```sql
SELECT day, count() AS users,
       round(avg(s)/60, 1) AS avg_min, round(median(s)/60, 1) AS median_min
FROM (SELECT toDate(timestamp) AS day, distinct_id, sum(toFloat(properties.visit_s)) AS s
      FROM events WHERE event = 'app_leave' AND timestamp > now() - INTERVAL 30 DAY
      GROUP BY day, distinct_id)
GROUP BY day ORDER BY day DESC
```

## 3. 하루 체류 시간을 갈래별로 (분, 전체 합)

```sql
SELECT toDate(timestamp) AS day,
       round(sum(toFloat(properties.bible_s))/60) AS bible,
       round(sum(toFloat(properties.popup_s))/60) AS popup,
       round(sum(toFloat(properties.memo_s))/60) AS memo,
       round(sum(toFloat(properties.search_s))/60) AS search,
       round(sum(toFloat(properties.settings_s))/60) AS settings
FROM events WHERE event = 'app_leave' AND timestamp > now() - INTERVAL 30 DAY
GROUP BY day ORDER BY day DESC
```

## 4. 한 화면당 체류 시간 (갈래·팝업 종류별)

`screen_time` 은 화면 하나(성경 읽기, 묵상, 설정, 검색 결과, 팝업 하나)를 볼 때마다 한 건이다.

```sql
SELECT properties.type AS type, properties.screen AS screen, count() AS views,
       round(avg(toFloat(properties.visible_s))) AS avg_s,
       round(median(toFloat(properties.visible_s))) AS median_s
FROM events WHERE event = 'screen_time' AND timestamp > now() - INTERVAL 7 DAY
GROUP BY type, screen ORDER BY views DESC
```

장(章) 하나당 읽은 시간은 `chapter_view.visible_s` 로 본다(성경 읽기 화면에서 장이 바뀔 때마다 한 건).

## 5. 오래 본 팝업 (어떤 인물·지명·낱말을 오래 보나)

```sql
SELECT properties.screen AS screen, properties.id AS id, count() AS views,
       round(avg(toFloat(properties.visible_s))) AS avg_s
FROM events WHERE event = 'screen_time' AND properties.type = 'popup'
  AND timestamp > now() - INTERVAL 30 DAY
GROUP BY screen, id HAVING views >= 5 ORDER BY views DESC LIMIT 50
```

## 6. 하루 이용자 수 (앱·웹 나눠서)

```sql
SELECT toDate(timestamp) AS day, properties.platform AS platform,
       count(DISTINCT distinct_id) AS users, count() AS opens
FROM events WHERE event = 'app_open' AND timestamp > now() - INTERVAL 30 DAY
GROUP BY day, platform ORDER BY day DESC, users DESC
```

## 7. 많이 읽은 장 (최근 7일, 30초 넘게 본 것만)

```sql
SELECT properties.ref AS chapter, count() AS views,
       count(DISTINCT distinct_id) AS readers,
       round(median(toFloat(properties.visible_s))) AS median_s
FROM events WHERE event = 'chapter_view' AND properties.over_30s
  AND timestamp > now() - INTERVAL 7 DAY
GROUP BY chapter ORDER BY views DESC LIMIT 30
```

## 8. 기기별 이용자 (휴대폰·태블릿·PC)

`app_open` 의 `device` 는 mobile·tablet·desktop 이다 (web/index.html 의 devKind). 2026-12-16 전까지는 화면의 짧은
변이 600px 이상이면 tablet 이라 PC 도 tablet 으로 잡혔다 — 그 전 자료의 tablet 은 PC 가 섞인 값이다.

```sql
SELECT toDate(timestamp) AS day, properties.platform AS platform, properties.device AS device,
       count(DISTINCT distinct_id) AS users
FROM events WHERE event = 'app_open' AND timestamp > now() - INTERVAL 30 DAY
GROUP BY day, platform, device ORDER BY day DESC, users DESC
```
