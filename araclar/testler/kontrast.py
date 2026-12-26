#!/usr/bin/env python3
"""Okunurluk denetimi (G154): görünen her yazı, gerçekte üstünde durduğu zemine göre ölçülür. Normal yazı en az 4,5:1, büyük/kalın en az 3:1.
Boy, yazının ekranda göründüğü boydur (oyun ekrana ölçeklenir). Hisar'ın tek görünümü var, aydınlık/koyu tema ayrımı yok.
Türkçe ve İngilizce; 844x390 ve 1280x800'de bütün ekranlar, 390x844'te dil sorusu, "telefonunu yan çevir" ve açık kalabilen pencereler.
İki ölçüm vardır:
- Sayfa yazıları (gövde Denge ve Yaşam Rehberi ile ortak): gradyanın her durağı, yarı saydam katmanlar ve opacity üst üste bindirilir, en kötüsü sayılır.
  Sahnenin, resmin ya da başka bir katmanın (ocak dolgusu, bekleme perdesi) üstündeki yazıda ekran görüntüsündeki gerçek yazı ve zemin noktaları karşılaştırılır.
- Savaş sahnesine (tuvale) çizilen yazılar: çizilen her fillText'in harf noktaları ve hemen çevresi karenin SON halinden okunur; sonradan üstüne sis, asker ya da parlama gelmişse sayılır.
Her ekran kendi seçicisiyle görünür olmalı, yalnız onun yazıları sayılır; açılmayan ekran ya da hiç ölçülmeyen beklenen sahne yazısı çıkış 1 verir.
Soluk (kilitli, parası yetmeyen) düğmeler de ölçülür: üstlerinde bedel ve açılacağı bölüm yazar. iOS'ta rengi verilmeyen düğme yazısı mavidir; burada da öyle yapılır.
Kullanım: python3 araclar/testler/kontrast.py   (KARE=klasör ekran görüntüsü bırakır; BOY=844x390 ve DIL=tr tek düzen ölçer)"""
import base64, collections, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright
WWW = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "www")
BOYLAR = [tuple(map(int, b.split("x"))) for b in os.environ.get("BOY", "844x390 1280x800 390x844").split()]
DILLER = os.environ.get("DIL", "tr en").split()
ADRES, SIKLIK = "", 2   # SIKLIK: ekran noktası sıklığı (sayfadaki devicePixelRatio kullanılmaz, Grafik ayarı onu değiştirir)
JS = r"""(kok) => {
  const lum = (c) => { const f = (v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126*f(c[0]) + .7152*f(c[1]) + .0722*f(c[2]); };
  const oranla = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
  const renkler = (s) => [...s.matchAll(/rgba?\(([^)]+)\)/g)].map((m) => { const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; });
  const kar = (u, a) => [0, 1, 2].map((i) => u[i]*u[3] + a[i]*(1-u[3]));
  const karis = (u, a, o) => [0, 1, 2].map((i) => u[i]*o + a[i]*(1-o));
  const tekil = (l) => l.filter((v, i) => l.findIndex((o) => o.join() === v.join()) === i).slice(0, 48);
  const bol = (s) => { const r = []; let d = 0, b = 0; for (let i = 0; i < s.length; i++) { if (s[i] === "(") d++; else if (s[i] === ")") d--; else if (s[i] === "," && !d) { r.push(s.slice(b, i)); b = i + 1; } } r.push(s.slice(b)); return r.map((x) => x.trim()); };
  const onb = new Map();
  function bilgi(e) {   // öğenin kendi zemin katmanları (alttan üste), saydamlığı, resimli mi
    if (onb.has(e)) return onb.get(e);
    const cs = getComputedStyle(e), kat = [], c = renkler(cs.backgroundColor)[0]; let resim = false;
    if (c && c[3] > 0) kat.push([c]);
    for (const x of bol(cs.backgroundImage).reverse()) {
      if (/gradient/.test(x)) kat.push(renkler(x));
      else if (/^url\(/.test(x)) resim = true;
    }
    const b = { e, kat, kirpar: /^(HTML|BODY)$/.test(e.tagName) || cs.overflowX !== "visible" || cs.overflowY !== "visible", op: +cs.opacity, sabit: cs.position === "fixed", resim, dolu: kat.some((k) => k.every((r) => r[3] >= .99)) };
    onb.set(e, b); return b;
  }
  const gorunur = (e) => { for (let x = e; x; x = x.parentElement) { const s = getComputedStyle(x); if (s.display === "none" || +s.opacity === 0) return false; } return getComputedStyle(e).visibility !== "hidden"; };
  // Üst öğenin zemini, yazı onun kutusundan taşıyorsa (çubuğun altındaki etiket) yazının altında değildir; kaydırılan/kırpan kutudan yazı taşamaz
  const altinda = (b, r) => { const q = b.e.getBoundingClientRect(), x = (r.left + r.right) / 2, y = (r.top + r.bottom) / 2; return b.kirpar || (x >= q.left - 1 && x <= q.right + 1 && y >= q.top - 1 && y <= q.bottom + 1) ? b : { ...b, kat: [], dolu: false, resim: false }; };
  // Ekranı kaplayan pencere perdesi açıkken yalnız pencerenin içi görünür; arkadaki ekran kendi adımında ölçülür
  const perde = [...document.querySelectorAll("body *")].filter((e) => { const r = e.getBoundingClientRect(); return r.width >= innerWidth * .95 && r.height >= innerHeight * .95 && getComputedStyle(e).position === "fixed" && bilgi(e).kat.length && gorunur(e); }).pop();
  function ciftler(zincir, y) {   // [yazı, zemin] renk çiftleri: her katmanın her rengi, üst üste
    const n = zincir.length, m = zincir.findIndex((b) => b.op < 1); let s = 0, taban = [[255, 255, 255]];
    for (let i = 0; i < n && (m < 0 || i < m); i++) if (zincir[i].dolu) s = i;
    zincir.forEach((b, i) => { if (b.sabit && i > s && (m < 0 || i <= m)) { s = i; taban = [[255, 255, 255], [0, 0, 0]]; } });   // sabit katman her şeyin üstüne gelebilir
    const git = (i, p) => {
      let z = [p]; for (const k of zincir[i].kat) z = tekil(z.flatMap((a) => k.map((u) => kar(u, a))));
      let c = i === n - 1 ? z.map((b) => [kar(y, b), b]) : z.flatMap((b) => git(i + 1, b));
      if (zincir[i].op < 1) c = c.map(([t, b]) => [karis(t, p, zincir[i].op), karis(b, p, zincir[i].op)]);
      return c;
    };
    return taban.flatMap((p) => git(s, p));
  }
  const cizimler = [...document.querySelectorAll("img, canvas, video, svg")].filter((e) => !e.parentElement.closest("svg") && gorunur(e)).map((e) => [e, e.getBoundingClientRect()]).filter(([, r]) => r.width > 40 && r.height > 40);
  // Yazının atası olmayan ama üstüne ya da altına binen boyalı katman (güç düğmesinin dolgusu, birlik kartının bekleme perdesi): renk hesabı yetmez, gerçek noktalar okunur
  const binen = [...document.querySelectorAll(kok ? kok + " *" : "body *")].filter((e) => /absolute|fixed/.test(getComputedStyle(e).position) && bilgi(e).kat.length && gorunur(e)).map((e) => [e, e.getBoundingClientRect()]).filter(([, r]) => r.width > 1 && r.height > 1);
  function cizimUstu(el, r) {   // yazının altında (kardeş) fotoğraf/tuval/çizim var ve arada dolu zemin yok mu
    if (el.closest("svg")) return true;
    for (const [c, q] of binen) if (!c.contains(el) && !el.contains(c) && Math.min(r.right, q.right) - Math.max(r.left, q.left) > 1 && Math.min(r.bottom, q.bottom) - Math.max(r.top, q.top) > 1) return true;
    for (const [c, q] of cizimler) {
      if (el.contains(c)) continue;
      const en = Math.min(r.right, q.right) - Math.max(r.left, q.left), boy = Math.min(r.bottom, q.bottom) - Math.max(r.top, q.top);
      if (en <= 0 || boy <= 0 || en * boy < r.width * r.height * .25) continue;
      let dolu = false; for (let e = el; e && !e.contains(c); e = e.parentElement) if (altinda(bilgi(e), r).dolu) { dolu = true; break; }
      if (!dolu) return true;
    }
    return false;
  }
  const sorun = [], piksel = [], gorulen = new Set(); let olculen = 0;
  document.querySelectorAll("[data-okz]").forEach((e) => e.removeAttribute("data-okz"));
  function olc(el, t, cs, ek = "") {
    const yazi = t.replace(/\p{Emoji_Presentation}|\p{Emoji}\uFE0F|[\s\u200d]/gu, ""); if (!yazi) return;   // renkli emoji yazı rengini kullanmaz
    const r = el.getBoundingClientRect(); if (r.width < 1 || r.height < 1 || r.right + scrollX <= 0 || !gorunur(el) || (perde && !perde.contains(el)) || (kok && !el.closest(kok))) return;
    const svg = el.closest("svg"), boya = svg ? cs.fill : cs.color, y = renkler(boya)[0];
    const px = parseFloat(cs.fontSize) * (el.offsetWidth ? r.width / el.offsetWidth : 1)   /* oyun ekrana ölçeklenir: boy, ekranda görünen boydur */, esik = px >= 24 || (+cs.fontWeight >= 700 && px >= 18.66) ? 3 : 4.5;
    const k = { yazi: (ek + t).slice(0, 60), esik, renk: boya, sinif: el.tagName.toLowerCase() + "." + (el.getAttribute("class") || "").slice(0, 40) };
    if (!y) { sorun.push({ ...k, oran: 0, zemin: "yazı rengi çözülemedi" }); return; }
    if (y[3] === 0) return;
    olculen++;
    let yer = r; for (let e = el.parentElement; e; e = e.parentElement) { const s = getComputedStyle(e), q = e.getBoundingClientRect(), x = (yer.left + yer.right) / 2, y = (yer.top + yer.bottom) / 2; if (/auto|scroll/.test(s.overflowY)) yer = q; else if (s.overflowY === "hidden" && (y > q.bottom || y < q.top || x > q.right || x < q.left)) { sorun.push({ ...k, oran: 0, zemin: "ekranın dışında kalıyor, kaydırılamıyor" }); return; } }
    const zincir = []; let q = r; for (let e = el; e; e = e.parentElement) { const b = bilgi(e); zincir.unshift(altinda(b, q)); if (b.kirpar) q = e.getBoundingClientRect(); }   // kaydırılan kutunun içindeki yazı, kutunun durduğu yerde okunur
    if (cizimUstu(el, r) || zincir.some((b, i) => b.resim && !zincir.slice(i + 1).some((x) => x.dolu))) {
      el.setAttribute("data-okz", ((el.getAttribute("data-okz") || "") + " " + piksel.length).trim()); piksel.push(k); return;
    }
    let kotu = null; for (const [a, b] of ciftler(zincir, y)) { const o = oranla(a, b); if (!kotu || o < kotu[0]) kotu = [o, b]; }
    if (kotu[0] < esik) sorun.push({ ...k, oran: +kotu[0].toFixed(2), zemin: `rgb(${kotu[1].map(Math.round)})` });
  }
  const pasif = (el) => { for (let e = el; e; e = e.parentElement) if (e.disabled) return true; return false; };
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = w.nextNode());) {
    const t = n.textContent.trim(), el = n.parentElement;
    if (!t || !el || gorulen.has(el) || /^(SCRIPT|STYLE|OPTION|TITLE|TEXTAREA)$/i.test(el.tagName) || pasif(el)) continue;
    gorulen.add(el); olc(el, t, getComputedStyle(el));
  }
  for (const el of document.querySelectorAll("input, textarea, select")) {
    if (pasif(el) || /^(checkbox|radio|range|color|file|hidden|button)$/.test(el.type)) continue;
    const v = el.tagName === "SELECT" ? el.selectedOptions[0]?.textContent.trim() : el.value;
    if (v) olc(el, v, getComputedStyle(el), "[değer] ");
    if (el.placeholder) { const ps = getComputedStyle(el, "::placeholder"); olc(el, el.placeholder, { color: ps.color, fontSize: ps.fontSize, fontWeight: ps.fontWeight }, "[ipucu] "); }
  }
  for (const el of document.querySelectorAll("body *")) for (const p of ["::before", "::after"]) {
    const cs = getComputedStyle(el, p), m = /^"(.*[\p{L}\p{N}].*)"$/u.exec(cs.content); if (m) olc(el, m[1], cs, `[${p}] `);
  }
  return { olculen, sorun, piksel };
}"""
# Yazı üç kez çekilir: olduğu gibi, parlak mor (harfin bastığı noktalar) ve saydam (altında ne var)
GIZLE = "[data-okz], [data-okz] * { color: var(--okz) !important; text-shadow: none !important; transition: none !important }"
PIKSEL = r"""async ([cekim, kutular]) => {
  const lum = (c) => { const f = (v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126*f(c[0]) + .7152*f(c[1]) + .0722*f(c[2]); };
  const oku = async (k) => { const im = new Image(); im.src = "data:image/png;base64," + k; await im.decode(); const c = document.createElement("canvas"); c.width = im.width; c.height = im.height; const x = c.getContext("2d", { willReadFrequently: true }); x.drawImage(im, 0, 0); return x; };
  const ac = await Promise.all(cekim.map(oku));
  return kutular.map((kutu) => {
    if (!kutu) return null;
    const [g, m, d] = ac.map((x) => x.getImageData(...kutu).data), o = [];
    const ayni = (a, b, j) => Math.abs(a[j] - b[j]) + Math.abs(a[j+1] - b[j+1]) + Math.abs(a[j+2] - b[j+2]);
    let en = 0; const f = []; for (let j = 0; j < d.length; j += 4) { const v = ayni(g, m, j) < 12 ? 0 : ayni(d, m, j); f.push(v);   /* renkli emoji (rengi değişmeyen nokta) sayılmaz */ if (v > en) en = v; }
    if (en < 100) return null;   // yazı ekranda görünmüyor (başka öğenin altında)
    for (let j = 0; j < d.length; j += 4) { if (f[j / 4] < en * .85) continue;   // harfin tam dolu noktaları
      const a = lum([g[j], g[j+1], g[j+2]]), b = [d[j], d[j+1], d[j+2]], z = lum(b); o.push([(Math.max(a, z) + .05) / (Math.min(a, z) + .05), b]); }
    o.sort((p, r) => p[0] - r[0]); return o.length ? o[Math.floor(o.length * .1)] : null;
  });
}"""
# Sayfa betiklerinden önce: sabit tohum, elle ilerleyen saat (her koşu aynı savaşı ölçer, çekim sırasında sahne donuk) ve tuval yazı ölçümü
TUVAL = r"""(() => {
  let tohum = 1923; Math.random = () => { tohum = (tohum + 0x6D2B79F5) >>> 0; let t = tohum; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296 };
  let T = 0; const q = []; window.requestAnimationFrame = f => { q.push(f); return q.length }; window.cancelAnimationFrame = () => {}; performance.now = () => T;
  // Ölçülmeyen ara karelerde oyun ilerler ama çizilmez (yalnız hız için)
  window.__kare = n => { const D = window.draw, bos = () => {}; for (let i = 0; i < (n || 1); i++) { if (D) window.draw = i < n - 1 ? bos : D; T += 33.333; for (const f of q.splice(0)) f(T) } };
  const ek = () => { const s = document.createElement('style'); s.textContent = 'button { color: #007aff } *, *::before, *::after { transition: none !important; animation: none !important }'; document.head.prepend(s) };
  document.head ? ek() : document.addEventListener('readystatechange', ek, { once: true });
  const P = CanvasRenderingContext2D.prototype, F = P.fillText; let O = null;
  const lin = []; for (let v = 0; v < 256; v++) { const x = v / 255; lin[v] = x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4 }
  const lum = (d, i) => .2126 * lin[d[i]] + .7152 * lin[d[i + 1]] + .0722 * lin[d[i + 2]];
  const oran = (a, b) => (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
  const yuzde = (l, p) => l[Math.min(l.length - 1, Math.floor(l.length * p))];
  const tuval = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c.getContext('2d', { willReadFrequently: true }) };
  // Sütun sütun (bir harf eni) en kötü karşıtlık: her sütunda yazının en açık/en koyu %10'u × çevrenin en kötü %10'u.
  function enKotu(yazi, zemin, m, w, h, r, dilim, dolu = 200) {
    let kotu = 99, say = 0; enKotu.yer = '';
    const yakin = new Uint8Array(w * h);   // harfin 2 ile r nokta ötesi, daire (1: ölçülür, 2: harfe bitişik)
    // Harfe bitişik nokta sayılmaz: tarayıcı aynı yazıyı iki tuvalde bir nokta kaydırabilir, o zaman harfin kendi yumuşak kenarı zemin sanılır.
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (m[(y * w + x) * 4 + 3] > 40) for (let j = Math.max(0, y - r); j <= Math.min(h - 1, y + r); j++) for (let i = Math.max(0, x - r); i <= Math.min(w - 1, x + r); i++) if ((i - x) ** 2 + (j - y) ** 2 <= r * r) yakin[j * w + i] = 1;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (m[(y * w + x) * 4 + 3] > 0) for (let j = Math.max(0, y - 1); j <= Math.min(h - 1, y + 1); j++) for (let i = Math.max(0, x - 1); i <= Math.min(w - 1, x + 1); i++) yakin[j * w + i] = 2;
    for (let x0 = 0; x0 < w; x0 += dilim) {
      const y = [], z = [], zk = [];
      for (let j = 0; j < h; j++) for (let i = x0; i < Math.min(w, x0 + dilim); i++) { const k = j * w + i, a = m[k * 4 + 3]; if (a > dolu) y.push(lum(yazi, k * 4)); else if (yakin[k] === 1) { z.push(lum(zemin, k * 4)); zk.push(k) } }
      if (y.length < 4 || z.length < 6) continue; say++;
      y.sort((a, b) => a - b);
      for (const t of [yuzde(y, .1), yuzde(y, .9)]) {
        const o = yuzde(z.map(v => oran(t, v)).sort((a, b) => a - b), .1); if (o >= kotu) continue; kotu = o;
        const v = zk.filter((k, i) => oran(t, z[i]) <= o), k = v[0];
        enKotu.yer = `+${k % w},${Math.floor(k / w)} zemin rgb(${zemin[k * 4]},${zemin[k * 4 + 1]},${zemin[k * 4 + 2]}); çevrede ${v.length}/${z.length} nokta`;   // bulguyu bulmak için: yazı kutusundaki yeri
      }
    }
    return say ? kotu : null;
  }
  let topla = null; window.__yazilar = is => { topla = []; is ? is() : __kare(1); const l = topla; topla = null; return l };   // yalnız yazıları verir (ingilizce.py)
  P.fillText = function (s, x, y, en) {
    if (topla) topla.push(String(s).trim());
    const c = this, yap = () => en === undefined ? F.call(c, s, x, y) : F.call(c, s, x, y, en);
    if (!O || !String(s).replace(/\p{Emoji_Presentation}/gu, '').trim()) return yap();
    const m = c.getTransform(), o = c.measureText(s), sahne = c.canvas.isConnected, olcek = sahne ? c.canvas.getBoundingClientRect().width / c.canvas.width : 1;
    const boy = parseFloat(c.font.match(/([\d.]+)px/)[1]) * Math.hypot(m.a, m.b), px = boy * olcek, kalin = /bold/.test(c.font) || parseInt(c.font) >= 700;
    const r = Math.max(2, Math.round(Math.min(boy * .15, 3 / olcek))), k = [[x - o.actualBoundingBoxLeft, y - o.actualBoundingBoxAscent], [x + o.actualBoundingBoxRight, y + o.actualBoundingBoxDescent]].map(p => [m.a * p[0] + m.c * p[1] + m.e, m.b * p[0] + m.d * p[1] + m.f]);
    const X = Math.max(0, Math.floor(k[0][0]) - r - 1), Y = Math.max(0, Math.floor(k[0][1]) - r - 1), w = Math.min(c.canvas.width, Math.ceil(k[1][0]) + r + 1) - X, h = Math.min(c.canvas.height, Math.ceil(k[1][1]) + r + 1) - Y;
    if (w < 4 || h < 4) return yap();
    const b = { yazi: String(s), renk: String(c.fillStyle), px, sahne, esik: px >= 24 || (kalin && px >= 18.66) ? 3 : 4.5, soluk: c.globalAlpha < .97, tasma: k[0][0] < -1 || k[1][0] > c.canvas.width + 1, tuval: c, X, Y, w, h, r };
    const mt = tuval(w, h); mt.setTransform(m.a, m.b, m.c, m.d, m.e - X, m.f - Y); mt.font = c.font; mt.textAlign = c.textAlign; mt.textBaseline = c.textBaseline; mt.fillStyle = '#fff'; F.call(mt, s, x, y);
    const im = /^\p{Emoji_Presentation}\s*/u.exec(s); if (im) mt.clearRect(x - o.actualBoundingBoxLeft - 2, y - 99, c.measureText(im[0]).width + 2, 199);   // baştaki renkli emoji sayılmaz
    b.maske = mt.getImageData(0, 0, w, h).data; yap(); O.push(b);
  };
  // Bir kare çizer (ya da verilen işi yapar), sonra her yazının SON halindeki gerçek noktalarını ölçer
  window.__olcKare = is => {
    O = []; is ? is() : __kare(1); const l = O; O = null;
    return l.map(b => { const d = b.tuval.getImageData(b.X, b.Y, b.w, b.h).data; if (!b.sahne) for (let i = 0; i < d.length; i += 4) for (let k = 0; k < 3; k++) d[i + k] += (255 - d[i + k]) * (1 - d[i + 3] / 255);   // saydam panel dokusunun ardında en kötüsü (beyaz) varsayılır
      const dilim = Math.max(8, Math.round(b.px)); const o = enKotu(d, d, b.maske, b.w, b.h, b.r, dilim) ?? enKotu(d, d, b.maske, b.w, b.h, b.r, dilim, 100);
      return { yazi: b.yazi, renk: b.renk, px: +b.px.toFixed(1), sahne: b.sahne, esik: b.esik, soluk: b.soluk, tasma: b.tasma, oran: o === null ? null : +o.toFixed(2), yer: enKotu.yer } });
  };
})();"""
# Mağaza sürümünün kabuğu yerine geçen taklit: puan, paylaşma, bildirim ve satın alma (hiçbir şey dışarı gitmez)
KABUK = """window.Capacitor = { isNativePlatform: () => true, getPlatform: () => 'ios', Plugins: { Share: { share: async () => {} }, InAppReview: { requestReview: async () => {} },
  NativePurchases: { getProducts: async () => ({ products: [{ priceString: '1,99 $' }] }), restorePurchases: async () => {}, getPurchases: async () => ({ purchases: [] }), purchaseProduct: async () => { throw new Error('deneme') } },
  LocalNotifications: { getPending: async () => ({ notifications: [] }), checkPermissions: async () => ({ display: 'denied' }), requestPermissions: async () => ({ display: 'denied' }), cancel: async () => {}, schedule: async () => {} } } };"""
