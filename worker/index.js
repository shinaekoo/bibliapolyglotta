// Connect Bible — 장·절 주소를 검색 엔진이 읽을 수 있는 페이지로 그려 보내는 Cloudflare Worker.
//
//   /ko/                 언어 첫 페이지(성경 목록)
//   /ko/john             책(장 목록)
//   /ko/john/3           장 — 그 언어 번역·KJV·원어·라틴어, 낱말 대응, 같은 원어가 쓰인 다른 구절
//   /ko/john/3/16        절 — 그 절만
//
// 정적 파일(dist-web)에 있는 주소는 Cloudflare 가 먼저 내주고, 없는 주소만 여기로 온다.
// 앱의 index.html 을 그대로 쓰되, <head> 에 제목·설명·canonical·hreflang·BreadcrumbList 와
// <base href="/"> 를 넣고, 본문 자리(<!--SEO-->)에 미리 그린 글을 넣는다. 사람이 열면 그 위에서 앱이 그대로 돈다.
// 자료는 tools/make_seo.py 가 만든 seo/base/{책}/{장}.json(언어 공통)과 seo/{언어}/{책}/{장}.json, seo/{언어}/index.json.

const LANGS = ["ko", "en", "de", "fr", "es", "pt", "it", "zh", "ja"];
const HREFLANG = { ko: "ko", en: "en", de: "de", fr: "fr", es: "es", pt: "pt", it: "it", zh: "zh-Hans", ja: "ja" };
const SITE = "https://connectbible.app";
const NTB = 39;

const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fill = (t, o) => String(t || "").replace(/\{(\w)\}/g, (_, k) => (o[k] == null ? "" : o[k]));
const short = (s, n = 155) => { s = String(s || "").replace(/\s+/g, " ").trim(); return s.length <= n ? s : s.slice(0, n - 1).trimEnd() + "…"; };

async function asset(env, origin, path) {
  const r = await env.ASSETS.fetch(new Request(origin + path));
  return r.ok ? r : null;
}
async function json(env, origin, path) { const r = await asset(env, origin, path); return r ? r.json() : null; }

export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    const m = url.pathname.match(/^\/(ko|en|de|fr|es|pt|it|zh|ja)(?:\/([a-z0-9-]+)(?:\/(\d+)(?:\/(\d+))?)?)?(\/?)$/);
    if (!m) return env.ASSETS.fetch(req);
    const [, l, slug, cs, vs, tail] = m;
    // 주소 모양 하나로: /ko/ 는 끝 / 를 붙이고, 나머지는 뗀다
    if (!slug && !tail) return Response.redirect(`${url.origin}/${l}/`, 301);
    if (slug && tail) return Response.redirect(`${url.origin}${url.pathname.replace(/\/+$/, "")}`, 301);
    if (cs === "0" || vs === "0" || /^0\d/.test(cs || "") || /^0\d/.test(vs || "")) return notFound(await (await env.ASSETS.fetch(new Request(url.origin + "/"))).text());   // 0장·0절·01장 같은 주소는 없다
    const cache = typeof caches !== "undefined" ? caches.default : null;
    const key = new Request(url.origin + url.pathname);
    if (cache) { const hit = await cache.match(key); if (hit) return hit; }
    const res = await render(env, url.origin, l, slug, cs ? +cs : 0, vs ? +vs : 0);
    if (cache && res.status === 200) ctx.waitUntil(cache.put(key, res.clone()));
    return res;
  },
};

