# İngilizce mağaza ham kareleri (store/tanitim/ham-en). Çalıştır: python3 araclar/tanitim-en.py
import asyncio, json, pathlib, subprocess, time
from playwright.async_api import async_playwright
R = pathlib.Path(__file__).resolve().parent.parent
KAYIT = {"gold":740,"unlocked":25,"stars":[3,3,2,3,3,2,3,3,2,3,3,3,2,3,2,3,3,2,2,3,2,2,2,1],"up":{"erzak":2,"sur":1,"guc":3,"alp":2,"ates":0,"surok":0,"mancinik":0,"hendek":0,"silah":0},"read":["m0"]}
async def main():
    (R/'store/tanitim/ham-en').mkdir(parents=True, exist_ok=True)
    srv = subprocess.Popen(['python3','-m','http.server','8793','--bind','127.0.0.1'], cwd=R/'www', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def oyun(w,h,dsf,kur,out):
            pg = await b.new_page(viewport={'width':w,'height':h}, device_scale_factor=dsf)
            await pg.add_init_script("localStorage.setItem('mranduv.dil','en');localStorage.setItem('hisar_kara_gece_v1',%s);localStorage.setItem('hisar_rehber_v1',JSON.stringify({gor:{},kapali:true}));localStorage.setItem('hisar_puan_v1','{\"n\":9}')" % json.dumps(json.dumps(KAYIT)))
            await pg.goto('http://127.0.0.1:8793/index.html'); await pg.wait_for_timeout(700)
            await pg.evaluate('()=>{S.sound=false;}')
            await kur(pg); await pg.wait_for_timeout(500)
            await pg.screenshot(path=str(R/out)); await pg.close()
        async def savas(pg, guc=False):
            await pg.evaluate('''()=>{startLevel(24);B.food=9999;}''')
            await pg.wait_for_timeout(300)
            for k in range(22):
                await pg.evaluate('''(k)=>{B.food=9999;const u=document.querySelectorAll('.ubtn');if(u.length)u[k%u.length].click();for(let i=0;i<55;i++)step(1/30);}''', k)
            if guc:
                await pg.evaluate('''()=>{B.mana=999;power(0);for(let i=0;i<10;i++)step(1/30);B.mana=50;}''')
            await pg.evaluate('()=>{B.food=43;B.hero.hp=B.hero.max||B.hero.hp;B.hero.dead=0;for(let i=0;i<20;i++)step(1/30);}')
        async def s1(pg): await savas(pg)
        async def s2(pg): await savas(pg, True)
        async def s3(pg): await pg.evaluate("()=>show('levels')")
        async def s4(pg): await pg.evaluate("()=>show('camp')")
        async def s5(pg): await pg.evaluate("()=>show('menu')")
        sahneler=[('01-savas',s1),('02-ates-yagmuru',s2),('03-harita',s3),('04-ordugah',s4),('05-gelen-kutusu',s5)]
        for ad,kur in sahneler:
            await oyun(1280,720,1.5,kur,f'store/tanitim/ham-en/android-{ad}.png')
            await oyun(1398,645,2,kur,f'store/tanitim/ham-en/iphone-{ad}.png')
            await oyun(1311,603,2,kur,f'store/tanitim/ham-en/iphone63-{ad}.png')
            await oyun(1366,1024,2,kur,f'store/tanitim/ham-en/ipad-{ad}.png')
        await b.close()
    srv.terminate()
asyncio.run(main())
