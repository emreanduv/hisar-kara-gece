// Oyun kolu denemesi: oyun yalnız (taklit) kolla açılıştan savaşa kadar oynanır; fare ve klavye kullanılmaz.
// Kullanım: node araclar/oyun-kolu-deneme.cjs [görüntü klasörü]
const { chromium } = require('playwright'), path = require('path'), fs = require('fs');
const cikti = process.argv[2]; let hata = 0; const h = (ok, m) => { console.log((ok ? 'tamam  ' : 'HATA   ') + m); if (!ok) hata++; };
const D = { a: 0, b: 1, x: 2, y: 3, lb: 4, rb: 5, lt: 6, rt: 7, geri: 8, start: 9, yuk: 12, asa: 13, sol: 14, sag: 15 };
(async () => {
  const b = await chromium.launch(), s = await b.newPage({ viewport: { width: 1280, height: 720 } }), sh = []; s.on('pageerror', (e) => sh.push(e.message));
  await s.addInitScript(() => { const g = { connected: true, id: 'deneme', index: 0, mapping: 'standard', axes: [0, 0, 0, 0], buttons: Array.from({ length: 17 }, () => ({ pressed: false, value: 0 })) }; window.__kol = g; navigator.getGamepads = () => [g]; localStorage.setItem('hisar_deneme', '1'); });
  await s.goto('file://' + path.join(__dirname, '..', 'www', 'index.html')); await s.waitForTimeout(1200);
  const bas = async (t, ms = 140) => { await s.evaluate((i) => { __kol.buttons[i] = { pressed: true, value: 1 }; }, D[t]); await s.waitForTimeout(ms); await s.evaluate((i) => { __kol.buttons[i] = { pressed: false, value: 0 }; }, D[t]); await s.waitForTimeout(170); };
  const odak = () => s.evaluate(() => { const o = document.querySelector('.kol-odak'); return o ? o.id || o.textContent.slice(0, 20) : null; });
  const foto = (n) => cikti && s.screenshot({ path: path.join(cikti, n + '.png') });
  if (cikti) fs.mkdirSync(cikti, { recursive: true });
  const rehber = async () => { for (let i = 0; i < 6 && await s.evaluate(() => !!rhAcik); i++) await bas('a'); };
  await bas('a'); h(!(await s.$('#dilSoru')), 'dil sorusu A ile geçildi');
  h(await s.evaluate(() => !!rhAcik) && await odak() === 'bRhTamam', 'ipucu kartında odak Anladım: ' + await odak());
  await rehber(); h(await s.evaluate(() => { const a = document.querySelector('#bSettings').getBoundingClientRect(), f = document.querySelector('#scrMenu .footbar').getBoundingClientRect(); return a.height > 20 && a.bottom <= f.top; }), 'Ayarlar düğmesi görünüyor'); h(await odak() === 'bPlay', 'ana menüde odak Devam: ' + await odak()); await foto('menu');
  for (const t of ['asa', 'sag']) if (await odak() !== 'bHelp') await bas(t); h(await odak() === 'bHelp', 'yön haçıyla Nasıl Oynanır: ' + await odak());
  await bas('a'); h(await s.evaluate(() => cur) === 'help', 'A ile Nasıl Oynanır'); await foto('yardim'); await bas('b'); h(await s.evaluate(() => cur) === 'menu', 'B ile geri');
  await bas('a'); await rehber(); h(await s.evaluate(() => cur) === 'levels', 'Devam → Sefer Haritası'); await bas('a');
  h(await s.evaluate(() => document.getElementById('ovLv').classList.contains('on')), 'bölüm kartı açıldı: ' + await odak());
  await bas('b'); h(!(await s.evaluate(() => document.getElementById('ovLv').classList.contains('on'))), 'B kartı kapattı');
  await bas('a'); await bas('a'); await rehber(); h(await s.evaluate(() => document.getElementById('ovPrep').classList.contains('on')), 'Sefer Hazırlığı: ' + await odak());
  await bas('yuk'); await bas('yuk'); const o1 = await odak(), n1 = await s.evaluate(() => prSel.length + '/' + prPw.length); await bas('a'); const o2 = await odak(), n2 = await s.evaluate(() => prSel.length + '/' + prPw.length); await foto('hazirlik');
  h(n1 !== n2 && o1 === o2, `seçim değişti, odak yerinde kaldı: ${o1} ${n1} → ${n2}`); await bas('a');
  for (let i = 0; i < 5 && await odak() !== 'prGo'; i++) await bas('asa'); for (let i = 0; i < 3 && await odak() !== 'prGo'; i++) await bas('sag');
  await bas('a', 700); h(await s.evaluate(() => cur) === 'battle', 'savaş başladı'); await rehber();
  h(await s.evaluate(() => B.paused === false && !B.over), 'savaş akıyor');
  h(await s.evaluate(() => B.cds.every((x) => !(x > 0))), 'menüdeki A savaşa taşmadı');
  await s.evaluate(() => { B.food = 999; }); await bas('a'); h(await s.evaluate(() => B.cds[0] > 0), 'A birinci birliği çıkardı');
  await s.evaluate(() => { __kol.axes[0] = 1; }); await s.waitForTimeout(200); const yuru = await s.evaluate(() => B.heroIn); await s.evaluate(() => { __kol.axes[0] = 0; }); await s.waitForTimeout(150);
  h(yuru === 1 && await s.evaluate(() => B.heroIn) === 0, 'sol çubuk Alp Er\'i yürüttü, bırakınca durdu');
  await rehber(); const v = await s.evaluate(() => B.speed); await bas('geri'); h(await s.evaluate(() => B.speed) !== v, 'Geri tuşu hızı değiştirdi'); await foto('savas');
  await rehber(); await bas('start'); h(await s.evaluate(() => B.paused), 'Start mola'); await foto('mola'); await bas('b'); h(!(await s.evaluate(() => B.paused)), 'B ile devam');
  h(!sh.length, 'sayfa hatası yok ' + sh.slice(0, 3).join(' | ')); await b.close(); console.log('oyun-kolu-deneme hata=' + hata); process.exit(hata ? 1 : 0);
})().catch((e) => { console.log('HATA   ' + e.message); process.exit(1); });