KAYIT = """(() => { if (!localStorage.getItem('hisar_kara_gece_v1')) { localStorage.setItem('hisar_kara_gece_v1', JSON.stringify(%s)); localStorage.setItem('hisar_rehber_v1', JSON.stringify({ gor: {}, kapali: true })) } })();"""
ORTA = "{ v: 3, gold: 2600, unlocked: 75, stars: Array.from({ length: 74 }, (_, i) => i % 4), up: { erzak: 3, sur: 50, guc: 2, surok: 1, silah: 1 }, sound: false, read: ['m0'], best: 7 }"
USTA = "{ v: 3, gold: 987654, unlocked: 1923, stars: Array(1923).fill(3), up: { erzak: 10, sur: 4, guc: 12, alp: 8, ates: 10, surok: 3, mancinik: 3, hendek: 3, silah: 2 }, sound: false, read: [], best: 41, finished: true }"
YENI = "{ v: 3, gold: 0, unlocked: 1, stars: [], sound: false }"


class Olcum:
    def __init__(self, dil, boy):
        self.dil, self.boy, self.sorun, self.olculemeyen, self.say = dil, boy, [], [], collections.Counter()
        self.ad, self.tam, self.solukta = f"{dil} {boy[0]}x{boy[1]}", set(), {}

    def bulgu(self, ekran, yazi, oran=0, esik=1, renk="", zemin="", sinif=""):
        self.sorun.append((ekran, dict(yazi=yazi, oran=oran, esik=esik, renk=renk, zemin=zemin, sinif=sinif)))

    def kare(self, pg, ekran):
        if os.environ.get("KARE"):
            pg.screenshot(path=os.path.join(os.environ["KARE"], "".join(c if c.isalnum() else "-" for c in f"{self.ad} {ekran}") + ".png"), scale="css")

    def olc(self, pg, ekran, en_az, sart, kok=None):
        """sart: görünür olması gereken seçici (ekran/pencere gerçekten açıldı mı). kok: yalnız bu öğenin içi sayılır. en_az: en az kaç yazı."""
        pg.wait_for_timeout(120)
        if not pg.locator(sart).first.is_visible():
            self.bulgu(ekran, "EKRAN AÇILMADI", zemin=sart); return
        self.kare(pg, ekran)
        s = pg.evaluate(JS, kok); sorun = s["sorun"]
        if s["piksel"]:
            stil = pg.add_style_tag(content="/**/"); renk = lambda c: stil.evaluate("(e, c) => { e.textContent = c }", c and GIZLE + f" :root {{ --okz: {c} }}")
            kalan, kaydir = list(range(len(s["piksel"]))), False
            while kalan:   # üç çekim ekrandaki bütün yazılara yeter; listenin görünmeyen yerindekiler için ilk kalana kaydırılıp yeniden çekilir
                if kaydir: pg.evaluate("i => document.querySelector(`[data-okz~=\"${i}\"]`)?.scrollIntoView({ block: 'nearest', inline: 'nearest' })", kalan[0])
                cekim = []
                for c in ("", "#f0f", "transparent"): renk(c); cekim.append(base64.b64encode(pg.screenshot()).decode())
                renk(""); kutular = pg.evaluate("""([l, W, H, d]) => l.map(i => { const e = document.querySelector(`[data-okz~="${i}"]`); if (!e) return null; const r = e.getBoundingClientRect();
                    const x = Math.max(0, Math.floor(r.left * d)), y = Math.max(0, Math.floor(r.top * d)), w = Math.min(W * d, Math.ceil(r.right * d)) - x, h = Math.min(H * d, Math.ceil(r.bottom * d)) - y; return w > 0 && h > 0 ? [x, y, w, h] : null })""", [kalan, *self.boy, SIKLIK])
                sonuc = dict(zip(kalan, pg.evaluate(PIKSEL, [cekim, kutular])))
                for i, r in sonuc.items():
                    k = s["piksel"][i]
                    if r and r[0] < k["esik"]: sorun.append({**k, "oran": round(r[0], 2), "zemin": f"görünen rgb({','.join(map(str, r[1]))})"})
                if kaydir and not sonuc[kalan[0]]: self.olculemeyen.append((ekran, s["piksel"][kalan[0]]["yazi"])); sonuc[kalan[0]] = 1
                kalan, kaydir = [i for i in kalan if not sonuc[i]], True
            stil.evaluate("e => e.remove()")
        self.say[ekran] += s["olculen"]
        if s["olculen"] < en_az: self.bulgu(ekran, "EKRAN ÖLÇÜLEMEDİ", esik=en_az, zemin=f"{s['olculen']} yazı")
        for x in sorun: self.sorun.append((ekran, x))

    def tuval(self, pg, ekran, is_=""):
        """Bir savaş karesi çizer ve sahneye yazılan her yazıyı ölçer. Belirip sönen yazı tam göründüğü karede sayılır."""
        for x in pg.evaluate(f"() => __olcKare({is_})"):
            if x["soluk"]: self.solukta.setdefault(x["yazi"], ekran); continue
            if x["oran"] is None: self.olculemeyen.append((ekran, x["yazi"])); continue
            self.tam.add(x["yazi"]); self.say[ekran] += 1
            if x["oran"] < x["esik"]: self.bulgu(ekran, x["yazi"], x["oran"], x["esik"], x["renk"], x["yer"], f"{'sahne' if x['sahne'] else 'masa'} {x['px']}px")
            if x["tasma"]: self.bulgu(ekran, x["yazi"], zemin="yazı sahnenin dışına taşıyor", sinif="sahne")


