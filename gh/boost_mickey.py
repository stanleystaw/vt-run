import json, sys, time
import requests
BASE = "https://vanstech.space"
CIBLE = 100
DUREE = int(sys.argv[1]) * 60 if len(sys.argv) > 1 else 330 * 60
MISE = int(sys.argv[2]) if len(sys.argv) > 2 else 10000
PLANCHER = int(sys.argv[3]) if len(sys.argv) > 3 else 1900000
JETON = open("mickey_token.txt").read().strip()
H = {"Authorization": "Bearer " + JETON, "Content-Type": "application/json"}
S = requests.Session()
S.headers.update(H)

def log(m):
    print(time.strftime("%H:%M:%S") + " " + m, flush=True)

def profil():
    for _ in range(4):
        try:
            r = S.get(BASE + "/auth/profile", timeout=25)
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
        time.sleep(2)
    return None

def debloquer():
    try:
        a = S.get(BASE + "/games/mines/active", timeout=20)
        if a.status_code == 200 and a.text.strip():
            g = json.loads(a.text)
            if g and g.get("id"):
                S.post(BASE + "/games/mines/reveal", json={"gameId": g["id"], "tileIndex": 0}, timeout=20)
                S.post(BASE + "/games/mines/cashout", json={"gameId": g["id"]}, timeout=20)
    except Exception:
        pass

def partie(mise):
    try:
        r = S.post(BASE + "/games/mines/start", json={"betAmount": mise, "minesCount": 3}, timeout=25)
        if r.status_code != 201:
            debloquer()
            return 0
        gid = r.json()["id"]
        S.post(BASE + "/games/mines/reveal", json={"gameId": gid, "tileIndex": 0}, timeout=25)
        c = S.post(BASE + "/games/mines/cashout", json={"gameId": gid}, timeout=25)
        return 15 if c.status_code in (200, 201) else 0
    except Exception:
        debloquer()
        return 0

p = profil()
if not p:
    log("impossible de lire le profil")
    sys.exit(1)
log("depart niveau " + str(p["level"]) + " · " + str(p["xp"]) + " XP · " + str(p["vansCoins"]) + " coins")
if p["level"] >= CIBLE:
    log("deja au niveau " + str(CIBLE))
    sys.exit(0)
t0 = time.time()
xp0 = p["xp"]
jeux = 0
mise = MISE if p["vansCoins"] >= PLANCHER else 10
log("mise active " + str(mise) + " · plancher " + str(PLANCHER))
while time.time() - t0 < DUREE:
    for _ in range(100):
        partie(mise)
        jeux += 1
    q = profil()
    if not q:
        continue
    ecoule = (time.time() - t0) / 60
    log("niveau " + str(q["level"]) + " · " + str(q["xp"]) + " XP · " + str(jeux) + " parties · "
        + str(round((q["xp"] - xp0) / max(ecoule, 0.1))) + " XP/min · " + str(q["vansCoins"]) + " coins · "
        + str(round(ecoule)) + " min · mise " + str(mise))
    mise = MISE if q["vansCoins"] >= PLANCHER else 10
    if q["level"] >= CIBLE:
        log("### OBJECTIF ATTEINT niveau " + str(q["level"]))
        break
q = profil()
log("### fin · niveau " + str(q["level"]) + " · " + str(q["xp"]) + " XP · " + str(jeux) + " parties · "
    + str(round((q["xp"] - xp0) / max((time.time() - t0) / 60, 0.1))) + " XP/min")
