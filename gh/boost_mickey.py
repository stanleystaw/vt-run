import json, sys, time
import requests
BASE = "https://vanstech.space"
CIBLE = 100
DUREE = int(sys.argv[1]) * 60 if len(sys.argv) > 1 else 330 * 60
MISE = int(sys.argv[2]) if len(sys.argv) > 2 else 100
PLANCHER = int(sys.argv[3]) if len(sys.argv) > 3 else 3000
JETON = open("mickey_token.txt").read().strip()
S = requests.Session()
S.headers.update({"Authorization": "Bearer " + JETON, "Content-Type": "application/json"})
def log(m):
    print(time.strftime("%H:%M:%S") + " " + m, flush=True)
def profil():
    for _ in range(4):
        try:
            r = S.get(BASE + "/auth/profile", timeout=25)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 401:
                return None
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
    for essai in range(5):
        try:
            r = S.post(BASE + "/games/mines/start", json={"betAmount": mise, "minesCount": 3}, timeout=25)
        except Exception:
            time.sleep(1)
            continue
        if r.status_code == 201:
            break
        if r.status_code == 401:
            return -1
        if r.status_code == 400:
            try:
                msg = r.json().get("message", "")
            except Exception:
                msg = ""
            if "patienter" in str(msg).lower():
                time.sleep(0.35)
                continue
            debloquer()
            time.sleep(0.6)
            continue
        time.sleep(1)
    else:
        return 0
    try:
        gid = r.json()["id"]
        S.post(BASE + "/games/mines/reveal", json={"gameId": gid, "tileIndex": 0}, timeout=25)
        c = S.post(BASE + "/games/mines/cashout", json={"gameId": gid}, timeout=25)
        return 1 if c.status_code in (200, 201) else 0
    except Exception:
        return 0
p = profil()
if not p:
    log("profil illisible, jeton expire")
    sys.exit(1)
log("depart niveau " + str(p["level"]) + " · " + str(p["xp"]) + " XP · " + str(p["vansCoins"]) + " coins")
if p["level"] >= CIBLE:
    log("deja niveau " + str(CIBLE))
    sys.exit(0)
t0 = time.time()
xp0 = p["xp"]
jeux = 0
while time.time() - t0 < DUREE:
    mise = MISE if p["vansCoins"] >= PLANCHER else 0
    if mise == 0:
        log("solde sous le plancher, arret")
        break
    for _ in range(200):
        etat = partie(mise)
        if etat < 0:
            log("session invalide, arret")
            sys.exit(2)
        if etat:
            jeux += 1
        if time.time() - t0 > DUREE:
            break
    q = profil()
    if not q:
        log("profil perdu, arret")
        sys.exit(2)
    p = q
    ecoule = (time.time() - t0) / 60
    gain = (q["xp"] - xp0) / max(ecoule, 0.1)
    log("niveau " + str(q["level"]) + " · " + str(q["xp"]) + " XP · " + str(jeux) + " parties · "
        + str(round(gain)) + " XP/min · " + str(q["vansCoins"]) + " coins · " + str(round(ecoule)) + " min · mise " + str(mise))
    if q["level"] >= CIBLE:
        log("### OBJECTIF ATTEINT niveau " + str(q["level"]))
        break
q = profil() or p
log("### fin · niveau " + str(q["level"]) + " · " + str(q["xp"]) + " XP · " + str(jeux) + " parties · "
    + str(round((q["xp"] - xp0) / max((time.time() - t0) / 60, 0.1))) + " XP/min")