def sayfa(o, b, kayit=ORTA, kabuk=False, dil=True, sorgu="", ek=""):
    ctx = b.new_context(viewport={"width": o.boy[0], "height": o.boy[1]}, device_scale_factor=SIKLIK, locale="tr-TR" if o.dil == "tr" else "en-GB")
    ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith((ADRES, "data:", "blob:")) else r.abort())
    ctx.add_init_script(TUVAL); ctx.add_init_script(KAYIT % kayit)
    if kabuk: ctx.add_init_script(KABUK)
    if ek: ctx.add_init_script(ek)
    if dil: ctx.add_init_script(f"localStorage.setItem('mranduv.dil', '{o.dil}')")
    pg = ctx.new_page(); pg.on("pageerror", lambda e: o.bulgu("sayfa hatası", str(e)[:200]))
    pg.goto(ADRES + "/index.html" + sorgu); pg.wait_for_timeout(300)
    js = lambda s: (pg.evaluate("() => { " + s + " }"), pg.wait_for_timeout(80))
    return ctx, pg, js


def ortak_pencereler(o, pg, js, on):
    js("Vitrin.ac()"); o.olc(pg, on + "Oyunlarımız", 20, ".vtKutu .vtKart", ".vtPerde"); js("Vitrin.kapat()")
    js("TamSurum.ac(null, null, 38)"); o.olc(pg, on + "Tam Sürüm", 5, ".tsKutu .tsAl", ".tsPerde")
    if on == "mağaza: ": pg.locator(".tsGeri").click(); pg.wait_for_timeout(300); o.olc(pg, on + "Tam Sürüm, bulunamadı", 6, ".tsMsj:not(:empty)", ".tsPerde")
    js("TamSurum.kapat()")


