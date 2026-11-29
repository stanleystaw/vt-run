import asyncio, json, sys, time
import aiohttp

BASE = "https://vanstech.space"
CIBLE = int(sys.argv[1]) if len(sys.argv) > 1 else 118000
DUREE = int(sys.argv[2]) * 60 if len(sys.argv) > 2 else 300 * 60
MISE = 10

def log(m):
    print(time.strftime("%H:%M:%S") + " " + m, flush=True)

async def appel(s, m, chemin, corps=None):
    for _ in range(3):
        try:
            async with s.request(m, BASE + chemin, json=corps, timeout=aiohttp.ClientTimeout(total=25)) as r:
                t = await r.text()
                if r.status == 429:
                    await asyncio.sleep(6)
                    continue
                return r.status, (json.loads(t) if t.strip() and t.strip()[0] in "[{" else None)
        except Exception:
            await asyncio.sleep(2)
    return 0, None

async def debloquer(s):
    st, g = await appel(s, "GET", "/games/mines/active")
    if st == 200 and isinstance(g, dict) and g.get("id"):
        await appel(s, "POST", "/games/mines/reveal", {"gameId": g["id"], "tileIndex": 0})
        await appel(s, "POST", "/games/mines/cashout", {"gameId": g["id"]})

async def compte(tag, jeton, fin):
    async with aiohttp.ClientSession(headers={"Authorization": "Bearer " + jeton}) as s:
        st, p = await appel(s, "GET", "/auth/profile")
        if st != 200 or not p:
            log("! " + tag + " illisible")
            return
        log("> " + tag + " depart niveau " + str(p["level"]) + " · " + str(p["xp"]) + " XP · " + str(p["vansCoins"]) + " coins")
        jeux = 0
        while time.time() < fin and p["xp"] < CIBLE:
            for _ in range(200):
                st, g = await appel(s, "POST", "/games/mines/start", {"betAmount": MISE, "minesCount": 3})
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
                return
            log("< " + tag + " niveau " + str(p["level"]) + " · " + str(p["xp"]) + " XP · " + str(jeux) + " parties · " + str(p["vansCoins"]) + " coins")
        log("### " + tag + " termine niveau " + str(p["level"]) + " · " + str(p["xp"]) + " XP")

async def principal():
    comptes = []
    for ligne in open("park_xp.txt").read().strip().splitlines():
        m = ligne.split("\t")
        if len(m) >= 2:
            comptes.append((m[0], m[1]))
    log(str(len(comptes)) + " comptes · cible " + str(CIBLE) + " XP")
    fin = time.time() + DUREE
    await asyncio.gather(*[compte(t, j, fin) for t, j in comptes])

asyncio.run(principal())
