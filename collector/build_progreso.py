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
    L = []   # solo la serie principal de niveles: fuera las supercargas (vienen al final, reiniciando en 1)
    for l in d.get("levels") or []:
        if "supercharge" in l or (L and l.get("level", 0) <= L[-1].get("level", 0)): break
        L.append(l)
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
OF = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "nombres_es_oficial.json"), encoding="utf-8"))["nombres"]
ofi = lambda n: OF.get(n) or OF.get(n.replace(" Spell", "")) or n   # nombre oficial del juego en espanol; si no hay, el ingles
for it in out["items"].values():
    it["es"] = ofi(it["n"])
missing = sorted({it["n"] for it in out["items"].values() if it["es"] == it["n"] and it["k"] != "e"})
print("sin traducir:", missing)
json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))

# ---- TH19: niveles maximos de las notas oficiales (Clash of Titans). Supercell no publico los tiempos:
#      cada nivel nuevo se estima con el tiempo del ultimo nivel conocido y se marca "est". ----
TH19 = {"Barbarian":14,"Archer":15,"Giant":15,"Goblin":11,"Wall Breaker":15,"Balloon":14,"Wizard":15,"Healer":12,"Dragon":14,"P.E.K.K.A":14,"Baby Dragon":13,"Miner":13,"Electro Dragon":10,"Yeti":9,"Dragon Rider":7,"Electro Titan":6,"Root Rider":5,"Thrower":5,"Meteor Golem":4,
 "Minion":15,"Hog Rider":16,"Valkyrie":13,"Golem":16,"Witch":9,"Lava Hound":9,"Bowler":11,"Headhunter":5,"Druid":7,"Ruin Witch":5,"Flame Flinger":6,
 "Healing Spell":13,"Lightning Spell":14,"Totem Spell":5,"Poison Spell":13,"Haste Spell":8,"Bat Spell":9,"Angry Jelly":15,"Smasher":10,
 "Clan Castle":15,"Laboratory":17,"Hero Hall":13,"Gold Storage":20,"Elixir Storage":20,"Dark Elixir Storage":14,"Gold Mine":18,"Elixir Collector":18,"Dark Elixir Drill":12,
 "Air Defense":17,"Hidden Tesla":18,"X-Bow":14,"Multi-Archer Tower":5,"Multi-Gear Tower":4,"Ricochet Cannon":5,"Builder's Hut":9,"Air Bomb":14,"Skeleton Trap":6,"Spring Trap":14,"Wall":20}
HEROCAP19 = {"barbarianKing":115,"archerQueen":115,"minionPrince":100,"grandWarden":90,"royalChampion":60,"dragonDuke":30}
byname = {it["n"]: it for it in out["items"].values()}
faltan = [n for n in TH19 if n not in byname]
for n, mx in TH19.items():
    it = byname.get(n)
    if not it: continue
    last = it["lv"][-1]
    req = 19
    for L in range(last[0] + 1, mx + 1):
        it["lv"].append([L, req, last[2]] + last[3:]); it["est"] = 1
    if "c" in it and it["c"]:
        c18 = it["c"].get("18", 0); it["c"]["19"] = c18 + (25 if n == "Wall" else 0)
        if "cm" in it and "18" in it["cm"]: it["cm"]["19"] = it["cm"]["18"]
for it in out["items"].values():   # conteos TH19 para el resto de edificios
    if it.get("c") and "19" not in it["c"] and "18" in it["c"]: it["c"]["19"] = it["c"]["18"]
    if it.get("cm") and "19" not in it["cm"] and "18" in it["cm"]: it["cm"]["19"] = it["cm"]["18"]
    if it["k"] == "h":
        key = it["n"].lower().replace(" k", "K").replace(" q", "Q").replace(" p", "P").replace(" w", "W").replace(" c", "C").replace(" d", "D")
        last = it["lv"][-1]
        for L in range(last[0] + 1, HEROCAP19.get(key, 0) + 1):
            it["lv"].append([L, 13, last[2]]); it["est"] = 1
out["hero_hall"].append([13, 19, HEROCAP19])
out["blacksmith"].append([out["blacksmith"][-1][0], 19, out["blacksmith"][-1][2]])
out["max_th"] = 19; out["th19_estimado"] = True
out["th19_sin_datos"] = ["Spiky Tower", "Firecracker Tower", "Guardian Shrine", "Squad Barracks", "Heroic Spell"]
print("TH19 no encontrados:", faltan)
json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))

# ---- Tiempos actuales de la guia de BDLegends (TH11-TH19, actualizada tras la llegada de TH19):
#      reemplazan los de la base de datos, que es anterior a la rebaja de tiempos de TH18 y no trae TH19 ----
if len(sys.argv) > 4:
    T = json.load(open(sys.argv[4], encoding="utf-8"))["tiempos"]
    byname = {it["n"]: it for it in out["items"].values()}
    hit = nohit = 0; sin = set()
    for key, v in T.items():
        n, L = key.rsplit("|", 1); L = int(L)
        it = byname.get(n) or byname.get(n + " Spell")
        if not it: sin.add(n); continue
        row = next((l for l in it["lv"] if l[0] == L), None)
        if not row or it["k"] in "we": nohit += 1; continue
        row[2] = v; hit += 1
        if L == max(l[0] for l in it["lv"]) and it.get("est"): pass
    # niveles de TH19 que la guia confirma dejan de ser estimados
    for it in out["items"].values():
        if it.get("est") and all(f"{it['n'].replace(' Spell','')}|{l[0]}" in T or f"{it['n']}|{l[0]}" in T for l in it["lv"] if l[1] >= (13 if it["k"] == "h" else 19)):
            it.pop("est")
    out["fuente_tiempos"] = "BDLegends Upgrade Guides (12/3/26) + chiefpansancolt/clash-of-clans-data"
    out["th19_estimado"] = any(it.get("est") for it in out["items"].values())
    out["sin_datos"] = sorted(sin)
    print("tiempos de la guia aplicados:", hit, "· sin nivel:", nohit, "· no estan en la base:", sorted(sin), "· quedan estimados:", [it["n"] for it in out["items"].values() if it.get("est")])
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))

