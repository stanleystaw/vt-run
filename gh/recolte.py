import asyncio, aiohttp, os, time
BASE = "https://vanstech.space"
PAUSE = 62
MAX = 15
SESSIONS = 200

def charger():
    jetons = []
    for ligne in open("tokens.txt").read().strip().splitlines():
        m = ligne.strip().split("\t")
        if len(m) >= 2:
            jetons.append(m[1])
    return jetons

async def recolte(session, jeton, bilan, verrou):
    gagnes = 0
    for i in range(MAX):
        for essai in range(3):
            try:
                async with session.post(BASE + "/auth/reward-coins", timeout=aiohttp.ClientTimeout(total=30)) as r:
                    if r.status in (200, 201):
                        d = await r.json()
                        gagnes += d.get("coins", 100)
                        break
                    if r.status == 403:
                        async with verrou:
                            bilan["plafond"] += 1
                            bilan["coins"] += gagnes
                        return
                    if r.status == 429:
                        await asyncio.sleep(20)
                        continue
                    break
            except Exception:
                await asyncio.sleep(3)
        if i < MAX - 1:
            await asyncio.sleep(PAUSE)
    async with verrou:
        bilan["complets"] += 1
        bilan["coins"] += gagnes

async def principal():
    jetons = charger()
    print(f"{len(jetons)} comptes", flush=True)
    bilan = {"complets": 0, "plafond": 0, "coins": 0}
    verrou = asyncio.Lock()
    sem = asyncio.Semaphore(SESSIONS)
    t0 = time.time()
    async def limite(j):
        async with sem:
            async with aiohttp.ClientSession(headers={"Authorization": "Bearer " + j}) as s:
                await recolte(s, j, bilan, verrou)
    await asyncio.gather(*[limite(j) for j in jetons], return_exceptions=True)
    print(f"### {bilan['coins']} coins · {bilan['complets']} complets · {bilan['plafond']} deja au plafond · {round((time.time()-t0)/60)} min", flush=True)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"coins={bilan['coins']}\n")

asyncio.run(principal())
