import json, re, sys, time
import requests
BASE = "https://vanstech.space"
GM = "https://api.guerrillamail.com/ajax.php"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
DUREE = int(sys.argv[2]) * 60 if len(sys.argv) > 2 else 340 * 60
def log(m):
    print(time.strftime("%H:%M:%S") + " " + m, flush=True)
def boite():
    try:
        s = requests.Session()
        g = s.get(GM + "?f=get_email_address&lang=fr", timeout=25).json()
        return s, g.get("email_addr"), g.get("sid_token")
    except Exception:
        return None, None, None
def code_recu(s, sid, attente=50):
    fin = time.time() + attente
    while time.time() < fin:
        time.sleep(5)
        try:
            l = s.get(GM + "?f=get_email_list&offset=0&sid_token=" + str(sid), timeout=25).json()
            lst = l.get("list", [])
            if lst:
                m = s.get(GM + "?f=fetch_email&email_id=" + str(lst[0]["mail_id"]) + "&sid_token=" + str(sid), timeout=25).json()
                corps = (m.get("mail_body") or "") + " " + (m.get("mail_subject") or "")
                trouves = re.findall(r"\b(\d{6})\b", corps)
                if trouves:
                    return trouves[0]
        except Exception:
            pass
    return None
ok = 0
verifies = 0
attentes = 0
echecs = {}
blocage_ip = False
t0 = time.time()
crees = []
while time.time() - t0 < DUREE and ok < N and not blocage_ip:
    s, adresse, sid = boite()
    if not adresse:
        time.sleep(5)
        continue
    corps = {"email": adresse, "password": "Jetable2026-Aa1", "name": "VT", "deviceId": "dev_" + str(sid)[:12],
             "acceptedTerms": True, "acceptedPrivacy": True}
    try:
        r = requests.post(BASE + "/auth/register", json=corps, timeout=25)
    except Exception:
        echecs["reseau"] = echecs.get("reseau", 0) + 1
        time.sleep(5)
        continue
    if r.status_code == 201:
        ok += 1
        code = code_recu(s, sid)
        if code:
            v = requests.post(BASE + "/auth/verify-code", json={"email": adresse, "code": code}, timeout=25)
            if v.status_code in (200, 201):
                verifies += 1
                crees.append(adresse + "\tJetable2026-Aa1")
        log("OK " + str(ok) + " (verifies " + str(verifies) + ") · " + adresse)
    elif r.status_code == 429:
        attentes += 1
        ra = int(r.headers.get("Retry-After", 600) or 600)
        log("429 · attente " + str(min(ra + 5, 900)) + " s · compteur " + str(ok))
        time.sleep(min(ra + 5, 900))
    elif r.status_code == 400 and "Trop de comptes" in r.text:
        log("### BLOCAGE IP : " + r.text[:110])
        blocage_ip = True
    else:
        cle = str(r.status_code) + " " + r.text[:60].replace("\n", " ")
        echecs[cle] = echecs.get(cle, 0) + 1
        time.sleep(3)
    time.sleep(0.4)
log("### bilan · crees " + str(ok) + " · verifies " + str(verifies) + " · attentes " + str(attentes)
    + " · blocage_ip " + str(blocage_ip) + " · duree " + str(round((time.time() - t0) / 60)) + " min")
for k, v in echecs.items():
    log("   " + str(v) + " x " + k)
with open("comptes_crees.txt", "w") as f:
    f.write("\n".join(crees))
