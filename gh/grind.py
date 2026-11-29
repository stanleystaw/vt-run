import asyncio, json, sys, time
import aiohttp

BASE = "https://vanstech.space"
DUREE = int(sys.argv[1]) * 60 if len(sys.argv) > 1 else 330 * 60
FRACTION = 0.02
MISE_MAX = 10000
GARDE = 20

def log(m):
    print(time.strftime("%H:%M:%S") + " " + m, flush=True)

def charger():
    out = []
    for ligne in open("grinders.txt").read().strip().splitlines():
        p = ligne.split("\t")
        if len(p) >= 2:
            out.append((p[0], p[1]))
    return out

async def appel(s, m, chemin, corps=None):
    for _ in range(3):
        try:
            async with s.request(m, BASE + chemin, json=corps, timeout=aiohttp.ClientTimeout(total=25)) as r:
                t = await r.text()
                if r.status == 429:
                    await asyncio.sleep(8)
                    continue
                return r.status, (json.loads(t) if t.strip() and t.strip()[0] in "[{" else None)
        except Exception:
            await asyncio.sleep(2)
    return 0, None

async def debloquer(s):
    st, g = await appel(s, "GET", "/games/mines/active")
    if st == 200 and g and isinstance(g, dict) and g.get("id"):
        await appel(s, "POST", "/games/mines/reveal", {"gameId": g["id"], "tileIndex": 0})
        await appel(s, "POST", "/games/mines/cashout", {"gameId": g["id"]})

async def compte(tag, jeton, bilan, verrou, fin):
    async with aiohttp.ClientSession(headers={"Authorization": "Bearer " + jeton}) as s:
        st, p = await appel(s, "GET", "/auth/profile")
        if st != 200 or not p:
            log("! " + tag + " profil illisible")
            return
        mise = max(100, min(MISE_MAX, int(p["vansCoins"] * FRACTION)))
        depart = p["vansCoins"]
        log("> " + tag + " depart " + str(depart) + " coins · mise " + str(mise) + " · niveau " + str(p["level"]))
        jeux = 0
        while time.time() < fin:
            for _ in range(200):
                st, g = await appel(s, "POST", "/games/mines/start", {"betAmount": mise, "minesCount": 3})
                if st != 201:
                    await debloquer(s)
                    continue
                gid = g["id"]
                st, rv = await appel(s, "POST", "/games/mines/reveal", {"gameId": gid, "tileIndex": 0})
                if st == 201 and rv and not rv.get("isMine"):
                    await appel(s, "POST", "/games/mines/cashout", {"gameId": gid})
                jeux += 1
            st, p = await appel(s, "GET", "/auth/profile")
            if st != 200 or not p:
                continue
            mise = max(100, min(MISE_MAX, int(p["vansCoins"] * FRACTION)))
            ecart = p["vansCoins"] - depart
            log("< " + tag + " " + str(p["vansCoins"]) + " coins (" + str(ecart) + ") · " + str(jeux) + " parties · mise " + str(mise))
            if p["vansCoins"] < mise * GARDE:
                log("! " + tag + " arret de securite")
                break
        async with verrou:
            bilan[tag] = jeux

async def principal():
    comptes = charger()
    log(str(len(comptes)) + " grinders · budget " + str(DUREE // 60) + " min")
    bilan = {}
    verrou = asyncio.Lock()
    fin = time.time() + DUREE
    await asyncio.gather(*[compte(t, j, bilan, verrou, fin) for t, j in comptes])
    log("### fin " + json.dumps(bilan))

asyncio.run(principal())
