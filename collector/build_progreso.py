# Construye docs/data/progreso.json a partir de chiefpansancolt/clash-of-clans-data (MIT)
import json, glob, os, sys
SRC = sys.argv[1]; OUT = sys.argv[2]
secs = lambda t: (t or {}).get("days", 0) * 86400 + (t or {}).get("hours", 0) * 3600 + (t or {}).get("minutes", 0) * 60 + (t or {}).get("seconds", 0)
KIND = {"defenses": "b", "army-buildings": "b", "resource-buildings": "b", "town-hall": "b", "other": "b", "walls": "w", "traps": "t",
        "guardians": "g", "troops": "u", "spells": "s", "siege-machines": "m", "heroes": "h", "pets": "p", "hero-equipment": "e"}
items, hh, bs = {}, None, None
for f in sorted(glob.glob(os.path.join(SRC, "data/home/*/*.json"))):
    folder = os.path.basename(os.path.dirname(f)); d = json.load(open(f))
    if folder not in KIND or not isinstance(d.get("dataId"), int):
        continue
    k = KIND[folder]; it = {"id": d["id"], "n": d["name"], "k": k}
    L = d.get("levels") or []
    if k in "bwtg":
        it["lv"] = [[l["level"], l.get("townHallRequired") or 0, secs(l.get("buildTime"))] for l in L]
        it["c"] = {str(a["townHallLevel"]): a.get("count", 0) for a in d.get("availablePerTownHall") or []}
        mg = {str(a["townHallLevel"]): a["countAfterMerges"] for a in d.get("availablePerTownHall") or [] if "countAfterMerges" in a}
        if mg: it["cm"] = mg
        if k == "w":
            it["lv"] = [[l["level"], l.get("townHallRequired") or 0, l.get("buildCost") or 0] for l in L]
    elif k in "usm":
        it["lv"] = [[l["level"], l.get("townHallRequired") or 0, secs(l.get("researchTime"))] for l in L]
        if d.get("superTroop"): it["super"] = 1
    elif k == "p":
        it["lv"] = [[l["level"], l.get("townHallRequired") or 0, secs(l.get("upgradeTime"))] for l in L]
    elif k == "h":
        it["lv"] = [[l["level"], l.get("heroHallLevelRequired") or 0, secs(l.get("upgradeTime"))] for l in L]
    elif k == "e":
        it["r"] = d.get("rarity"); it["hero"] = d.get("hero")
        it["lv"] = [[l["level"], l.get("blacksmithLevelRequired") or 0, l.get("upgradeShinyOre") or 0, l.get("upgradeGlowingOre") or 0, l.get("upgradeStarryOre") or 0] for l in L]
    if d["id"] == "town-hall": it["skip"] = 1
    if d["id"] == "hero-hall":
        hh = [[l["level"], l.get("townHallRequired") or 0, l.get("heroLevelCaps") or {}] for l in L]
    if d["id"] == "blacksmith":
        bs = [[l["level"], l.get("townHallRequired") or 0, l.get("maxEquipmentLevel") or {}] for l in L]
    items[str(d["dataId"])] = it
ths = json.load(open(os.path.join(SRC, "data/home/town-hall/town-hall.json")))
maxth = max(l["level"] for l in ths["levels"])
out = {"fuente": "chiefpansancolt/clash-of-clans-data (MIT)", "max_th": maxth, "hero_hall": hh, "blacksmith": bs, "items": items}
json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
print(len(items), "items", os.path.getsize(OUT) // 1024, "KB, TH max", maxth)
from collections import Counter; print(Counter(i["k"] for i in items.values()))

# ---- nombres en espanol ----
ES = {"Air Defense":"Defensa Aérea","Air Sweeper":"Barredora de Aire","Archer Tower":"Torre de Arqueras","Army Camp":"Campamento","B.O.B's Hut":"Cabaña de B.O.B","Barracks":"Cuartel","Blacksmith":"Herrería","Bomb Tower":"Torre Bombardera","Builder's Hut":"Cabaña de Constructor","Cannon":"Cañón","Clan Castle":"Castillo del Clan","Crafting Station":"Taller de Fabricación","Dark Barracks":"Cuartel Oscuro","Dark Elixir Drill":"Extractor de Elixir Oscuro","Dark Elixir Storage":"Almacén de Elixir Oscuro","Dark Spell Factory":"Fábrica de Hechizos Oscuros","Eagle Artillery":"Artillería Águila","Elixir Collector":"Recolector de Elixir","Elixir Storage":"Almacén de Elixir","Firespitter":"Escupefuego","Gold Mine":"Mina de Oro","Gold Storage":"Almacén de Oro","Helper Hut":"Cabaña de Ayudantes","Hero Hall":"Salón de Héroes","Hidden Tesla":"Tesla Oculta","Inferno Tower":"Torre Infernal","Laboratory":"Laboratorio","Monolith":"Monolito","Mortar":"Mortero","Multi-Archer Tower":"Torre Multiarquera","Multi-Gear Tower":"Torre Multiengranaje","Pet House":"Casa de Mascotas","Revenge Tower":"Torre de la Venganza","Ricochet Cannon":"Cañón de Rebote","Scattershot":"Lanzadispersión","Spell Factory":"Fábrica de Hechizos","Spell Tower":"Torre de Hechizos","Super Wizard Tower":"Súper Torre de Mago","Town Hall":"Ayuntamiento","Wizard Tower":"Torre de Mago","Workshop":"Taller de Asedio","X-Bow":"Ballesta","Logger":"Leñador","Longshot":"Tirador Lejano","Smasher":"Aplastador","Air Bomb":"Bomba Aérea","Bomb":"Bomba","Giant Bomb":"Bomba Gigante","Giga Bomb":"Giga Bomba","Seeking Air Mine":"Mina Aérea Rastreadora","Skeleton Trap":"Trampa de Esqueletos","Spring Trap":"Trampa de Resorte","Tornado Trap":"Trampa Tornado","Wall":"Muro",
"Barbarian King":"Rey Bárbaro","Archer Queen":"Reina Arquera","Minion Prince":"Príncipe Esbirro","Grand Warden":"Gran Centinela","Royal Champion":"Campeona Real","Dragon Duke":"Duque Dragón",
"Angry Spell":"Hechizo Furioso","Totem Spell":"Hechizo de Tótem","Meteor Golem":"Gólem Meteorito","Ruin Witch":"Bruja de la Ruina","Greedy Raven":"Cuervo Codicioso"}
pi = json.load(open(sys.argv[3], encoding="utf-8"))["icons"]
for i in pi:
    ES.setdefault(i["name"], i["nombre"]); ES.setdefault(i["name"] + " Spell", i["nombre"])
for it in out["items"].values():
    it["es"] = ES.get(it["n"], it["n"])
missing = sorted({it["n"] for it in out["items"].values() if it["es"] == it["n"] and it["k"] != "e"})
print("sin traducir:", missing)
json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
