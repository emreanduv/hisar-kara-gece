# Hisar: Kara Gece — Oyun Tasarım Belgesi (GDD)

**Version:** 1.0 · **Updated:** 2026-12-06 · [Features](#feature-index) · [Decisions](#decisions) · [Change log](#change-log)

Tek sayfa: oyun bütün olarak. Kurallar önce evrendedir (emreanduv/emreanduv-tamga-yolu `evren/`), bu belge oyuna özgü olanı tutar. Sayılar koddadır; burada yalnız özet.

## Summary
Kara Gece çöktü; Kara Kule'den inen Anadolu efsanesi yaratıklarına karşı oyuncu birliklerini sırayla sahaya sürer, Alp Er'i yönetir ve cepheyi ileri taşır. Her 10 bölümde bir dev savaşı, sonunda Erlik Han.

| | |
|---|---|
| Genre and camera | Yandan görünümlü kale savunması (tower defense) |
| Audience | Her yaş, gündelik oyuncu; Türkçe + İngilizce |
| Platforms and input | iOS, Android, (Steam, Quest uygun olanlarda) · Dokunmatik; WASD/oklar |
| Session | Bölüm 1–3 dk; 1923 bölüm + Sonsuz Dalga |
| Engine | Web (tuval) + Capacitor, VR; ayrıca `unity/` ve `unreal/` iskeleti (G115) |
| Scope | Yayında / yayına hazırlanıyor; 1,99 $ (ücretsiz indirme + oyun içinde Tam Sürüm) |
| References | Yandan kale savunması oyunları |

## Pillars
1. **Erzak kararı.** Ne zaman hangi birlik: kaynak yönetimi oyunun kalbi.
2. **Kahraman sahada.** Alp Er oyuncunun elinde, ganimeti o toplar.
3. **Efsane yaratık, saygılı anlatım.** Halk inancından yaratıklar; uydurma inanç yok.

## Core loop
```
düşmanı gör → 6 birlik + 2 güç seç → savun ve ilerle → ganimet → Ordugâh geliştirmesi
```

## Feature index

| Feature | Status | Scope | Summary | Docs |
|---|---|---|---|---|
| 12 birlik | implemented | MVP | Sekban'dan Kızıl Bahadır'a | — |
| 6 güç | implemented | MVP | Ateş Yağmuru, Kurt Akını… | — |
| Ordugâh | implemented | MVP | Kalıcı geliştirmeler | — |
| Bölüm kuralları | implemented | MVP | Sisli Gece, Kıtlık, Kızıl Ay… | — |
| Sonsuz Dalga | implemented | MVP | Rekor modu | — |
| Dil sorusu ve rehber | implemented | MVP | İlk açılışta dil; ilk karşılaşmada ipucu kartı; Nasıl Oynanır (Standart 1-2, 9) | — |
| Puan, paylaş, bize yaz, verilerimi sil | implemented | MVP | Test geri bildirim standardı (Standart 3-6) | — |
| Ses koruyucu, ekran uyanık, kayıt eşitleme, bildirim | implemented | MVP | Ortak çekirdek dosyalar (G75, G84, G90, G109) | — |
| Oyun hissi (his.js) | idea | later | Yumuşak sarsıntı, vuruş duraklaması (G117) | — |

## Decisions

| ID | Date | Decision | Alternatives considered | Why | Affects |
|---|---|---|---|---|---|
| D-001 | 2026-12-06 | Fiyat: ücretsiz indirme + ilk bölüm sonunda oyun içinde tek seferlik Tam Sürüm 1,99 $ | Peşin ücret; reklam | Önce dene, sonra al; reklamsız kalır (Emre, 17 ve 30 Kas 2026) | Tam Sürüm, mağaza |
| D-002 | 2026-12-06 | Mr. Anduv! evreninde yaşar: Türk / Türk-İslam kaynağı, ortak karakterler, 1923 ve imza | Bağımsız tema | Her ürün ötekinin kapısı (EVREN.md) | İçerik, metin, çizim |
| D-003 | 2026-12-06 | Önce evren ve kurallarımız, sonra yardımcılar (ChatGPT, Gemini, gamedev tarifleri) | — | HUKUK.md 15. madde | Bütün işler |

## Open questions
- **Risks:** Test geri bildirimi gelince bu belgede ilgili satır güncellenir.

## Change log
**1.0 (2026-12-06):** ilk tek sayfalık belge, mağaza metni ve koddan (gamedev game-docs, G118).
