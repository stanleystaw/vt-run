import json, random, string, sys, time
import requests
BASE = "https://vanstech.space"
API = "https://api.mail.tm"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
DUREE = int(sys.argv[2]) * 60 if len(sys.argv) > 2 else 340 * 60
def log(m):
    print(time.strftime("%H:%M:%S") + " " + m, flush=True)
def rnd(n=5):
    return "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(n))
def boite():
    d = requests.get(API + "/domains", timeout=25).json()
    domaine = d["hydra:member"][0]["domain"]
    adresse = "vt" + str(int(time.time())) + rnd() + "@" + domaine
    mdp = "Jetable2026-Aa1"
    r = requests.post(API + "/accounts", json={"address": adresse, "password": mdp}, timeout=25)
    if r.status_code not in (200, 201):
        return None, None, None
    t = requests.post(API + "/token", json={"address": adresse, "password": mdp}, timeout=25).json()
    return adresse, mdp, t.get("token")
def code_recu(jwt, attente=60):
    fin = time.time() + attente
    while time.time() < fin:
        time.sleep(4)
        try:
            m = requests.get(API + "/messages", headers={"Authorization": "Bearer " + jwt}, timeout=25).json()
            msgs = m.get("hydra:member", [])
            if msgs:
                full = requests.get(API + "/messages/" + msgs[0]["id"], headers={"Authorization": "Bearer " + jwt}, timeout=25).json()
                txt = full.get("text") or ""
                for mot in txt.replace("\r", " ").replace("\n", " ").split():
                    if mot.isdigit() and len(mot) == 6:
                        return mot
        except Exception:
            pass
    return None
ok = 0
verifies = 0
echecs = {}
attentes = 0
t0 = time.time()
crees = []
while time.time() - t0 < DUREE and ok < N:
    adresse, mdp, jwt = boite()
    if not adresse:
        echecs["boite mail.tm"] = echecs.get("boite mail.tm", 0) + 1
        time.sleep(5)
        if echecs.get("boite mail.tm", 0) > 8:
            log("### arret : mail.tm ne fournit plus de boites")
            break
        continue
    corps = {"email": adresse, "password": mdp, "name": "VT " + rnd(4), "deviceId": "dev_" + rnd(12),
             "acceptedTerms": True, "acceptedPrivacy": True}
    try:
        r = requests.post(BASE + "/auth/register", json=corps, timeout=25)
    except Exception:
        echecs["reseau"] = echecs.get("reseau", 0) + 1
        time.sleep(5)
        continue
    if r.status_code == 201:
        ok += 1
        code = code_recu(jwt)
        if code:
            v = requests.post(BASE + "/auth/verify-code", json={"email": adresse, "code": code}, timeout=25)
            if v.status_code in (200, 201):
                verifies += 1
                crees.append(adresse + "\t" + mdp)
        log("OK " + str(ok) + " (verifies " + str(verifies) + ") · " + adresse)
    elif r.status_code == 429:
        attentes += 1
        ra = int(r.headers.get("Retry-After", 600) or 600)
        log("429 · attente " + str(min(ra + 5, 900)) + " s · compteur " + str(ok))
        time.sleep(min(ra + 5, 900))
    else:
        cle = str(r.status_code) + " " + r.text[:60].replace("\n", " ")
        echecs[cle] = echecs.get(cle, 0) + 1
        time.sleep(3)
    time.sleep(0.5)
log("### bilan · crees " + str(ok) + " · verifies " + str(verifies) + " · attentes " + str(attentes)
    + " · duree " + str(round((time.time() - t0) / 60)) + " min")
for k, v in echecs.items():
    log("   " + str(v) + " x " + k)
with open("comptes_crees.txt", "w") as f:
    f.write("\n".join(crees))