def dik(o, b):
    ctx, pg, js = sayfa(o, b, dil=False); o.olc(pg, "dil sorusu, dik", 4, "#dilSoru", "#dilSoru")
    c = [(js(f"document.querySelector('#rotate').style.visibility = '{v}'"), pg.screenshot())[1] for v in ("", "hidden", "")]   # sorunun ardından "yan çevir" yazısı seçiliyor mu
    if c[0] != c[1]: o.bulgu("dil sorusu, dik", "arkadaki yazı görünüyor", zemin="#rotate")
    pg.locator(f"#dilSoru [data-k={o.dil}]").click()
    o.olc(pg, "telefonunu yan çevir", 1, "#rotate", "#rotate"); ortak_pencereler(o, pg, js, "dik: "); ctx.close()


def menuler(o, b):
    ctx, pg, js = sayfa(o, b, YENI, dil=False); m = lambda ad, n, sart, kok=None: o.olc(pg, ad, n, sart, kok)
    m("dil sorusu", 4, "#dilSoru", "#dilSoru"); pg.locator(f"#dilSoru [data-k={o.dil}]").click(); pg.wait_for_timeout(200)
    js("rhKaydet({ gor: {}, kapali: false }); show('menu')")
    m("yeni oyuncu: ana menü", 14, "#scrMenu", "#scrMenu"); m("rehber kartı, menü", 4, "#rhKart.on", "#rhKart"); js("rhTamam(); show('levels')")
    m("yeni oyuncu: Sefer Haritası", 60, "#scrLevels", "#scrLevels"); m("rehber kartı, harita", 4, "#rhKart.on", "#rhKart"); js("rhTemizle(); openPrep(0)")
    m("yeni oyuncu: Sefer Hazırlığı", 30, "#ovPrep.on", "#ovPrep"); js("rhTemizle(); show('camp')"); m("yeni oyuncu: Ordugâh", 60, "#scrCamp", "#scrCamp"); js("rhTemizle(); show('help')")
    m("yeni oyuncu: Nasıl Oynanır", 60, "#rhListe .yeni", "#scrHelp"); ctx.close()

    ctx, pg, js = sayfa(o, b); js("show('menu')"); m("ana menü", 20, "#scrMenu", "#scrMenu")
    js("selMsg = 'l73'; renderMenu()"); m("mektup, fethedilen bölüm", 20, "#ibody", "#scrMenu")
    js("S.unlocked = 38; show('levels')"); m("Sefer Haritası, kilitli bölümler", 80, "#scrLevels .lv.lock", "#scrLevels"); js("S.unlocked = 75; curReg = null; show('levels')"); m("Sefer Haritası", 80, "#bEndless", "#scrLevels")
    js("curReg = 0; renderLevels()"); m("Sefer Haritası, ilk sayfa", 80, "#rPrev.dis", "#scrLevels"); js("curReg = 5; renderLevels()"); m("Sefer Haritası, kilitli bölge", 50, "#rHead", "#scrLevels")
    for i, ad in ((9, "dev"), (49, "dev"), ("LEVELS.findIndex((L, i) => i < 75 && L.mod && !L.boss)", "kurallı")): js(f"openLv({i})"); m(f"bölüm kartı, {ad}", 6, "#ovLv.on", "#ovLv")
    js("openPrep(74)"); m("Sefer Hazırlığı", 35, "#ovPrep.on", "#ovPrep"); js("prSel = []; renderPrep()"); m("Sefer Hazırlığı, birlik seçilmedi", 35, "#prGo.dis", "#ovPrep")
    js("S.unlocked = 6; openPrep(4)"); m("Sefer Hazırlığı, kilitli birlikler", 35, "#prPows .lock", "#ovPrep"); js("S.unlocked = 75; openPrep(74, true)"); m("Sefer Hazırlığı, Sonsuz Dalga", 35, "#ovPrep.on", "#ovPrep")
    js("document.getElementById('ovPrep').classList.remove('on'); show('camp')"); m("Ordugâh", 60, "#scrCamp .btn.dis", "#scrCamp"); js("show('help')"); m("Nasıl Oynanır", 60, "#scrHelp", "#scrHelp")
    js("show('settings')"); m("Ayarlar", 40, "#ayarT .btn", "#scrSettings"); js("SesAyar.ayarla('muzik', false); S.sound = true; const d = rhDurum(); d.kapali = false; rhKaydet(d); renderSettings()"); m("Ayarlar, öbür seçenekler", 40, "#ayarT .btn", "#scrSettings")
    js("verileriSil()"); m("silme sorusu", 4, "#ovAsk.on", "#ovAsk"); js("document.getElementById('ovAsk').classList.remove('on'); tost('Rehber baştan gösterilecek.'); clearTimeout(tostT)"); m("bildirim", 1, "#tost.on", "#tost"); ortak_pencereler(o, pg, js, "web: "); ctx.close()

    ctx, pg, js = sayfa(o, b, USTA); js("show('menu')"); m("usta: ana menü", 30, "#scrMenu", "#scrMenu"); js("show('camp')"); m("usta: Ordugâh", 60, "#ranks .on", "#scrCamp"); js("curReg = null; show('levels')"); m("usta: Sefer Haritası", 60, "#rNext.dis", "#scrLevels"); ctx.close()

    ctx, pg, js = sayfa(o, b, "Object.assign(" + ORTA + ", { unlocked: 20 })", kabuk=True); js("show('menu')"); m("mağaza: ana menü", 20, "#scrMenu .tsEk", "#scrMenu"); js("show('settings')"); m("mağaza: Ayarlar", 40, "#ayarT .btn", "#scrSettings")
    pg.locator("#scrSettings .btn.red").scroll_into_view_if_needed(); o.kare(pg, "mağaza: Ayarlar sonu"); ortak_pencereler(o, pg, js, "mağaza: ")
    js("BildirimOrtak.basari(); BildirimOrtak.basari()"); pg.wait_for_timeout(2800); m("mağaza: bildirim sorusu", 4, "#bilOrtak", "#bilOrtak"); js("document.getElementById('bilOrtak')?.remove(); BildirimOrtak.basari = () => {}")
    js("S.stars = []; startLevel(19); B.pBase.hp = B.pBase.max * .5; endGame(true); __kare(60)"); m("mağaza: zafer ve puan sorusu", 18, "#ovRes.on .puanK", "#ovRes"); ctx.close()


