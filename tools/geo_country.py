# -*- coding: utf-8 -*-
"""지명의 오늘날 좌표를 국경 도형에 찍어 어느 나라인지 적어 넣는다.

    python3 tools/geo_country.py <ne_10m_admin_0_countries 가 든 폴더> [--write]

내추럴어스 Admin 0 – Countries(셰이프파일)를 쓴다. 셰이프파일과 dBase 는
꼴이 단순해 파이썬 기본 기능만으로 읽는다 — 따로 깔 것이 없다.

국경 자료는 앱에 싣지 않는다. 여기서 한 번 계산해 gp.json 에 나라 칸만
적어 넣고 원본은 버린다. 그래서 가장 촘촘한 1:10m 판을 쓴다.

지명에는 영어 이름(cty)만 적고, 화면 언어별 이름은 web/data/cc.json 에 따로
모은다. 쓰이는 나라는 24개뿐이라 지명마다 적으면 937벌이 되지만 이름표로
두면 4KB 로 끝난다. 내추럴어스에 언어별 이름 칸이 다 들어 있다.

내추럴어스는 '실효 지배' 경계를 기본으로 한다 — 실제로 누가 다스리느냐를
따른다. 그래서 요단강 서안은 'Palestine' 으로 찍힌다. 이것을 어떻게 적을지는
아래 PAL 한 곳에서 정한다.
"""
import json
import os
import struct
import sys

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')

# 요단강 서안·가자를 어떻게 적을지. None 이면 내추럴어스가 주는 대로 둔다
# (이스라엘과 팔레스타인이 갈린다 — 지금은 이것을 쓴다).
# 한데 묶으려면 'Israel', 병기하려면 'Israel / Palestine' 처럼 영어 이름을
# 적는다 (그 이름의 번역은 cc.json 에서 찾으므로, 새 이름을 쓰면 번역이
# 없어 영어 그대로 나온다).
PAL = None

# 자료의 나라 이름을 손보는 곳. 내추럴어스 5.1.1 은 2022년 국호 변경 전
# 이름을 담고 있다.
KO_FIX = {'Turkey': '튀르키예'}

# 앱의 화면 언어 → 내추럴어스의 이름 칸
LANG = {'ko': 'NAME_KO', 'en': 'NAME_EN', 'de': 'NAME_DE', 'fr': 'NAME_FR',
        'zh': 'NAME_ZH', 'ja': 'NAME_JA', 'es': 'NAME_ES', 'pt': 'NAME_PT',
        'it': 'NAME_IT', 'id': 'NAME_ID'}


# ── dBase (.dbf) ───────────────────────────────────────────────────────
def read_dbf(path, want):
    """필요한 칸만 뽑아 레코드마다 dict 로 돌려준다."""
    with open(path, 'rb') as f:
        buf = f.read()
    nrec, hlen, rlen = struct.unpack('<IHH', buf[4:12])
    fields, off = [], 32
    while buf[off] != 0x0D:
        d = buf[off:off + 32]
        name = d[:11].split(b'\0')[0].decode('ascii', 'replace')
        fields.append((name, d[16]))
        off += 32
    out = []
    for i in range(nrec):
        p = hlen + i * rlen + 1          # 맨 앞 한 글자는 지움 표시
        rec = {}
        for name, size in fields:
            if name in want:
                # 칸은 NUL(\0)로 채워져 있다 — 공백만 떼면 남는다
                rec[name] = buf[p:p + size].decode('utf-8', 'replace').strip('\0 \t')
            p += size
        out.append(rec)
    return [f[0] for f in fields], out


# ── 셰이프파일 (.shp) ──────────────────────────────────────────────────
def read_shp(path):
    """도형마다 (경계상자, 고리들) — 고리는 (x, y) 목록."""
    with open(path, 'rb') as f:
        buf = f.read()
    out, p, end = [], 100, len(buf)
    while p < end:
        clen = struct.unpack('>I', buf[p + 4:p + 8])[0] * 2
        c = buf[p + 8:p + 8 + clen]
        p += 8 + clen
        typ = struct.unpack('<i', c[:4])[0]
        if typ == 0:                      # 빈 도형
            out.append((None, []))
            continue
        if typ not in (5, 15, 25):        # 다각형만
            out.append((None, []))
            continue
        box = struct.unpack('<4d', c[4:36])
        nparts, npts = struct.unpack('<2i', c[36:44])
        parts = struct.unpack('<%di' % nparts, c[44:44 + 4 * nparts])
        q = 44 + 4 * nparts
        xy = struct.unpack('<%dd' % (2 * npts), c[q:q + 16 * npts])
        rings = []
        for k, s in enumerate(parts):
            e = parts[k + 1] if k + 1 < nparts else npts
            rings.append([(xy[2 * j], xy[2 * j + 1]) for j in range(s, e)])
        out.append((box, rings))
    return out


def inside(x, y, box, rings):
    """홀짝 규칙 — 구멍(안쪽 고리)에 든 점은 밖으로 친다."""
    if not box or not (box[0] <= x <= box[2] and box[1] <= y <= box[3]):
        return False
    c = False
    for r in rings:
        n = len(r)
        for i in range(n):
            x1, y1 = r[i]
            x2, y2 = r[(i + 1) % n]
            if (y1 > y) != (y2 > y):
                if x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                    c = not c
    return c


