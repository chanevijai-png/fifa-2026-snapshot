"""Downloads freely licensed stadium and player photos from Wikimedia Commons into static/.

Run it once from the project folder:
    .venv\\Scripts\\python tools\\download_photos.py

It only keeps photos with a free licence (CC0, public domain, CC BY or CC BY-SA), shrinks them,
and writes the author and licence of each one to static/<kind>/credits.json for the Credits page.
It is safe to run again: photos it already has are skipped.
"""
import io, json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "FIFA2026SnapshotApp/1.0 (personal educational Streamlit project)"}
OK = re.compile(r"^(CC0|Public domain|PD|CC BY(-SA)? [1-4]\.0)", re.I)

def get(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except Exception as e:
            time.sleep(5 + 10 * i); err = e
    raise err

def search(q, n=12):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrsearch": q + " filetype:bitmap",
        "gsrnamespace": 6, "gsrlimit": n, "prop": "imageinfo", "iiprop": "url|size|extmetadata|mime"})
    pages = json.loads(get(u)).get("query", {}).get("pages", {})
    return sorted(pages.values(), key=lambda p: p.get("index", 99))

def strip(h): return re.sub(r"<[^>]+>", "", h or "").strip()


STADIUMS = [
 {
  "key": "atlanta",
  "query": "Mercedes-Benz Stadium",
  "must": [
   "Mercedes-Benz Stadium"
  ],
  "size": 1400,
  "exclude": [
   "construction",
   "logo",
   "map",
   "seat chart",
   "diagram"
  ]
 },
 {
  "key": "vancouver",
  "query": "BC Place stadium",
  "must": [
   "BC Place"
  ],
  "size": 1400,
  "exclude": [
   "construction",
   "logo",
   "map",
   "seat chart",
   "diagram"
  ]
 },
 {
  "key": "boston",
  "query": "Gillette Stadium",
  "must": [
   "Gillette Stadium"
  ],
  "size": 1400,
  "exclude": [
   "construction",
   "logo",
   "map",
   "seat chart",
   "diagram"
  ]
 },
 {
  "key": "dallas",
  "query": "AT&T Stadium Arlington",
  "must": [
   "AT&T Stadium"
  ],
  "size": 1400,
  "exclude": [
   "construction",
   "logo",
   "map",
   "seat chart",
   "diagram"
  ]
 },
 {
  "key": "guadalajara",
  "query": "Estadio Akron",
  "must": [
   "Akron"
  ],
  "size": 1400,
  "exclude": [
   "construction",
   "logo",
   "map",
   "seat chart",
   "diagram"
  ]
 },
 {
  "key": "houston",
  "query": "NRG Stadium",
  "must": [
   "NRG Stadium"
  ],
  "size": 1400,
  "exclude": [
   "construction",
   "logo",
   "map",
   "seat chart",
   "diagram"
  ]
 },
 {
  "key": "kansas_city",
  "query": "Arrowhead Stadium",
  "must": [
   "Arrowhead"
  ],
  "size": 1400,
  "exclude": [
   "construction",
   "logo",
   "map",
   "seat chart",
   "diagram"
  ]
 },
 {
  "key": "los_angeles",
  "query": "SoFi Stadium",
  "must": [
   "SoFi Stadium"
  ],
  "size": 1400,
  "exclude": [
   "construction",
   "logo",
   "map",
   "seat chart",
   "diagram"
  ]
 },
 {
  "key": "mexico_city",
  "query": "Estadio Azteca",
  "must": [
   "Azteca"
  ],
  "size": 1400,
  "exclude": [
   "construction",
   "logo",
   "map",
   "seat chart",
   "diagram"
  ]
 },
 {
  "key": "miami",
  "query": "Hard Rock Stadium",
  "must": [
   "Hard Rock Stadium"
  ],
  "size": 1400,
  "exclude": [
   "construction",
   "logo",
   "map",
   "seat chart",
   "diagram"
  ]
 },
 {
  "key": "monterrey",
  "query": "Estadio BBVA Monterrey",
  "must": [
   "BBVA"
  ],
  "size": 1400,
  "exclude": [
   "construction",
   "logo",
   "map",
   "seat chart",
   "diagram"
  ]
 },
 {
  "key": "new_york",
  "query": "MetLife Stadium",
  "must": [
   "MetLife"
  ],
  "size": 1400,
  "exclude": [
   "construction",
   "logo",
   "map",
   "seat chart",
   "diagram"
  ]
 },
 {
  "key": "philadelphia",
  "query": "Lincoln Financial Field",
  "must": [
   "Lincoln Financial Field"
  ],
  "size": 1400,
  "exclude": [
   "construction",
   "logo",
   "map",
   "seat chart",
   "diagram"
  ]
 },
 {
  "key": "san_francisco",
  "query": "Levi's Stadium",
  "must": [
   "Levi"
  ],
  "size": 1400,
  "exclude": [
   "construction",
   "logo",
   "map",
   "seat chart",
   "diagram"
  ]
 },
 {
  "key": "seattle",
  "query": "Lumen Field",
  "must": [
   "Lumen Field"
  ],
  "size": 1400,
  "exclude": [
   "construction",
   "logo",
   "map",
   "seat chart",
   "diagram"
  ]
 },
 {
  "key": "toronto",
  "query": "BMO Field Toronto",
  "must": [
   "BMO Field"
  ],
  "size": 1400,
  "exclude": [
   "construction",
   "logo",
   "map",
   "seat chart",
   "diagram"
  ]
 }
]

