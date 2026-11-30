import json, sys, time, uuid
import requests
BASE = "https://vanstech.space"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
def log(m):
    print(time.strftime("%H:%M:%S") + " " + m, flush=True)
ok = 0
echecs = {}
suite = 0
blocages = 0
t0 = time.time()
resultats = []
for i in range(N):
    email = "vt" + str(int(time.time())) + str(i) + "@yopmail.com"
    corps = {"email": email, "password": "Jetable2026-Aa1", "name": "VT " + str(i),
             "deviceId": "dev_" + uuid.uuid4().hex[:12], "acceptedTerms": True, "acceptedPrivacy": True}
    try:
        r = requests.post(BASE + "/auth/register", json=corps, timeout=25)
    except Exception:
        echecs["reseau"] = echecs.get("reseau", 0) + 1
        time.sleep(2)
        continue
    if r.status_code == 201:
        ok += 1
        suite = 0
        resultats.append(email)
        if ok <= 3 or ok % 50 == 0:
            log("OK " + str(ok) + " · " + email)
    else:
        suite += 1
        cle = str(r.status_code) + " " + r.text[:70].replace("\n", " ")
        echecs[cle] = echecs.get(cle, 0) + 1
        if r.status_code == 429:
            blocages += 1
            attente = int(r.headers.get("Retry-After", 60) or 60)
            if blocages <= 3:
                log("429 · Retry-After " + str(attente) + " s · compteur " + str(ok))
            if blocages >= 4:
                log("### arret : throttler persistant apres " + str(ok) + " creations")
                break
    time.sleep(0.4)
log("### bilan · reussis " + str(ok) + " / " + str(N) + " · duree " + str(round(time.time() - t0)) + " s · blocages " + str(blocages))
for k, v in echecs.items():
    log("   " + str(v) + " x " + k)