HUD = "#topHud, #hud"
def savas_sayfasi(o, b):   # göstergeler, düğmeler, mola, sonuç
    ctx, pg, js = sayfa(o, b); m = lambda ad, n, sart, kok=None: o.olc(pg, ad, n, sart, kok)
    def g(ad, sart="#hud"): m(ad + ", üst", 4, "#lvChip", "#topHud"); m(ad + ", alt", 18, sart, "#hud")
    js("S.loadout = ['sekban', 'okcu', 'humbara', 'ozan', 'bey', 'bahadir']; S.powers = ['mancinik', 'gurz']; startLevel(74); __kare(4)"); g("savaş başı", ".ubtn.poor")
    js("B.food = 999; B.mana = 100; B.manaRate = 0; __kare(3); for (let k = 0; k < 6; k++) trySpawn(k); __kare(6)"); g("savaş, kartlar beklemede", ".pwBtn.ready")
    for d in (25, 45, 70): js(f"B.mana = pwCost(B.pw[0]) * {d / 100}; B.cds = B.cds.map((x, k) => UNITS[B.slots[k]].cd * {1 - d / 100}); __kare(3)"); g(f"savaş, ocak %{d}")
    js("B.cds.fill(0); document.querySelectorAll('.hbtn').forEach(e => e.classList.add('down')); __kare(3)"); g("savaş, düğmeler basılı", ".hbtn.down")
    js("setPause(true); __kare(2)"); m("mola", 5, "#ovPause.on", "#ovPause"); js("setPause(false); B.speed = 3; endGame(false); __kare(80)"); m("yenilgi", 9, "#ovRes.on", "#ovRes")
    js("startLevel(LEVELS.findIndex((L, i) => i < 75 && L.mod === 'yaya')); B.slots[0] = 3; buildUnitButtons(); B.slots[1] = 11; __kare(4)"); g("savaş, kilitli birlik ve bu bölümde olmayan", ".ubtn.locked")
    js("S.unlocked = 1; startLevel(0); __kare(4)"); g("ilk bölüm", ".ubtn.locked"); js("S.unlocked = 75")
    for i in (0, 1, 2): js(f"startLevel({[8, 9, 48][i]}); B.coins.push({{ x: 400, lane: 0, v: 40, t: 0 }}); B.pBase.hp = B.pBase.max * {[.2, .5, 1][i]}; endGame(true); __kare(80)"); m(f"zafer, {i + 1} yıldız", 12, "#ovRes.on .stars", "#ovRes")
    js("startEndless(); B.wave = 9; endGame(false); __kare(80)"); m("Sonsuz Dalga sonucu, rekor", 10, "#ovRes.on", "#ovRes")
    js("rhKaydet({ gor: {}, kapali: false }); startLevel(9); __kare(3)")
    for k in range(3): m(f"rehber kartı, savaş {k + 1}", 4, "#rhKart.on", "#rhKart"); js("rhTamam()")
    ctx.close()


