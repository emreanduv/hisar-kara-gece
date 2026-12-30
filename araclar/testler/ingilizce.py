#!/usr/bin/env python3
"""İngilizce denetimi: oyun İngilizcede baştan sona gezilir, ekranda Türkçe kalan yazı çıkış 1 verir.
Gezinti kontrast.py'nindir (aynı ekranlar, aynı seçicilerle; açılmayan ekran burada da çıkış 1). Üç kaynak okunur:
- görünen sayfa yazıları ve savaş sahnesi ile VR panellerine çizilen yazılar (Türkçe ve İngilizce koşu karşılaştırılır),
- ekranda rastlanamayacak kadar çok olan veri: 1923 bölümün adı ve açıklaması, düşman, birlik, güç, rütbe, mektup ve ipuçları; paylaşma metni ve e-posta.
Bir İngilizce yazıda ORTAK dışında Türkçe harfli bir sözcük ya da Türkçe ekranlarda geçip sözlüğün İngilizce karşılıklarında geçmeyen bir sözcük kalmışsa bulgudur.
Sözlüğün kendi karşılıkları da aynı süzgeçten geçer. Aynı Türkçe sözcüğün iki anlama geldiği düğmeler IKI_ANLAM'da tek tek sınanır.
Kullanım: python3 araclar/testler/ingilizce.py"""
import os, re, sys, threading
from concurrent.futures import ThreadPoolExecutor
from functools import partial
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kontrast as K

HARF = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşüÂâÎîÛû]+")
kucuk = lambda s: s.replace("I", "ı").replace("İ", "i").lower()
YAZI = """(kok) => { const l = [], g = e => e.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }), w = document.createTreeWalker(kok ? document.querySelector(kok) : document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const e = w.currentNode.parentElement, t = w.currentNode.textContent.replace(/\\s+/g, ' ').trim(); if (t && !/^(SCRIPT|STYLE|TITLE)$/i.test(e.tagName) && g(e)) l.push(t) }
  return l }"""


class Okuyan(K.Olcum):
    def __init__(self, *a): super().__init__(*a); self.yazilar = {}
    def ekle(self, ekran, l):
        for y in l: self.yazilar.setdefault(y, ekran)
    def olc(self, pg, ekran, en_az, sart, kok=None):
        pg.wait_for_timeout(60)
        if not pg.locator(sart).first.is_visible(): self.bulgu(ekran, "EKRAN AÇILMADI", zemin=sart); return
        self.kare(pg, ekran); self.ekle(ekran, pg.evaluate(YAZI, kok))
    def tuval(self, pg, ekran, is_=""): self.ekle(ekran, pg.evaluate(f"() => __yazilar({is_})"))


# Özgün kalan adlar: evrenin kişileri ve yaratıkları, öbür oyunlarımızın adları (Oyunlarımız penceresi), dil sorusunun iki dilli yazısı
ORTAK = set("""alp er akıncı akıncıları akçe albastı albastıs bahadır tepegöz hisar erlik süphan ozan sekban deli silahtar yelbegen evren karabasan karakoncolos hortlak gulyabani kara gece
  mr anduv malazgirt kaptan mecit dönen sofra yel kanadı yaşam rehberi yokuş yolu kurt tamga nutuk salonu keloğlan hacivat tulpar bitig mehter kurgan yurt türkçe english dil language""".split())
IKI_ANLAM = [("Ayarlar: Nasıl Oynanır düğmesi", "show('settings')", "[...document.querySelectorAll('#ayarT tr')].find(r => /How to Play/.test(r.textContent)).querySelector('.btn').textContent", "Open"),
             ("Ayarlar: Müzik düğmesi", "show('settings')", "[...document.querySelectorAll('#ayarT tr')].find(r => /^Music/.test(r.textContent)).querySelector('.btn').textContent", "On"),
             ("Ordugâh: son seviye", "show('camp')", "document.querySelector('#ut .btn.dis').textContent", "Maxed"),
             ("VR savaş çubuğu: Mancınık güç kartı", "", "DIL.t('Mancınık')", "Catapult")]
