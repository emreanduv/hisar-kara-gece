#!/usr/bin/env python3
"""VR panelleri çizilmiş sahnede görünüyor mu, ışın görünene değiyor mu. Düz panele değil, kameradan çizilen görüntüye bakar.
Üç görünüm (Harp Masası, Sur Başı, Oda) × beş panel (harita, Ordugâh, sonuç, mola, savaş çubuğu) × sekiz baş konumu (otururken, ayakta, yana ve öne eğik).
Nasıl: aynı kameradan sahne iki kez çizilir, biri yalnız panelle; panelin dolu noktalarında (yumuşak kenar hariç) iki görüntü aynıysa panel örtülmemiştir.
Sonra elin durduğu yerden her düğmenin ortasına ışın atılır: ilk değen o düğme olmalı.
Kullanım: python3 araclar/testler/vr-gorunurluk.py   (KARE=klasör görüntü bırakır). Örtülen ya da ıskalanan varsa çıkış 1."""
import base64, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kontrast as K
OLC = """(ad) => { const V = HISAR_VR, T = V.THREE, P = V[ad], r = V.renderer, W = 960, H = 720, hedef = new T.WebGLRenderTarget(W, H), kam = new T.PerspectiveCamera(80, W / H, .01, 50), bas = V.camera.getWorldPosition(new T.Vector3());
  V.scene.updateMatrixWorld(true); const orta = P.m.getWorldPosition(new T.Vector3()), on = orta.clone().sub(bas).setY(0).normalize(), sag = new T.Vector3(-on.z, 0, on.x), dolu = P.c.getContext('2d').getImageData(0, 0, P.w, P.h).data, g = P.m.geometry.parameters;
  const dunya = (px, py) => P.m.localToWorld(new T.Vector3((px / P.w - .5) * g.width, (.5 - py / P.h) * g.height, 0));
  const ciz = () => { const b = new Uint8Array(W * H * 4); r.setRenderTarget(hedef); r.clear(); r.render(V.scene, kam); r.readRenderTargetPixels(hedef, 0, 0, W, H, b); r.setRenderTarget(null); return b };
  const gizle = (f) => { const l = []; V.scene.traverse(o => { if (o !== P.m && (o.isMesh || o.isPoints || o.isLine || o.isSprite) && o.visible) { l.push(o); o.layers.disableAll() } }); const s = f(); l.forEach(o => o.layers.enable(0)); return s };
  // dış çizginin üstündeki nokta ekranda arkasıyla karışır (çizim kareye yuvarlanır): çizgiden 12 birim içeride ölçülür
  const kenar = (x, y) => [[0, 0], [-12, 0], [12, 0], [0, -12], [0, 12]].some(([a, b]) => x + a < 0 || y + b < 0 || x + a >= P.w || y + b >= P.h || dolu[((y + b) * P.w + x + a) * 4 + 3] < 255);
  const sonuc = [], kare = {};
  for (const [bad, y, x, z] of [['orta', 0, 0, 0], ['alçak', -.15, 0, 0], ['ayakta', .2, 0, 0], ['solda', 0, -.2, 0], ['sağda', 0, .2, 0], ['öne eğik', -.08, 0, .1], ['geride', 0, 0, -.15], ['sol üst', .12, -.15, 0]]) {
    kam.position.copy(bas).addScaledVector(sag, x).addScaledVector(on, z); kam.position.y += y; kam.lookAt(orta); kam.updateMatrixWorld(true);
    const a = ciz(), b = gizle(ciz); let n = 0, dis = 0; const ortulen = [];
    for (let py = 6; py < P.h; py += 10) for (let px = 6; px < P.w; px += 10) { if (kenar(px, py)) continue; const p = dunya(px, py).project(kam), X = Math.round((p.x + 1) / 2 * W), Y = Math.round((p.y + 1) / 2 * H); if (X < 0 || Y < 0 || X >= W || Y >= H || p.z > 1) { dis++; continue }
      n++; const i = (Y * W + X) * 4; if (Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]) > 24) ortulen.push([px, py]) }
    const dugme = P.btns.filter(q => ortulen.some(([px, py]) => px >= q.x && px <= q.x + q.w && py >= q.y && py <= q.y + q.h)).map(q => q.id);
    const el = new T.Object3D(), iska = []; el.position.copy(kam.position).addScaledVector(sag, .18).addScaledVector(on, .12); el.position.y -= .3;
    for (const q of P.btns) { const c = dunya(q.x + q.w / 2, q.y + q.h / 2); el.up.set(0, 1, 0); el.lookAt(el.position.clone().multiplyScalar(2).sub(c)); el.updateMatrixWorld(true); const h = V.castFrom(el), px = h && h.uv && h.uv.x * P.w, py = h && h.uv && (1 - h.uv.y) * P.h; if (!h || h.object !== P.m || px < q.x || px > q.x + q.w || py < q.y || py > q.y + q.h) iska.push(q.id) }
    sonuc.push({ bas: bad, n, dis, ortulen: ortulen.length, dugme, iska, yer: ortulen.slice(0, 4).join(' ') }); if (bad === 'orta') { const c = document.createElement('canvas'); c.width = W; c.height = H; const x = c.getContext('2d'), im = x.createImageData(W, H); for (let s = 0; s < H; s++) im.data.set(a.subarray((H - 1 - s) * W * 4, (H - s) * W * 4), s * W * 4); for (let i = 3; i < im.data.length; i += 4) im.data[i] = 255; x.putImageData(im, 0, 0); kare.v = c.toDataURL() } }
  hedef.dispose(); return [sonuc, kare.v] }"""