# VR: menüdeki VR düğmeleri (gözlük varmış gibi) ve maketin panelleri (?masa=vr önizlemesi). Panel dokusunun noktası, gözlükte aşağı yukarı ekran noktasıdır.
GOZLUK = "Object.defineProperty(navigator, 'xr', { value: { isSessionSupported: async () => true, requestSession: async () => { throw new Error('deneme') }, addEventListener() {} } })"
SONUC = "() => HISAR.onResult({ win: %s, endless: %s, wave: 9, best: 41, rec: %s, stars: %d, last: %s, rk: %s, kills: 28, gold: 581, bonus: 199, hazine: 98844, i: %d, ad: LEVELS[%d].ad })"
def masa(o, b):
    ctx, pg, js = sayfa(o, b, ek=GOZLUK); pg.wait_for_function("document.body.classList.contains('xr-ok')", timeout=120000, polling=100); m = lambda ad, n, sart, kok=None: o.olc(pg, ad, n, sart, kok)
    js("show('menu')"); m("VR: ana menü", 20, "#bVR", "#scrMenu"); js("show('levels'); openLv(9)"); m("VR: bölüm kartı", 6, "#lvVR", "#ovLv"); js("openPrep(74)"); m("VR: Sefer Hazırlığı", 35, "#prVR", "#ovPrep"); ctx.close()
    ctx, pg, js = sayfa(o, b, ek=GOZLUK, sorgu="?quest=1"); pg.wait_for_selector("#questGate"); m = lambda ad, n, sart, kok=None: o.olc(pg, ad, n, sart, kok); m("VR: Masaya Otur", 3, "#questGate", "#questGate"); ctx.close()
    ctx, pg, js = sayfa(o, b, sorgu="?masa=vr&b=75"); pg.wait_for_function("window.HISAR_VR && HISAR_VR.mapPanel", timeout=120000, polling=100); t = lambda ad, is_: o.tuval(pg, "VR paneli: " + ad, is_); hud = lambda ad: t(ad, "() => HISAR_VR.drawHud(true)")
    js("B.banner = null; __kare(2)"); t("ilk kare", "() => { B.pBase.hp -= 1; B.eBase.hp -= 1; banner('Düşman dalgası!', 1.6, '#ff8a6a'); B.texts.push({ x: 300, y: 200, txt: '+42', col: '#f5d36b', life: 1 }); __kare(1) }")
    js("B.food = 5"); hud("erzak yok"); js("B.food = 999; B.slots = [0, 1, 9, 10, 11, 4]; B.cds = B.cds.map((x, k) => UNITS[B.slots[k]].cd)"); hud("kartlar beklemede")
    for d in (0, 25, 45, 70, 100):
        for k in (0, 2, 4): js(f"B.pw = [POWERS[{k}].id, POWERS[{k + 1}].id]; B.mana = pwCost(B.pw[0]) * {d / 100}; B.cds = B.cds.map((x, k) => UNITS[B.slots[k]].cd * {1 - d / 100})"); hud(f"ocak %{d}")
    js("S.unlocked = 6; startLevel(LEVELS.findIndex(L => L.mod === 'yaya')); B.slots = [0, 3, 4, 9, 10, 11]"); hud("kilitli ve bu bölümde olmayan birlik"); js("S.unlocked = 75")
    for k in range(3): t("mola", "() => HISAR_VR.setVrPause(true)"); js("HISAR_VR.cycleView()")
    for ad, x in (("zafer", ("true", "false", "false", 2, "false", "null", 9, 9)), ("son zafer, rütbe", ("true", "false", "false", 1, "true", "RANKS[0]", 1922, 1922)), ("yenilgi", ("false", "false", "false", 0, "false", "null", 9, 9)), ("Sonsuz Dalga, rekor", ("false", "true", "true", 0, "false", "null", 9, 9)), ("Sonsuz Dalga", ("false", "true", "false", 0, "false", "null", 9, 9))): t(ad, SONUC % x)
    for i in (0, 9, 50, 53, 73, 74): t(f"harita, bölüm {i + 1}", f"() => HISAR_VR.openMap({i})")
    # 1923 bölümün mod ve bölüm açıklaması haritaya sığıyor mu (sığmayan yazının sonu sessizce düşer)
    for y in pg.evaluate("""() => { const u = S.unlocked, l = new Set(), w = HISAR_VR.wrap; S.unlocked = LEVELS.length; for (let i = 0; i < LEVELS.length; i++) { w.kesildi = null; HISAR_VR.openMap(i); HISAR_VR.drawMap(); if (w.kesildi) l.add(w.kesildi) } S.unlocked = u; return [...l] }"""): o.bulgu("VR paneli: harita", y, zemin="yazının sonu kesildi")
    for g in (2600, 0): js(f"S.gold = {g}; HISAR_VR.mapPanel.btns.find(b => b.id === 'tabcamp').fn()"); t("Ordugâh", "() => HISAR_VR.drawMap()"); js("HISAR_VR.openMap(74)")
    if os.environ.get("KARE"):
        for ad, is_ in (("harita", "HISAR_VR.openMap(9)"), ("kamp", "HISAR_VR.mapPanel.btns.find(b => b.id === 'tabcamp').fn(); HISAR_VR.drawMap()"), ("sonuc", "(" + SONUC % ("true", "false", "false", 2, "false", "RANKS[0]", 9, 9) + ")()"), ("mola", "HISAR_VR.setVrPause(true)"), ("hud", "startLevel(74); B.food = 100; B.mana = 35; B.cds[1] = 2; HISAR_VR.drawHud(true)")):
            js(is_); v = pg.evaluate("p => HISAR_VR[p].c.toDataURL()", {"harita": "mapPanel", "kamp": "mapPanel", "sonuc": "resPanel", "mola": "pausePanel", "hud": "hudPanel"}[ad]); open(os.path.join(os.environ["KARE"], f"{o.dil}-vr-{ad}.png"), "wb").write(base64.b64decode(v.split(",")[1]))
    ctx.close()