async function render(env, origin, l, slug, c, v) {
  const idx = await json(env, origin, `/seo/${l}/index.json`);
  const home = await asset(env, origin, "/");
  if (!idx || !home) return new Response("Not found", { status: 404 });
  // 첫 화면(/)용 표준 주소·언어별 주소는 지우고 이 페이지의 것을 넣는다
  let page = (await home.text()).replace(/<link rel="canonical"[^>]*>/g, "").replace(/<link rel="alternate" hreflang="[^"]*"[^>]*>/g, "");
  const bi = slug ? idx.books.findIndex(x => x[0] === slug) : -1;
  if (slug && bi < 0) return notFound(page);
  const bk = bi >= 0 ? idx.books[bi] : null;
  let title, desc, h1, body, crumbs = [[idx.bible, `/${l}/`]], path;
  const deep = { l };
  if (!slug) {                                            // 언어 첫 페이지: 성경 목록
    path = `/${l}/`; title = idx.thome; desc = idx.dhome; h1 = idx.books_h || idx.books;
    body = `<p class="seo-in">${esc(idx.dhome)}</p>` + bookList(idx, l);
    deep.home = true;
  } else if (!c) {                                        // 책: 장 목록
    path = `/${l}/${slug}`; title = fill(idx.tbook, { b: bk[1] }); h1 = bk[1];
    desc = short(`${bk[1]} — ${idx.chapters}: 1–${bk[3]}. ${idx.dhome}`);
    crumbs.push([bk[1], path]);
    body = `<ul class="seo-ch">` + Array.from({ length: bk[3] }, (_, i) => `<li><a href="/${l}/${slug}/${i + 1}">${esc(fill(idx.clab, { c: i + 1 }))}</a></li>`).join("") + `</ul>`;
    Object.assign(deep, { b: bi, c: 1 });
  } else {
    if (c > bk[3]) return notFound(page);
    const [base, lw] = await Promise.all([json(env, origin, `/seo/base/${slug}/${c}.json`), l === "en" ? null : json(env, origin, `/seo/${l}/${slug}/${c}.json`)]);
    if (!base || (l !== "en" && !lw)) return notFound(page);
    if (v && v > base.nv) return notFound(page);
    const o = bi < NTB ? idx.heb : idx.grk;
    const cref = fill(idx.ch, { b: bk[1], c });
    crumbs.push([bk[1], `/${l}/${slug}`], [fill(idx.clab, { c }), `/${l}/${slug}/${c}`]);
    const text = n => (l === "en" ? base.en[n - 1] : lw.t[n - 1]) || base.en[n - 1] || "";
    if (v) {
      const vref = fill(idx.vs, { b: bk[1], c, v });
      path = `/${l}/${slug}/${c}/${v}`; title = fill(idx.tvs, { n: vref, o }); h1 = vref;
      desc = short(`${vref} — ${text(v)}`);
      crumbs.push([fill(idx.vlab, { v }), path]);
      const nav = [];
      if (v > 1) nav.push(`<a rel="prev" href="/${l}/${slug}/${c}/${v - 1}">‹ ${esc(fill(idx.cite, { b: bk[2], c, v: v - 1 }))}</a>`);
      nav.push(`<a href="/${l}/${slug}/${c}">${esc(cref)}</a>`);
      if (v < base.nv) nav.push(`<a rel="next" href="/${l}/${slug}/${c}/${v + 1}">${esc(fill(idx.cite, { b: bk[2], c, v: v + 1 }))} ›</a>`);
      body = `<p class="seo-in">${esc(fill(idx.intro, { n: cref, o }))}</p>` + verse(idx, l, bi, slug, c, v, base, lw, o) + `<nav class="seo-nav">${nav.join(" · ")}</nav>`;
    } else {
      path = `/${l}/${slug}/${c}`; title = fill(idx.tch, { n: cref, o }); h1 = cref;
      desc = short(`${cref} — ${text(1)}`);
      const nav = [];
      if (c > 1) nav.push(`<a rel="prev" href="/${l}/${slug}/${c - 1}">‹ ${esc(fill(idx.ch, { b: bk[1], c: c - 1 }))}</a>`);
      nav.push(`<a href="/${l}/${slug}">${esc(idx.chapters)}</a>`);
      if (c < bk[3]) nav.push(`<a rel="next" href="/${l}/${slug}/${c + 1}">${esc(fill(idx.ch, { b: bk[1], c: c + 1 }))} ›</a>`);
      let vs = "";
      for (let n = 1; n <= base.nv; n++) vs += verse(idx, l, bi, slug, c, n, base, lw, o);
      body = `<p class="seo-in">${esc(fill(idx.intro, { n: cref, o }))}</p>` + vs + `<nav class="seo-nav">${nav.join(" · ")}</nav>`;
    }
    Object.assign(deep, { b: bi, c, v: v || 0 });
  }
  // ---- <head> ----
  const canon = SITE + path;
  const alts = LANGS.map(x => `<link rel="alternate" hreflang="${HREFLANG[x]}" href="${SITE}${path.replace(/^\/[a-z]{2}\//, `/${x}/`)}">`).join("")
    + `<link rel="alternate" hreflang="x-default" href="${SITE}${path.replace(/^\/[a-z]{2}\//, "/en/")}">`;
  const ld = { "@context": "https://schema.org", "@type": "BreadcrumbList",
    itemListElement: crumbs.map(([name, u], i) => ({ "@type": "ListItem", position: i + 1, name, item: SITE + u })) };
  const head = (page.includes("<base ") ? "" : `<base href="/">`) + `<link rel="canonical" href="${canon}">${alts}`
    + `<script type="application/ld+json">${JSON.stringify(ld).replace(/</g, "\\u003c")}</script>`
    + `<script>window.BP_DEEP=${JSON.stringify(deep)};</script>`;
  page = page.replace(/<html lang="[^"]*"/, `<html lang="${l}"`)
    .replace(/<meta charset="utf-8">/, m => m + head)
    .replace(/<title>[^<]*<\/title>/, `<title>${esc(title)}</title>`)
    .replace(/<meta name="description" content="[^"]*">/, `<meta name="description" content="${esc(desc)}">`)
    .replace(/<meta property="og:title" content="[^"]*">/, `<meta property="og:title" content="${esc(title)}">`)
    .replace(/<meta property="og:description" content="[^"]*">/, `<meta property="og:description" content="${esc(desc)}">`)
    .replace(/<meta property="og:url" content="[^"]*">/, `<meta property="og:url" content="${canon}">`);
  if (!/<meta name="description"/.test(page)) page = page.replace(/<\/title>/, `</title><meta name="description" content="${esc(desc)}">`);
  // ---- 본문 ----
  const bc = crumbs.map(([name, u], i) => i === crumbs.length - 1 ? `<span>${esc(name)}</span>` : `<a href="${u}">${esc(name)}</a>`).join(" › ");
  const art = `<article class="seo" id="seo" lang="${l}"><nav class="seo-bc">${bc}</nav><h1>${esc(h1)}</h1>${body}</article>`;
  page = page.includes("<!--SEO-->") ? page.replace("<!--SEO-->", art) : page.replace("</main>", art + "</main>");
  return new Response(page, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "public, max-age=3600" } });
}