# ---- Zap Quake: dano de hechizos y equipo, y vida de las defensas por nivel ----
def serie(d):
    L = []
    for l in d.get("levels") or []:
        if "supercharge" in l or (L and l.get("level", 0) <= L[-1].get("level", 0)): break
        L.append(l)
    return L
H = os.path.join(SRC, "data/home")
lj = json.load(open(os.path.join(H, "spells/lightning-spell.json"))); qj = json.load(open(os.path.join(H, "spells/earthquake-spell.json")))
zq = {"rayo": {"id": lj["dataId"], "lv": [[l["level"], l["damage"], l.get("townHallRequired") or 0] for l in serie(lj)]},
      "terremoto": {"id": qj["dataId"], "lv": [[l["level"], l["buildingDamagePercent"], l.get("townHallRequired") or 0] for l in serie(qj)]},
      "equipo": [], "defensas": []}
EQ = {"giant-arrow": ("projectileDamage", ofi("Giant Arrow")), "fireball": ("projectileDamage", ofi("Fireball")), "spiky-ball": ("projectileDamagePerTarget", ofi("Spiky Ball")),
      "seeking-shield": ("projectileDamage", ofi("Seeking Shield")), "earthquake-boots": ("buildingDamagePercent", ofi("Earthquake Boots"))}
for fid, (key, es) in EQ.items():
    d = json.load(open(os.path.join(H, f"hero-equipment/{fid}.json")))
    lv = []
    for l in d["levels"]:
        v = (l.get("stats") or {}).get(key)
        if v is None: continue
        lv.append([l["level"], float(str(v).rstrip("%"))])
    zq["equipo"].append({"id": d["dataId"], "n": d["name"], "es": es, "hero": d.get("hero"), "pct": key == "buildingDamagePercent", "lv": lv})
for f in sorted(glob.glob(os.path.join(H, "defenses/*.json"))) + [os.path.join(H, "town-hall/town-hall.json")]:
    d = json.load(open(f))
    lv = [[l["level"], l["hitpoints"], l.get("townHallRequired") or 0] for l in serie(d) if l.get("hitpoints")]
    if lv and d["id"] not in ("builders-hut", "crafting-station"):
        zq["defensas"].append({"id": d["dataId"], "n": d["name"], "es": ofi(d["name"]), "lv": lv})
zq["defensas"].sort(key=lambda x: x["es"])
out["zq"] = zq
json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
print("zap quake:", len(zq["defensas"]), "defensas,", len(zq["equipo"]), "equipos, rayo hasta", zq["rayo"]["lv"][-1], "terremoto hasta", zq["terremoto"]["lv"][-1])

# ---- TH19: fusiones y cantidades nuevas (guia de BDLegends / notas oficiales) ----
#   Torre de Petardos = Torre de Arqueras 21 + Lanzadispersion 7 (x2): en TH19 ambas pueden quedar fusionadas.
#   Nuevos: +1 Defensa Aerea (5) y +1 Trampa de Resorte (10).
byname = {it["n"]: it for it in out["items"].values()}
for n in ("Scattershot", "Archer Tower"):
    byname[n].setdefault("cm", {})["19"] = 0
byname["Air Defense"]["c"]["19"] = 5
byname["Spring Trap"]["c"]["19"] = 10
json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
print("fusiones TH19 aplicadas")

# ---- Edificios y hechizo nuevos que la base de datos no trae (ids sacados de una exportacion real) ----
d_ = 86400
NUEVOS = {
  "1000106": {"id": "squad-barracks", "n": "Squad Barracks", "es": "Cuartel de escuadras", "k": "b",
              "lv": [[1, 8, 0], [2, 9, 0], [3, 10, 0], [4, 11, 6*d_], [5, 12, 7*d_], [6, 13, round(7.5*d_)], [7, 14, 8*d_], [8, 15, round(9.5*d_)], [9, 16, 10*d_], [10, 17, 11*d_], [11, 18, round(13.5*d_)], [12, 19, 16*d_]],
              "c": {str(t): 1 for t in range(8, 20)}},
  "1000107": {"id": "spiky-tower", "n": "Spiky Tower", "es": "Spiky Tower", "k": "b", "lv": [[1, 19, 15*d_], [2, 19, round(15.5*d_)]], "c": {"19": 2}},
  "1000108": {"id": "firecracker-tower", "n": "Firecracker Tower", "es": "Firecracker Tower", "k": "b", "lv": [[1, 19, round(14.5*d_)], [2, 19, 15*d_]], "c": {"19": 2}},
  "1000105": {"id": "guardian-shrine", "n": "Guardian Shrine", "es": "Guardian Shrine", "k": "b", "lv": [[1, 19, 0]], "c": {"19": 1}},
  "26000153": {"id": "heroic-spell", "n": "Heroic Spell", "es": "Heroic Spell", "k": "s", "lv": [[1, 17, 0], [2, 17, 13*d_], [3, 18, 14*d_], [4, 19, round(15.5*d_)]]},
}
out["items"].update(NUEVOS)
out["sin_datos"] = ["Escuadrones"]
json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
print("nuevos TH19 anadidos:", [v["n"] for v in NUEVOS.values()])