# Savaş sahnesine çizilen yazılar: 20 bölgenin her birinde bütün olaylar; kalabalık, sis, kar, parlama ve sarsıntı içinde
OLAY = """(k) => { const r = B.L.region; B.food = 999; B.mana = 100; const h = B.hero; if (h.hp > 0 && k < 18) h.hp = Math.max(h.hp, h.max * .6);
  if (k % 3 === 0 || k === 4) { B.cds.fill(0); for (let n = 0; n < (k === 0 || k === 4 ? 1 : 6); n++) trySpawn(n) }
  B.heroIn = k % 6 < 4 ? 1 : -1; if (k === 1) spawnFoe(B.L.boss || 'tepegoz'); if (k === 2) spawnFoe('erlik');
  if (k % 2 === 1) { B.pw[0] = POWERS[(k >> 1) % 6].id; power(0) }
  if (k % 4 === 2) { B.coins.push({ x: h.x + 14, lane: 0, v: 40 + k, t: 0 }); for (const u of B.units) if (u.side === 0) u.hp *= .8 }
  if (k === 10) B.waveT = 0; if (k === 11) { const d = B.units.find(u => u.boss); if (d) hurt(d, 1e9, true) } if (k === 13) { B.t = 101 } if (k === 16 && B.L.mod) B.modBan = true; if (k === 15) banner('Erlik Gölge çağırdı!', 1.4, '#d06aff');
  if (k === 18) hurt(h, 1e9, true); if (k === 24) { h.dead = 0 } }"""
