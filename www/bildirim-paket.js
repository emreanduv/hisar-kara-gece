// Hisar: Kara Gece: surlardan haberler (G109; çekirdek bildirim-ortak.js)
BildirimOrtak.kur({
  urun: 'hisar',
  dil: () => (window.DIL && DIL.kod) || 'tr',
  mesajlar: {
    tr: [
      ['Surlardan haber', 'Gözcüler ufukta meşaleler gördü. Gece çökmeden kuleler hazır olmalı.'],
      ['Divan toplandı', 'Komutanın planı bekleniyor. Bu gece hangi kapı tutulacak?'],
      ['Ordugâhta çekiç sesi', 'Ustalar yeni mancınığı kurdu. Geliştirmeler seni bekliyor.'],
      ['Ay karardı', 'Kara gece yaklaşıyor. Okçular burçlarda, nöbet sende.'],
      ['Hendek kazıldı', 'Askerler sabaha kadar çalıştı. Sur önü artık daha güvenli.'],
      ['Kervan geldi', 'Hisar’a akçe ve erzak ulaştı. Yeni kuleler kurulabilir.'],
      ['Uzaktan davul sesi', 'Düşman kolu ovaya indi. Hisar komutanını çağırıyor.']
    ],
    en: [
      ['News from the walls', 'Lookouts saw torches on the horizon. The towers must be ready before nightfall.'],
      ['The council has met', 'They await the commander’s plan. Which gate will hold tonight?'],
      ['Hammers in the camp', 'The engineers have built a new catapult. Upgrades are waiting.'],
      ['The moon went dark', 'The dark night is coming. Archers are on the towers; the watch is yours.'],
      ['The moat is dug', 'The soldiers worked until dawn. The walls are safer now.'],
      ['A caravan arrived', 'Coin and supplies reached the fortress. New towers can be built.'],
      ['Distant drums', 'An enemy column has come down to the plain. The fortress calls its commander.']
    ]
  },
  kayitAnahtari: /^hisar_/,
  renk: { zemin: '#14121c', yazi: '#f0e8d8', vurgu: '#e0a64a' }
});
if (window.Vitrin) /* Vitrin (P06): Diğer oyunlarımız */ Vitrin.kur({ urun: 'hisar', dil: () => (window.DIL && DIL.kod) || 'tr', menuDugmesi: '#bShare', renk: { zemin: '#14121c', yazi: '#f0e8d8', vurgu: '#e0a64a' } });
if (window.TamSurum) /* Tam Sürüm (G70); Ayarlar satırları oyunun kendi renderSettings'inde */ TamSurum.kur({ urun: 'com.anduv.hisar.tamsurum', anahtar: 'hisar-tam', dil: () => (window.DIL && DIL.kod) || 'tr', menuDugmesi: '#bShare', goc: () => { try { return (JSON.parse(localStorage.getItem('hisar_kara_gece_v1') || '{}').unlocked || 1) > 100; } catch (e) { return false; } }, renk: { zemin: '#14121c', yazi: '#f0e8d8', vurgu: '#e0a64a' } });