PANEL = {"harita": ("mapPanel", "HISAR_VR.openMap(9); HISAR_VR.drawMap()"), "Ordugâh": ("mapPanel", "HISAR_VR.mapPanel.btns.find(b => b.id === 'tabcamp').fn(); HISAR_VR.drawMap()"),
         "savaş çubuğu": ("hudPanel", "HISAR_VR.startVrLevel(9); HISAR_VR.drawHud(true)"), "mola": ("pausePanel", "HISAR_VR.startVrLevel(9); HISAR_VR.setVrPause(true)"),
         "sonuç": ("resPanel", "HISAR_VR.startVrLevel(9); (" + K.SONUC % ("true", "false", "false", 3, "false", "null", 9, 9) + ")()")}

if __name__ == "__main__":
    K.sunucu(); o = K.Olcum("tr", (1280, 800)); sorun = 0; olculen = 0
    with K.sync_playwright() as p:
        b = K.tarayici(p); ctx, pg, js = K.sayfa(o, b, sorgu="?masa=vr&b=75"); pg.wait_for_function("window.HISAR_VR && HISAR_VR.mapPanel", timeout=120000, polling=100)
        js("S.unlocked = 75; S.gold = 99999; HISAR_VR.renderer.setAnimationLoop(null)")
        for g in ("harp", "sur", "oda"):
            for _ in range(3):
                if pg.evaluate("HISAR_VR.view") != g: js("HISAR_VR.cycleView()")
            js("HISAR_VR.placeBoard()")
            for ad, (panel, ac) in PANEL.items():
                if ad in ("savaş çubuğu", "mola", "sonuç"): js("if (HISAR_VR.mapOpen) { HISAR_VR.openMap(9); HISAR_VR.mapPanel.btns.find(b => /^Sefere/.test(b.id)).fn() }")
                js(ac); pg.wait_for_timeout(150)
                if not pg.evaluate(f"HISAR_VR.{panel}.m.visible"): print(f"   {g}, {ad}: PANEL AÇILMADI"); sorun += 1; continue
                l, kare = pg.evaluate(OLC, panel)
                if os.environ.get("KARE"): open(os.path.join(os.environ["KARE"], f"vr3b-{g}-{ad.replace(' ', '-')}.png"), "wb").write(base64.b64decode(kare.split(",")[1]))
                for x in l:
                    olculen += x["n"]
                    if x["ortulen"] or x["iska"] or x["n"] < 200 or x["dis"] > x["n"] * .1: sorun += 1; print(f"   {g}, {ad}, baş {x['bas']}: {x['n']} noktadan {x['ortulen']} örtülü, {x['dis']} görüş dışında; örtülen düğmeler {x['dugme']}; ışının ıskaladığı {x['iska']}; yer {x['yer']}")
        ctx.close(); b.close()
    for e, x in o.sorun: sorun += 1; print("  ", e, x["yazi"])
    print(f"vr görünürlük: {olculen} nokta ölçüldü,", "hepsi görünüyor ve ışın hepsine değiyor" if not sorun else f"{sorun} bulgu"); sys.exit(1 if sorun or olculen < 100000 else 0)
