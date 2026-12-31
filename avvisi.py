"""Scarica gli avvisi dell'Aeronautica Militare da MeteoAlarm e li salva
nel ramo "dati" della repo, dove l'app li legge. Lo avvia GitHub Actions."""
import json, os, subprocess, sys, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

FEED = os.environ.get("FEED", "https://feeds.meteoalarm.org/feeds/meteoalarm-legacy-atom-italy")
ATOM = "{http://www.w3.org/2005/Atom}"
CAP = "{urn:oasis:names:tc:emergency:cap:1.2}"

def scarica(url):
    r = urllib.request.Request(url, headers={"User-Agent": "meteo-personale (github.com/Sebastiano1794/meteo)"})
    with urllib.request.urlopen(r, timeout=30) as f:
        return f.read().decode("utf-8")

xml = scarica(FEED)
radice = ET.fromstring(xml)
if radice.tag != ATOM + "feed":
    sys.exit("Formato inatteso: tengo i dati precedenti")

descrizioni = {}
for link in radice.iter(ATOM + "link"):
    url = link.get("href", "")
    if link.get("type") != "application/cap+xml" or not url.startswith(FEED.split("/feeds/")[0] + "/"):
        continue
    try:
        for info in ET.fromstring(scarica(url)).iter(CAP + "info"):
            if (info.findtext(CAP + "language") or "").lower().startswith("it"):
                descrizioni[url] = info.findtext(CAP + "description") or ""
    except Exception as e:
        print("Dettaglio non letto:", e)

preso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
with open("avvisi.json", "w", encoding="utf-8") as f:
    json.dump({"preso": preso, "xml": xml, "descrizioni": descrizioni}, f, ensure_ascii=False)
print("Avvisi:", len(radice.findall(ATOM + "entry")), "- dettagli:", len(descrizioni))

def git(*a):
    subprocess.run(["git", *a], check=True)

git("config", "user.name", "github-actions[bot]")
git("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
git("checkout", "--orphan", "dati")
git("rm", "-r", "-q", "--cached", ".")
git("add", "avvisi.json")
git("commit", "-q", "-m", "Avvisi " + preso)
git("push", "-q", "-f", "origin", "dati")