PLAYERS = [
 {
  "key": "FRA_kylian_mbappe",
  "query": "Kylian Mbappé",
  "must": [
   "Mbapp"
  ],
  "size": 600
 },
 {
  "key": "ARG_lionel_messi",
  "query": "Lionel Messi",
  "must": [
   "Messi"
  ],
  "size": 600
 },
 {
  "key": "ENG_jude_bellingham",
  "query": "Jude Bellingham",
  "must": [
   "Bellingham"
  ],
  "size": 600
 },
 {
  "key": "NOR_erling_haaland",
  "query": "Erling Haaland",
  "must": [
   "Haaland"
  ],
  "size": 600
 },
 {
  "key": "ENG_harry_kane",
  "query": "Harry Kane",
  "must": [
   "Kane"
  ],
  "size": 600
 },
 {
  "key": "ESP_mikel_oyarzabal",
  "query": "Mikel Oyarzabal",
  "must": [
   "Oyarzabal"
  ],
  "size": 600
 },
 {
  "key": "BRA_vinicius_junior",
  "query": "Vinícius Júnior",
  "must": [
   "Vin"
  ],
  "size": 600
 },
 {
  "key": "SEN_ismaila_sarr",
  "query": "Ismaïla Sarr",
  "must": [
   "Sarr"
  ],
  "size": 600
 },
 {
  "key": "ESP_rodri",
  "query": "Rodri Hernández",
  "must": [
   "Rodri"
  ],
  "size": 600
 },
 {
  "key": "ARG_alexis_mac_allister",
  "query": "Alexis Mac Allister",
  "must": [
   "Mac Allister"
  ],
  "size": 600
 },
 {
  "key": "ESP_marc_cucurella",
  "query": "Marc Cucurella",
  "must": [
   "Cucurella"
  ],
  "size": 600
 },
 {
  "key": "ESP_pedri",
  "query": "Pedri González",
  "must": [
   "Pedri"
  ],
  "size": 600
 },
 {
  "key": "ESP_lamine_yamal",
  "query": "Lamine Yamal",
  "must": [
   "Yamal"
  ],
  "size": 600
 },
 {
  "key": "FRA_ousmane_dembele",
  "query": "Ousmane Dembélé",
  "must": [
   "Demb"
  ],
  "size": 600
 },
 {
  "key": "BEL_charles_de_ketelaere",
  "query": "Charles De Ketelaere",
  "must": [
   "Ketelaere"
  ],
  "size": 600
 },
 {
  "key": "KOR_kim_minjae",
  "query": "Kim Min-jae",
  "must": [
   "Kim"
  ],
  "size": 600
 },
 {
  "key": "FRA_william_saliba",
  "query": "William Saliba",
  "must": [
   "Saliba"
  ],
  "size": 600
 },
 {
  "key": "POR_cristiano_ronaldo",
  "query": "Cristiano Ronaldo",
  "must": [
   "Ronaldo"
  ],
  "size": 600
 },
 {
  "key": "USA_christian_pulisic",
  "query": "Christian Pulisic",
  "must": [
   "Pulisic"
  ],
  "size": 600
 },
 {
  "key": "KOR_son_heungmin",
  "query": "Son Heung-min",
  "must": [
   "Son"
  ],
  "size": 600
 },
 {
  "key": "EGY_mohamed_salah",
  "query": "Mohamed Salah",
  "must": [
   "Salah"
  ],
  "size": 600
 },
 {
  "key": "MAR_achraf_hakimi",
  "query": "Achraf Hakimi",
  "must": [
   "Hakimi"
  ],
  "size": 600
 },
 {
  "key": "CAN_alphonso_davies",
  "query": "Alphonso Davies",
  "must": [
   "Davies"
  ],
  "size": 600
 },
 {
  "key": "GER_jamal_musiala",
  "query": "Jamal Musiala",
  "must": [
   "Musiala"
  ],
  "size": 600
 },
 {
  "key": "GER_florian_wirtz",
  "query": "Florian Wirtz",
  "must": [
   "Wirtz"
  ],
  "size": 600
 },
 {
  "key": "URU_federico_valverde",
  "query": "Federico Valverde",
  "must": [
   "Valverde"
  ],
  "size": 600
 },
 {
  "key": "NED_virgil_van_dijk",
  "query": "Virgil van Dijk",
  "must": [
   "Dijk"
  ],
  "size": 600
 },
 {
  "key": "CRO_luka_modric",
  "query": "Luka Modrić",
  "must": [
   "Modri"
  ],
  "size": 600
 },
 {
  "key": "ESP_ferran_torres",
  "query": "Ferran Torres",
  "must": [
   "Ferran"
  ],
  "size": 600
 },
 {
  "key": "ESP_nico_williams",
  "query": "Nico Williams",
  "must": [
   "Williams"
  ],
  "size": 600
 },
 {
  "key": "ARG_julian_alvarez",
  "query": "Julián Álvarez footballer",
  "must": [
   "lvarez"
  ],
  "size": 600
 },
 {
  "key": "ARG_enzo_fernandez",
  "query": "Enzo Fernández footballer",
  "must": [
   "Enzo"
  ],
  "size": 600
 },
 {
  "key": "ARG_lautaro_martinez",
  "query": "Lautaro Martínez",
  "must": [
   "Lautaro"
  ],
  "size": 600
 },
 {
  "key": "BRA_raphinha",
  "query": "Raphinha footballer",
  "must": [
   "Raphinha"
  ],
  "size": 600
 },
 {
  "key": "JPN_takefusa_kubo",
  "query": "Takefusa Kubo",
  "must": [
   "Kubo"
  ],
  "size": 600
 },
 {
  "key": "NED_cody_gakpo",
  "query": "Cody Gakpo",
  "must": [
   "Gakpo"
  ],
  "size": 600
 },
 {
  "key": "FRA_michael_olise",
  "query": "Michael Olise",
  "must": [
   "Olise"
  ],
  "size": 600
 },
 {
  "key": "TUR_kenan_yildiz",
  "query": "Kenan Yıldız",
  "must": [
   "Y"
  ],
  "size": 600
 },
 {
  "key": "BEL_jeremy_doku",
  "query": "Jérémy Doku",
  "must": [
   "Doku"
  ],
  "size": 600
 }
]