VERI = """() => { const l = new Set(), ekle = (x) => { for (const y of String(x || '').split(/<[^>]+>/)) if (/[A-Za-zÇĞİÖŞÜçğıöşü]{2}/.test(y)) l.add(y.trim()) };
  for (const L of LEVELS) { ekle(L.ad); ekle(L.brief) }
  for (const o of [REGIONS, Object.values(MODS), Object.values(FOES), UNITS, POWERS, UPS, RANKS, SILAH]) for (const x of o) { ekle(x.ad); ekle(x.d); ekle(x.desc); ekle(x.who); (x.lines || []).forEach(ekle) }
  for (const x of [...Object.values(FOES), ...UNITS]) if (x.boss || x.unique) ekle(x.ad.toLocaleUpperCase('tr') + (x.boss ? ' GELİYOR!' : ''));
  Object.values(UNIT_D).forEach(ekle); for (const x of IPUCU) { ekle(x[1]); ekle(x[2]) }
  for (const n of [1, 2, 6, 51, 75, 101, 300, 700, 1100, 1500, 1923]) { S.unlocked = n; S.gold = 500; S.finished = n > 1900; for (const m of messages()) { ekle(m.from); ekle(m.subj); ekle(m.body) } }
  return [...l].map(DIL.t) }"""
PAYLAS = """async () => { const l = []; Object.defineProperty(navigator, 'share', { configurable: true, value: async (x) => { l.push(x.text) } }); await paylas();
  startLevel(9); B.pBase.hp = B.pBase.max; endGame(true); __kare(80); await new Promise(r => setTimeout(r, 100)); [...document.querySelectorAll('#resActs .btn')].find(b => /Share/.test(b.textContent)).click(); await new Promise(r => setTimeout(r, 50)); l.push(ilerleme()); return l }"""


def kos(dil):
    o = Okuyan(dil, (844, 390)); o.deger = []
    with K.sync_playwright() as p:
        b = K.tarayici(p); K.menuler(o, b); K.savas_sayfasi(o, b); K.savas_sahnesi(o, b, "dusuk"); K.masa(o, b)
        if dil == "en":
            ctx, pg, js = K.sayfa(o, b)
            for ad, once, oku, beklenen in IKI_ANLAM:
                js(once); y = pg.evaluate(oku)
                if y != beklenen: o.bulgu(ad, y, zemin=f"beklenen: {beklenen}")
            o.ekle("paylaşma ve e-posta", pg.evaluate(PAYLAS)); o.ekle("veri", pg.evaluate(VERI)); o.deger = pg.evaluate("Object.values(DIL_EN)"); ctx.close()
        b.close()
    return o


if __name__ == "__main__":
    K.sunucu()
    with ThreadPoolExecutor(2) as h: tr, en = h.map(kos, ("tr", "en"))
    turkce = {kucuk(w) for y in tr.yazilar for w in HARF.findall(y)}; ingilizce = {w.lower() for y in en.deger for w in HARF.findall(y)}
    trharf = lambda w: re.search("[çğıöşüÇĞİÖŞÜâîû]", w)
    kalan = lambda y: [w for w in HARF.findall(y) if len(w) > 1 and kucuk(w) not in ORTAK and w.lower() not in ORTAK and (trharf(w) or (kucuk(w) in turkce or w.lower() in turkce) and w.lower() not in ingilizce)]
    sorun = [(e, x["yazi"], x["zemin"]) for e, x in tr.sorun + en.sorun]
    # Dil sorusunun imzası dil seçilmeden önce görünür; dil.js'in kendi yazısıdır. Dil adları ve mağaza adları iki dilde aynıdır.
    muaf = {"Bir Mr. Anduv! yapımıdır."}; ayni = {"app", "store", "spotify", "champion", "manager", "mranduvos", "mac", "ctrl", "cmd"}
    for y, e in list(en.yazilar.items()) + [(y, "sözlük") for y in en.deger]:
        k = [w for w in kalan(y) if w.lower() not in ayni]
        if k and not (e == "dil sorusu" and y in muaf): sorun.append((e, y, "Türkçe: " + ", ".join(k)))
    for e, y, z in sorun: print(f"   {e}: \"{y[:160]}\"  {z}")
    print(f"ingilizce: {len(en.yazilar)} ayrı yazı ve {len(en.deger)} sözlük kaydı okundu,", "Türkçe kalan yok" if not sorun else f"{len(sorun)} bulgu")
    sys.exit(1 if sorun or len(en.yazilar) < 2000 else 0)