def near(x, y, shapes, recs, deg=0.3):
    """국경 안에 안 들어간 점을 가장 가까운 나라에 붙인다.

    해안 도시는 1:10m 해안선에서 몇 km 벗어나 바다 쪽에 찍히는 일이 있다.
    deg(약 33km) 안에 닿는 나라가 있으면 그 나라로 본다. 그보다 멀면
    진짜 바다 한가운데이므로(지중해·아드리아해 같은 이름) 비워 둔다.
    """
    import math
    kx = math.cos(math.radians(y)) or 1e-6
    best, bd = None, deg * deg
    for (box, rings), rec in zip(shapes, recs):
        if not box: continue
        if (x < box[0] - deg or x > box[2] + deg
                or y < box[1] - deg or y > box[3] + deg): continue
        for r in rings:
            for px, py in r:
                dx = (px - x) * kx; dy = py - y
                d = dx * dx + dy * dy
                if d < bd: bd, best = d, rec
    return best, (bd ** 0.5 if best else None)


def main(folder, write):
    base = None
    for f in os.listdir(folder):
        if f.endswith('.shp'):
            base = os.path.join(folder, f[:-4])
    if not base:
        print('셰이프파일(.shp)을 찾지 못했습니다:', folder)
        return 1
    want = {'NAME', 'ISO_A2', 'SOVEREIGNT', 'TYPE'} | set(LANG.values())
    names, recs = read_dbf(base + '.dbf', want)
    shapes = read_shp(base + '.shp')
    print('나라 %d개 · 도형 %d개' % (len(recs), len(shapes)))
    print('한국어 이름 칸(NAME_KO) 있나:', 'NAME_KO' in names)

    gp = json.load(open(os.path.join(D, 'web/data/gp.json'), encoding='utf-8'))
    done = miss = 0
    tally = {}
    nowhere = []
    snaps = []
    for pid, v in gp.items():
        mod = v.get('mod')
        if mod:
            x, y = float(mod[0][1]), float(mod[0][2])
        elif v.get('ll'):
            y, x = float(v['ll'][0]), float(v['ll'][1])
        else:
            continue
        hit = None
        for (box, rings), rec in zip(shapes, recs):
            if inside(x, y, box, rings):
                hit = rec
                break
        snapped = None
        if not hit:
            hit, dist = near(x, y, shapes, recs)
            if hit:
                snapped = dist
            else:
                miss += 1
                nowhere.append((pid, (mod[0][0] if mod else ''), round(x, 3), round(y, 3)))
                continue
        en = hit.get('NAME_EN') or hit.get('NAME') or ''
        if PAL and en == 'Palestine':
            en = PAL
        v['cty'] = en
        tally[en] = tally.get(en, 0) + 1
        done += 1
        if snapped is not None:
            snaps.append((pid, (mod[0][0] if mod else ''), en, round(snapped * 111)))

    print('\n나라를 찾은 곳 %d · 못 찾은 곳 %d' % (done, miss))
    print('\n나라별:')
    for k, n in sorted(tally.items(), key=lambda t: -t[1]):
        ko = KO_FIX.get(k) or next((r.get('NAME_KO', '') for r in recs
                                    if (r.get('NAME_EN') or r.get('NAME')) == k), '')
        print('   %-24s %-12s %4d곳' % (k, ko, n))
    if snaps:
        print('\n해안선 밖으로 몇 km 벗어나 가까운 나라에 붙인 곳 %d:' % len(snaps))
        for pid, nm, en, km in sorted(snaps, key=lambda t: -t[3]):
            print('   %-9s %-22s → %-14s %3dkm' % (pid, nm[:22], en, km))
    if nowhere:
        print('\n어느 나라에도 안 들어간 곳 %d (바다 위이거나 좌표가 틀렸을 수 있음):' % len(nowhere))
        for pid, nm, x, y in nowhere[:40]:
            print('   %-9s %-22s %8.3f %8.3f' % (pid, nm[:22], x, y))
    if write:
        with open(os.path.join(D, 'web/data/gp.json'), 'w', encoding='utf-8') as f:
            json.dump(gp, f, ensure_ascii=False, separators=(',', ':'))
        # 쓰이는 나라만 추려 화면 언어별 이름표를 만든다
        used = {v['cty'] for v in gp.values() if v.get('cty')}
        cc = {}
        for r in recs:
            en = r.get('NAME_EN') or r.get('NAME')
            if en not in used:
                continue
            cc[en] = {lg: (KO_FIX.get(en) if lg == 'ko' else None)
                          or r.get(fld) or en for lg, fld in LANG.items()}
        with open(os.path.join(D, 'web/data/cc.json'), 'w', encoding='utf-8') as f:
            json.dump(cc, f, ensure_ascii=False, separators=(',', ':'))
        print('\ngp.json 에 적고, cc.json 에 나라 %d개 이름표를 만들었습니다.' % len(cc))
    else:
        print('\n(적지 않았습니다 — 적으려면 --write)')
    return 0


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    sys.exit(main(sys.argv[1], '--write' in sys.argv))