def run(items, kind):
    out = ROOT / "static" / kind
    out.mkdir(parents=True, exist_ok=True)
    cred_path = out / "credits.json"
    credits = json.loads(cred_path.read_text(encoding="utf-8")) if cred_path.exists() else {}
    for it in items:
        key, q, must, size, exclude = it["key"], it["query"], it.get("must", []), it.get("size", 800), it.get("exclude", [])
        if key in credits and (out / credits[key]["file"]).exists():
            continue
        try:
            chosen = None
            for p in search(q):
                t = p["title"]; ii = p["imageinfo"][0]; m = ii.get("extmetadata", {})
                lic = strip(m.get("LicenseShortName", {}).get("value"))
                if ii["mime"] != "image/jpeg" or not OK.match(lic) or min(ii["width"], ii["height"]) < 500:
                    continue
                if any(w.lower() not in t.lower() for w in must) or any(w.lower() in t.lower() for w in exclude):
                    continue
                chosen = (p, ii, m, lic); break
            if not chosen:
                print("  no free photo found:", key); continue
            p, ii, m, lic = chosen
            w = 960 if size > 700 else 500
            url = ii["url"].split("?")[0]
            if ii["width"] > w:
                base, name = url.rsplit("/", 1)
                url = base.replace("/commons/", "/commons/thumb/") + f"/{name}/{w}px-{name}"
            img = Image.open(io.BytesIO(get(url))).convert("RGB")
            img.thumbnail((size, size))
            img.save(out / f"{key}.jpg", quality=84, optimize=True)
            credits[key] = {"file": f"{key}.jpg", "title": p["title"],
                            "author": strip(m.get("Artist", {}).get("value"))[:120],
                            "license": lic, "license_url": m.get("LicenseUrl", {}).get("value", ""),
                            "source": ii["descriptionurl"]}
            cred_path.write_text(json.dumps(credits, indent=1, ensure_ascii=False), encoding="utf-8")
            print("  ok:", key, "-", lic)
        except Exception as e:
            print("  failed:", key, e)
        time.sleep(2)


if __name__ == "__main__":
    print("Stadiums..."); run(STADIUMS, "stadiums")
    print("Players..."); run(PLAYERS, "players")
    print("Done. Restart the app to see the photos.")
