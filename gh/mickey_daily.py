import json, time
import requests
BASE = "https://vanstech.space"
MISE = 100
PLAFOND_JEU = 300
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
        except Exception:
            pass
        time.sleep(2)
    return None
def partie():
    for essai in range(5):
        try:
            r = S.post(BASE + "/games/mines/start", json={"betAmount": MISE, "minesCount": 3}, timeout=25)
        except Exception:
            time.sleep(1)
            continue
        if r.status_code == 201:
            gid = r.json()["id"]
            S.post(BASE + "/games/mines/reveal", json={"gameId": gid, "tileIndex": 0}, timeout=25)
            c = S.post(BASE + "/games/mines/cashout", json={"gameId": gid}, timeout=25)
            return c.status_code in (200, 201)
        if r.status_code == 400:
            try:
                if "patienter" in str(r.json().get("message", "")).lower():
                    time.sleep(0.4)
                    continue
            except Exception:
                pass
            try:
                a = S.get(BASE + "/games/mines/active", timeout=20)
                if a.status_code == 200 and a.text.strip():
                    g = json.loads(a.text)
                    if g and g.get("id"):
                        S.post(BASE + "/games/mines/reveal", json={"gameId": g["id"], "tileIndex": 0}, timeout=20)
                        S.post(BASE + "/games/mines/cashout", json={"gameId": g["id"]}, timeout=20)
            except Exception:
                pass
            time.sleep(0.6)
            continue
        if r.status_code == 401:
            return None
        time.sleep(1)
    return False
p = profil()
if not p:
    log("jeton invalide")
    raise SystemExit(1)
log("depart niveau " + str(p["level"]) + " · " + str(p["xp"]) + " XP · " + str(p["vansCoins"]) + " coins · jeu du jour " + str(p.get("dailyGameXp")))
deja = int(p.get("dailyGameXp") or 0)
parties = 0
while deja < PLAFOND_JEU and parties < 60:
    if p["vansCoins"] < MISE * 10:
        log("solde insuffisant")
        break
    partie()
    parties += 1
    q = profil()
    if not q:
        break
    p = q
    if int(p.get("dailyGameXp") or 0) >= PLAFOND_JEU:
        break
    time.sleep(0.15)
log("jeu termine · " + str(parties) + " parties · jeu du jour " + str(p.get("dailyGameXp")) + " · niveau " + str(p["level"]) + " · " + str(p["xp"]) + " XP")
faits = 0
while faits < 15:
    try:
        r = S.post(BASE + "/auth/reward-coins", timeout=25)
    except Exception:
        time.sleep(5)
        continue
    if r.status_code in (200, 201):
        faits += 1
        log("pub " + str(faits) + "/15 · " + str(r.json().get("xp")) + " XP · " + str(r.json().get("vansCoins")) + " coins")
        time.sleep(62)
        continue
    if r.status_code == 429:
        time.sleep(15)
        continue
    log("pub refusee " + str(r.status_code) + " " + r.text[:80])
    break
q = profil() or p
log("### fin · niveau " + str(q["level"]) + " · " + str(q["xp"]) + " XP · " + str(q["vansCoins"]) + " coins · pubs " + str(faits))