function notFound(page) {
  page = page.replace(/<link rel="canonical"[^>]*>/g, "").replace(/<link rel="alternate" hreflang="[^"]*"[^>]*>/g, "");
  return new Response(page.replace(/<meta charset="utf-8">/, m => m + '<base href="/"><meta name="robots" content="noindex">'),
    { status: 404, headers: { "content-type": "text/html; charset=utf-8" } });
}

function bookList(idx, l) {
  const li = (a, b) => idx.books.slice(a, b).map(x => `<li><a href="/${l}/${x[0]}">${esc(x[1])}</a></li>`).join("");
  return `<h2>${esc(idx.ot)}</h2><ul class="seo-bk">${li(0, NTB)}</ul><h2>${esc(idx.nt)}</h2><ul class="seo-bk">${li(NTB, 66)}</ul>`;
}

function verse(idx, l, bi, slug, c, v, base, lw, o) {
  const bk = idx.books[bi];
  const labels = [...new Set([fill(idx.vs, { b: bk[1], c, v }), fill(idx.cite, { b: bk[1], c, v }), fill(idx.cite, { b: bk[2], c, v })])].join(" · ");
  const loc = l === "en" ? "" : (lw.t[v - 1] || ""), en = base.en[v - 1] || "", orr = base.or[v - 1] || "", la = base.la[v - 1] || "";
  let h = `<section class="seo-v" id="sv${v}"><h2><a href="/${l}/${slug}/${c}/${v}">${esc(labels)}</a></h2>`;
  if (loc) h += `<p lang="${l}"><span class="tg">${esc(idx.ver)}</span> ${esc(loc)}</p>`;
  if (en) h += `<p lang="en"><span class="tg">KJV</span> ${esc(en)}</p>`;
  if (orr) h += `<p lang="${bi < NTB ? "he" : "grc"}" dir="${bi < NTB ? "rtl" : "ltr"}"><span class="tg">${esc(o)}</span> ${esc(orr)}</p>`;
  if (la) h += `<p lang="la"><span class="tg">Vulgata</span> ${esc(la)}</p>`;
  const ks = base.k[v - 1] || [], ws = l === "en" ? null : (lw.w[v - 1] || []);
  const li = [];
  ks.forEach((k, i) => {
    const [ow, lemma, tr, strong, gloss, ew, law] = k;
    const meta = [lemma, tr, strong, gloss].filter(Boolean).join(" · ");
    if (l === "en") li.push(`<li><b lang="en">${esc(ew)}</b> ↔ <span class="o">${esc(ow)}</span> <small>(${esc(meta)})</small>${law ? ` ↔ <i lang="la">${esc(law)}</i>` : ""}</li>`);
    else if (ws[i]) li.push(`<li><b>${esc(ws[i])}</b> ↔ <span class="o">${esc(ow)}</span> <small>(${esc(meta)})</small> ↔ <i lang="en">${esc(ew)}</i></li>`);
  });
  if (li.length) h += `<h3>${esc(idx.words)}</h3><ul class="seo-w">${li.join("")}</ul>`;
  const xs = base.x[v - 1] || [];
  if (xs.length) h += `<h3>${esc(idx.same)}</h3><ul class="seo-x">` + xs.map(([lemma, gloss, n, refs]) =>
    `<li><span class="o">${esc(lemma)}</span> (${esc(gloss)}, ${esc(fill(idx.times, { n }))}): ` +
    refs.map(([b2, c2, v2]) => `<a href="/${l}/${idx.books[b2][0]}/${c2}/${v2}">${esc(fill(idx.cite, { b: idx.books[b2][2], c: c2, v: v2 }))}</a>`).join(", ") + `</li>`).join("") + `</ul>`;
  return h + `</section>`;
}