BEKLENEN = ["ALP ER", "OZAN", "HİSAR BEYİ", "KIZIL BAHADIR", "Ozan sahada!", "Ozan zaten sahada", "Ok yağmuru!", "Mancınıklar ateşte!", "Sur borusu öttü! Ordu coştu", "Alp'in Gürzü!", "Kurt akını!", "Alp Er yaralandı! 5 sn sonra döner", "Alp Er dönüyor: 5 sn",
            "Alp Er sahada!", "TEPEGÖZ GELİYOR!", "ERLİK HAN GELİYOR!", "Tepegöz devrildi!", "Kara Kule azdı: düşman güçleniyor!", "Düşman dalgası!", "Erlik Gölge çağırdı!", "Dalga 1", "🌫 Sisli Gece", "ZAFER!", "HİSAR DÜŞTÜ", "Sonsuz Dalga: dayanabildiğin kadar dayan!", "+42"]
def savas_sahnesi(o, b, grafik):
    ctx, pg, js = sayfa(o, b, USTA); js(f"GrafikAyar.ayarla('{grafik}'); S.loadout = ['ozan', 'bey', 'bahadir', 'okcu', 'sekban', 'kalkan']")
    bolgeler = range(20) if grafik == "yuksek" else (0, 2, 7, 12)
    for r in bolgeler:
        ad = f"sahne [{grafik}] bölge {r + 1}"
        js(f"const a = {r} * RSZ, sis = LEVELS.findIndex((L, i) => i >= a && L.mod === 'sis'); startLevel({r} % 3 === 1 ? a + 9 : sis >= a && sis < a + RSZ ? sis : a + 9); B.modBan = !!B.L.mod")
        pg.evaluate("__kare(12)"); o.tuval(pg, ad)
        for k in range(28):
            pg.evaluate(OLAY, k)
            for n in (9, 9): pg.evaluate("n => __kare(n)", n); o.tuval(pg, ad)
            if k in (5, 9): o.kare(pg, f"{ad} an {k}")
        js(f"endGame({'true' if r % 2 else 'false'}); __kare(14)"); o.tuval(pg, ad); o.kare(pg, ad + " son")
    js("startEndless(); __kare(12)"); o.tuval(pg, "sahne Sonsuz Dalga"); js("B.waveT = 0; __kare(12)"); o.tuval(pg, "sahne Sonsuz Dalga"); o.kare(pg, "sahne Sonsuz Dalga")
    if grafik == "yuksek":
        for y in pg.evaluate("l => l.map(DIL.t)", BEKLENEN):
            if not any(y in t for t in o.tam): o.bulgu("sahne", y, zemin="beklenen sahne yazısı tam görünür ölçülmedi")
    ctx.close()


def tarayici(p):
    yol = os.environ.get("CHROMIUM", "/opt/pw-browsers/chromium"); return p.chromium.launch(**({"executable_path": yol} if os.path.isfile(yol) else {}))


def sunucu():
    global ADRES
    class Sessiz(SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Sessiz, directory=WWW)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    ADRES = f"http://127.0.0.1:{srv.server_port}"


def kos(is_):
    o = Olcum(*is_)
    with sync_playwright() as p:
        b = tarayici(p)
        if o.boy[0] < o.boy[1] and o.boy[0] <= 900: dik(o, b)
        else: menuler(o, b); savas_sayfasi(o, b); savas_sahnesi(o, b, "yuksek"); savas_sahnesi(o, b, "dusuk"); masa(o, b)
        b.close()
    for e, y in sorted(set(o.olculemeyen)): o.bulgu(e, y, zemin="başka öğenin altında, görünmüyor")
    for y, e in o.solukta.items():
        if y not in o.tam: o.bulgu(e, y, zemin="yalnız yarı saydam göründü")
    return o


if __name__ == "__main__":
    sunucu(); toplam, gorulen = 0, set()
    with ThreadPoolExecutor(2) as h:
        for o in h.map(kos, [(d, boy) for boy in BOYLAR for d in DILLER]):
            toplam += len(o.sorun); print(f"== {o.ad}: {len(o.say)} ekranda {sum(o.say.values())} yazı ölçüldü, {len(o.sorun)} bulgu")
            for ekran, x in o.sorun:
                a = (x["yazi"], x["sinif"], x["renk"], x["zemin"] if "sahne" not in x["sinif"] else "", ekran if not x["oran"] else 0)
                if a not in gorulen: gorulen.add(a); print(f"   {ekran}: {x['oran']} < {x['esik']}  {x['sinif']}  \"{x['yazi']}\"  {x['renk']} / {x['zemin']}")
    print("okunurluk:", "sorun yok" if not toplam else f"{toplam} bulgu ({len(gorulen)} ayrı)")
    sys.exit(1 if toplam else 0)
