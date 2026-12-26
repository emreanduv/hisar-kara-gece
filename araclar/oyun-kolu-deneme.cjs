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
  await s.evaluate(() => { const x = rhDurum(); x.kapali = true; rhKaydet(x); }); await rehber(); await bas('start'); h(await s.evaluate(() => B.paused), 'Start mola'); await foto('mola'); await bas('b'); h(!(await s.evaluate(() => B.paused)), 'B ile devam');   // ipuçları kapalı: tam bu anda çıkan "Güç hazır" ipucu savaşı yeniden durduruyordu (yavaş makinede)
  // Ayarlar: kutunun kırptığı satırlara da kolla inilir, soru penceresinin ardındakilere inilmez
  for (const [w, y] of [[844, 390], [667, 375], [1280, 800]]) {
    const ad = `Ayarlar ${w}x${y}: `; await s.setViewportSize({ width: w, height: y }); await s.evaluate(() => { document.getElementById('ayarKutu').scrollTop = 0; show('settings'); surerYaz(); }); await s.waitForTimeout(250);
    const satir = () => s.evaluate(() => { const o = document.querySelector('.kol-odak'), t = o && o.closest('#ayarT tr'); if (!t) return null; const k = document.getElementById('ayarKutu').getBoundingClientRect(), r = o.getBoundingClientRect(); return (r.top >= k.top - 1 && r.bottom <= k.bottom + 1 - (document.getElementById('ayarKutu').classList.contains('sonda') ? 0 : 24) ? '' : 'GÖRÜNMÜYOR ') + t.querySelector('.unm').textContent; });
    const kenar = () => s.evaluate(() => { const k = document.getElementById('ayarKutu'); return [k.scrollHeight - k.clientHeight - k.scrollTop > 4, getComputedStyle(k, '::after').visibility === 'visible' && getComputedStyle(k, '::after').content !== 'none']; });
    // Çekirdeğin kendi sınaması: kutu tam satır arasında bitiyor, kenar payı yok; gerçek oyun kolu yalnız kırpılmış satırı aday saydığı için ilerleyebilir
    await s.evaluate(() => { const k = document.getElementById('ayarKutu'), st = document.createElement('style'); st.id = 'tamSatir'; st.textContent = '#ayarKutu{scroll-padding:0!important}#ayarKutu::after{display:none!important}'; document.head.appendChild(st);
      const b = k.getBoundingClientRect(), u = k.offsetHeight / b.height, l = [...k.querySelectorAll('tr')].map((t) => t.getBoundingClientRect().bottom).filter((x) => x < b.bottom); k.style.bottom = 'auto'; k.style.height = (l[l.length - 1] - b.top) * u + 'px'; });
    for (let i = 0; i < 20 && !/Verilerimi sil$/.test(await satir() || ''); i++) { await bas('asa'); if (await odak() === 'Ana Menü') break; } const inen = await satir() || await odak();
    h(/Verilerimi sil$/.test(inen || ''), ad + 'kutu tam satırda bitince de son satıra inildi: ' + String(inen).replace('GÖRÜNMÜYOR ', ''));
    await s.evaluate(() => { document.getElementById('tamSatir').remove(); const k = document.getElementById('ayarKutu'); k.style.height = ''; k.style.bottom = '74px'; k.scrollTop = 0; surerYaz(); }); await s.waitForTimeout(150);
    const ilkKenar = await kenar(); await foto('ayarlar-' + w);
    const hepsi = await s.evaluate(() => [...document.querySelectorAll('#ayarT .unm')].map((x) => x.textContent)), gez = new Set();
    for (let i = 0; i < 20 && await satir() !== hepsi[0]; i++) await bas('yuk');
    for (let i = 0; i < hepsi.length + 3; i++) { gez.add(await satir()); if (gez.has(hepsi[hepsi.length - 1])) break; await bas('asa'); }
    const kalan = hepsi.filter((x) => !gez.has(x)); h(!kalan.length, ad + (kalan.length ? 'kolla ulaşılamayan satırlar: ' + kalan.join(', ') : hepsi.length + ' satırın hepsine kolla inildi'));
    const sonKenar = await kenar(); h(ilkKenar[0] && ilkKenar[1] && !sonKenar[0] && !sonKenar[1], ad + 'devamı var kenarı başta görünüyor, sonda kalkıyor'); await foto('ayarlar-son-' + w);
    if (kalan.length) continue;
    await bas('asa'); h(await s.evaluate(() => { const o = document.querySelector('.kol-odak'); return !!o && o.dataset.go === 'menu'; }), ad + 'son satırın altında Ana Menü'); await bas('yuk'); h(await satir() === hepsi[hepsi.length - 1], ad + 'yukarı basınca son satıra dönüldü');
    await bas('a'); h(await s.evaluate(() => document.getElementById('ovAsk').classList.contains('on')), ad + 'A ile Verilerimi sil soruldu');
    const dis = [], kay = () => s.evaluate(() => document.getElementById('ayarKutu').scrollTop), k0 = await kay(); for (const t of ['yuk', 'yuk', 'yuk', 'asa', 'asa', 'asa', 'sol', 'sag']) { await bas(t); if (!(await s.evaluate(() => !!document.querySelector('#ovAsk .kol-odak')))) dis.push(await odak()); if (await kay() !== k0) dis.push(t + ': arkadaki liste kaydı'); }   // kaçan odak bir karede geri döner, izi kaymış listedir
    h(!dis.length, ad + 'soru açıkken odak arkadaki satırlara kaçmadı ' + dis.join(', ')); await bas('b');
  }
  h(!sh.length, 'sayfa hatası yok ' + sh.slice(0, 3).join(' | ')); await b.close(); console.log('oyun-kolu-deneme hata=' + hata); process.exit(hata ? 1 : 0);
})().catch((e) => { console.log('HATA   ' + e.message); process.exit(1); });
