// connectbible.app 흉내: dist-web 정적 파일 + worker/index.js 를 한 서버로 띄운다 (배포 전 확인용)
//   node tools/dev_site.mjs dist-web 8788
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import worker from "../worker/index.js";
const root = path.resolve(process.argv[2] || "dist-web"), port = +(process.argv[3] || 8788);
const TYPES = { ".html": "text/html; charset=utf-8", ".json": "application/json", ".js": "text/javascript", ".css": "text/css", ".png": "image/png",
  ".webp": "image/webp", ".jpg": "image/jpeg", ".xml": "application/xml", ".txt": "text/plain", ".woff": "font/woff", ".svg": "image/svg+xml" };
function file(p) {
  let f = path.join(root, decodeURIComponent(p));
  if (f.endsWith("/")) f = path.join(f, "index.html");
  if (!f.startsWith(root) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) return null;
  return new Response(fs.readFileSync(f), { headers: { "content-type": TYPES[path.extname(f)] || "application/octet-stream" } });
}
const env = { ASSETS: { fetch: async r => file(new URL(r.url).pathname) || new Response("nf", { status: 404 }) } };
http.createServer(async (req, res) => {
  const u = new URL(req.url, `http://127.0.0.1:${port}`);
  let r = file(u.pathname);
  if (!r) r = await worker.fetch(new Request(u.href), env, { waitUntil() {} });
  res.writeHead(r.status, Object.fromEntries(r.headers));
  res.end(Buffer.from(await r.arrayBuffer()));
}).listen(port, () => console.log("http://127.0.0.1:" + port));
