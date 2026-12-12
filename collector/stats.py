#!/usr/bin/env python3
"""Motor de estadisticas: lee data/wars/*.json y genera docs/data/stats.json.

Calcula por jugador (guerras, CWL y total), por guerra/ronda (MVP) y por
temporada (MVP y bonos de medallas CWL). Las reglas estan en config.json.
"""
import argparse
import json
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SUM_KEYS = [
    "available", "used", "stars", "new_stars", "three", "destruction",
    "hit_up", "hit_eq", "hit_down", "duration", "duration_n",
    "def_n", "def_stars", "def_three", "def_destruction", "missed", "score",
]


def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def sdiv(a, b, d=2):
    return round(a / b, d) if b else None


# ---------------------------------------------------------------- por guerra
def score_line(L, W):
    s = (
        L["stars"] * W["star"]
        + L["new_stars"] * W["new_star"]
        + L["three"] * W["three_star"]
        + (L["destruction"] / 10) * W["destruction_per_10pct"]
        + L["hit_up"] * W["hit_up"]
        - L["missed"] * W["missed_attack_penalty"]
    )
    return round(s, 1)


def war_lines(war, W):
    ended = war["state"] == "warEnded"
    allowed = war.get("attacks_per_member") or 1
    ours, theirs = war["clan"], war["opponent"]
    opp_th = {m["tag"]: m.get("th") or 0 for m in theirs["members"]}
    opp_pos = {m["tag"]: m.get("pos") or 0 for m in theirs["members"]}
    our_th = {m["tag"]: m.get("th") or 0 for m in ours["members"]}

    lines = {}
    for m in ours["members"]:
        lines[m["tag"]] = {
            "tag": m["tag"], "name": m["name"], "th": m.get("th"), "pos": m.get("pos"),
            "available": allowed, "used": 0, "stars": 0, "new_stars": 0, "three": 0,
            "destruction": 0, "hit_up": 0, "hit_eq": 0, "hit_down": 0,
            "duration": 0, "duration_n": 0, "target_pos": 0, "burnt": 0, "rescue": 0,
            "def_n": 0, "def_stars": 0, "def_three": 0, "def_destruction": 0,
        }

    # ataques propios en orden cronologico -> estrellas "netas" (nuevas)
    best = {}
    atks = [(a, m["tag"]) for m in ours["members"] for a in m["attacks"]]
    atks.sort(key=lambda x: x[0].get("order") or 0)
    for a, tag in atks:
        L = lines[tag]
        d = a["defender"]
        prior = best.get(d, 0)
        new = max(0, a["stars"] - prior)
        best[d] = max(prior, a["stars"])
        if a["stars"] == 2 and a["destruction"] >= 99:   # "Queso Quemado": 2 estrellas con 99 %
            L["burnt"] += 1
        if a["stars"] == 3 and prior == 2:               # "El Rescatador": limpia y completa las 3 estrellas
            L["rescue"] += 1
        L["used"] += 1
        L["stars"] += a["stars"]
        L["new_stars"] += new
        L["three"] += 1 if a["stars"] == 3 else 0
        L["destruction"] += a["destruction"]
        L["target_pos"] += opp_pos.get(d, 0)
        dth, ath = opp_th.get(d, 0), our_th.get(tag, 0)
        if dth > ath:
            L["hit_up"] += 1
        elif dth == ath:
            L["hit_eq"] += 1
        else:
            L["hit_down"] += 1
        if a.get("duration") is not None:
            L["duration"] += a["duration"]
            L["duration_n"] += 1

    # defensa: ataques del rival contra nuestros jugadores
    for m in theirs["members"]:
        for a in m["attacks"]:
            L = lines.get(a["defender"])
            if L:
                L["def_n"] += 1
                L["def_stars"] += a["stars"]
                L["def_three"] += 1 if a["stars"] == 3 else 0
                L["def_destruction"] += a["destruction"]

    out = []
    for L in lines.values():
        L["missed"] = max(0, L["available"] - L["used"]) if ended else 0
        L["score"] = score_line(L, W)
        L["avg_destruction"] = sdiv(L["destruction"], L["used"], 1)
        L["avg_target_pos"] = sdiv(L["target_pos"], L["used"], 1)
        L["destruction"] = round(L["destruction"], 1)
        out.append(L)
    out.sort(key=lambda L: (-L["score"], -L["destruction"], L["name"].lower()))
    return out


def mvp_key(L):
    """Desempate: puntos > destruccion > estrellas netas > ataques a TH superior
    > bases mas dificiles (posicion de mapa mas baja). Si todo empata, es empate real."""
    return (L["score"], round(L["destruction"], 1), L["new_stars"], L["hit_up"], -(L.get("avg_target_pos") or 99))


def summarize_war(war, W):
    lines = war_lines(war, W)
    ended = war["state"] == "warEnded"
    ranked = [L for L in lines if L["used"] > 0]
    ranked.sort(key=mvp_key, reverse=True)
    podium, mvps = [], []
    if ended and ranked:
        rank, prev = 0, None
        for L in ranked:
            k = mvp_key(L)
            if k != prev:
                rank, prev = rank + 1, k
            if rank > 3:
                break
            entry = {"tag": L["tag"], "name": L["name"], "score": L["score"], "rank": rank}
            podium.append(entry)
            if rank == 1:
                mvps.append(entry)

    c, o = war["clan"], war["opponent"]
    if not ended:
        result = "live"
    elif (c["stars"], c["destruction"]) > (o["stars"], o["destruction"]):
        result = "win"
    elif (c["stars"], c["destruction"]) < (o["stars"], o["destruction"]):
        result = "lose"
    else:
        result = "tie"
    return {
        "id": war["id"], "type": war["type"], "round": war.get("round"), "season": war["season"],
        "state": war["state"], "start": war.get("start"), "end": war.get("end"),
        "team_size": war.get("team_size"), "attacks_per_member": war.get("attacks_per_member"),
        "opponent": {"tag": o.get("tag"), "name": o.get("name")},
        "stars": c["stars"], "destruction": c["destruction"],
        "opp_stars": o["stars"], "opp_destruction": o["destruction"],
        "result": result, "mvp": mvps[0] if mvps else None, "mvps": mvps, "podium": podium,
        "lines": lines,
    }


# ------------------------------------------------------------- agregaciones
def new_agg(L):
    a = {k: 0 for k in SUM_KEYS}
    a.update(tag=L["tag"], name=L["name"], th=L.get("th"), wars=0, mvps=0)
    return a


def finish(a):
    u = a["used"]
    a["attack_rate"] = sdiv(a["used"] * 100, a["available"], 1)
    a["avg_stars"] = sdiv(a["stars"], u)
    a["three_rate"] = sdiv(a["three"] * 100, u, 1)
    a["avg_destruction"] = sdiv(a["destruction"], u, 1)
    a["new_per_attack"] = sdiv(a["new_stars"], u)
    a["hit_up_rate"] = sdiv(a["hit_up"] * 100, u, 1)
    a["avg_duration"] = sdiv(a["duration"], a["duration_n"], 0)
    a["def_avg_stars"] = sdiv(a["def_stars"], a["def_n"])
    a["avg_score"] = sdiv(a["score"], a["wars"], 1)
    a["score"] = round(a["score"], 1)
    a["destruction"] = round(a["destruction"], 1)
    return a


def aggregate(wars_out):
    """wars_out: guerras terminadas, en orden cronologico."""
    agg = {}
    for w in wars_out:
        mvp_tags = {m["tag"] for m in (w.get("mvps") or ([w["mvp"]] if w.get("mvp") else []))}
        for L in w["lines"]:
            a = agg.setdefault(L["tag"], new_agg(L))
            a["name"], a["th"] = L["name"], L.get("th") or a["th"]
            a["wars"] += 1
            for k in SUM_KEYS:
                a[k] += L[k]
            if L["tag"] in mvp_tags:
                a["mvps"] += 1
    res = [finish(a) for a in agg.values()]
    res.sort(key=lambda a: (-a["score"], a["name"].lower()))
    return res


def top_player(players):
    c = [p for p in players if p["used"] > 0]
    if not c:
        return None
    p = max(c, key=lambda p: (p["score"], p["destruction"], p["new_stars"], p["hit_up"]))
    return {"tag": p["tag"], "name": p["name"], "score": p["score"]}


def build_season(season, wars_out, roster, W, B, now_month):
    ended = sorted((w for w in wars_out if w["state"] == "warEnded"), key=lambda w: w["start"] or "")
    groups = {
        "all": ended,
        "war": [w for w in ended if w["type"] == "war"],
        "cwl": [w for w in ended if w["type"] == "cwl"],
    }
    players = {k: aggregate(v) for k, v in groups.items()}

    # jugadores del roster de CWL que aun no han jugado ninguna ronda
    have = {p["tag"] for p in players["cwl"]}
    for r in roster:
        if r["tag"] not in have:
            players["cwl"].append(finish(new_agg(r)))
    players["cwl"].sort(key=lambda a: (-a["score"], a["name"].lower()))

    cwl_rounds = len(groups["cwl"])
    mvp = {
        "war": top_player(players["war"]),
        "cwl": top_player(players["cwl"]),
        "overall": top_player(players["all"]),
        "war_final": season < now_month,
        "cwl_final": cwl_rounds >= 7,
    }

    rows = []
    for p in players["cwl"]:
        is_mvp = bool(mvp["cwl"] and mvp["cwl"]["tag"] == p["tag"])
        raw = (
            p["stars"] * B["per_star"]
            + p["three"] * B["per_three_star"]
            + p["mvps"] * B["per_round_mvp"]
            + (B["season_mvp"] if is_mvp else 0)
            - p["missed"] * B["per_missed_attack_penalty"]
        )
        eligible = p["wars"] >= B["min_rounds_played"]
        rows.append({
            "tag": p["tag"], "name": p["name"], "th": p["th"],
            "rounds_played": p["wars"], "rounds_total": cwl_rounds,
            "stars": p["stars"], "three": p["three"], "round_mvps": p["mvps"],
            "missed": p["missed"], "season_mvp": is_mvp,
            "eligible": eligible, "bonus": max(0, round(raw)) if eligible else 0,
        })
    rows.sort(key=lambda r: (-r["bonus"], r["name"].lower()))

    return {
        "players": players,
        "wars": sorted(wars_out, key=lambda w: w["start"] or "", reverse=True),
        "mvp": mvp,
        "cwl_rounds": cwl_rounds,
        "cwl_bonus": rows,
    }


# -------------------------------------------------------------------- main
def build_capital(data_dir):
    """Incursiones de la capital -> estructura lista para la pestaña Capital (o None si no hay datos)."""
    d = data_dir / "capital"
    recs = [load_json(p) for p in sorted(d.glob("*.json"))] if d.exists() else []
    if not recs:
        return None
    seasons = []
    for r in sorted(recs, key=lambda r: r.get("start") or "", reverse=True):
        ended = r.get("state") == "ended"
        mem = []
        for m in sorted(r.get("members", []), key=lambda m: (-m["looted"], m["name"].lower())):
            cap = (m.get("attack_limit") or 0) + (m.get("bonus_attack_limit") or 0)
            mem.append({"tag": m["tag"], "name": m["name"], "attacks": m["attacks"], "cap": cap,
                        "looted": m["looted"], "missed": max(0, cap - m["attacks"]) if ended else 0})
        best = max((m["looted"] for m in mem), default=0)
        mvps = [{"tag": m["tag"], "name": m["name"], "looted": m["looted"]} for m in mem if best > 0 and m["looted"] == best] if ended else []
        seasons.append({
            "id": r["id"], "state": r.get("state"), "start": r.get("start"), "end": r.get("end"),
            "month": (r.get("end") or r.get("start") or "")[:7],
            "total_loot": r.get("total_loot", 0), "raids_completed": r.get("raids_completed", 0),
            "total_attacks": r.get("total_attacks", 0), "districts_destroyed": r.get("districts_destroyed", 0),
            "offensive_reward": r.get("offensive_reward", 0), "defensive_reward": r.get("defensive_reward", 0),
            "medals": (r.get("offensive_reward") or 0) + (r.get("defensive_reward") or 0),
            "participants": sum(1 for m in mem if m["attacks"] > 0),
            "attacks_used": sum(m["attacks"] for m in mem), "attacks_cap": sum(m["cap"] for m in mem),
            "mvps": mvps, "members": mem,
        })
    contrib = None
    cf = data_dir / "capital_contrib.json"
    if cf.exists():
        c = load_json(cf)
        mem = sorted(c.get("members", []), key=lambda m: -m["contributed"])
        contrib = {"fetched": c.get("fetched"), "count": len(mem), "clan_members": c.get("clan_members", len(mem)),
                   "total": sum(m["contributed"] for m in mem), "members": mem}
    return {"generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "seasons": seasons, "contrib": contrib}


def write_if_changed(path, obj):
    """Escribe el JSON solo si cambio algo ademas de generated_at (evita commits vacios)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        try:
            old = json.loads(path.read_text(encoding="utf-8"))
            if {k: v for k, v in old.items() if k != "generated_at"} == {k: v for k, v in obj.items() if k != "generated_at"}:
                return False
        except Exception:
            pass
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return True


# Tiers del scouting: diferencia entre el TH maximo observado en el grupo y el promedio de TH de la muestra del clan.
SCOUT_TIERS = [("S", 0.5), ("A", 1.0), ("B", 1.5), ("C", 2.0), ("D", None)]   # D = todo lo que supere 2.0
SCOUT_SAMPLE = 15


def build_scout(data_dir):
    """Scouting CWL: promedio de TH de los mejores inscritos de cada clan del grupo y su tier (S-D).
    Metrica principal: promedio de TH de la muestra (top N inscritos; N = tamaño de alineacion si se conoce, si no 15).
    Desempate: cuantos de la muestra tienen el TH maximo observado en el grupo. Devuelve None si no hay datos."""
    d = data_dir / "scout"
    recs = [load_json(p) for p in sorted(d.glob("*.json"))] if d.exists() else []
    if not recs:
        return None
    seasons = []
    for r in sorted(recs, key=lambda r: r["season"], reverse=True):
        size = r.get("lineup_size")
        sample = size or SCOUT_SAMPLE
        group_max = max((m["th"] for c in r["clans"] for m in c["members"]), default=0)
        rows = []
        for c in r["clans"]:
            ths = sorted((m["th"] for m in c["members"]), reverse=True)
            top = ths[:sample]
            avg = sum(top) / len(top) if top else None
            info = c.get("info") or {}
            games = sum(info.get(k) or 0 for k in ("war_wins", "war_losses", "war_ties"))
            wr = (info.get("war_wins") or 0) / games if info.get("war_log_public") and games >= 10 else None
            hist = defaultdict(int)
            for t in top:
                hist[t] += 1
            gap = None if avg is None else group_max - avg
            tier = None
            if gap is not None:
                tier = next(k for k, lim in SCOUT_TIERS if lim is None or gap <= lim + 1e-9)
            rows.append({
                "tag": c["tag"], "name": c["name"], "badge": c.get("badge"), "level": c.get("level"),
                "is_us": c["tag"] == r.get("our_tag"), "roster": len(ths), "n_sample": len(top),
                "avg_top": None if avg is None else round(avg, 2), "max_count": sum(1 for t in top if t == group_max),
                "hist": sorted(hist.items(), reverse=True), "win_rate": None if wr is None else round(wr, 3),
                "war_wins": info.get("war_wins"), "war_league": info.get("war_league"), "points": info.get("points"),
                "war_log_public": info.get("war_log_public"), "tier": tier,
            })
        rows.sort(key=lambda x: (x["avg_top"] is None, -(x["avg_top"] or 0), -x["max_count"], x["name"].lower()))
        for i, x in enumerate(rows, 1):
            x["rank"] = i
        seasons.append({"season": r["season"], "state": r.get("state"), "fetched": r.get("fetched"), "sample": sample,
                        "sample_known": bool(size), "group_max_th": group_max, "clans": rows})
    return {"tiers": [[k, lim] for k, lim in SCOUT_TIERS], "seasons": seasons}


def build_history(data_dir):
    """Solo capturas reales, una por semana ISO (UTC). Las capturas antiguas (diarias) se reducen a la primera de cada semana."""
    p = data_dir / "history.json"
    if not p.exists():
        return None
    seen, out = set(), []
    for h in sorted(load_json(p), key=lambda h: h.get("taken") or h.get("date") or ""):
        if "week" not in h:
            y, w, _ = datetime.strptime(h["date"], "%Y-%m-%d").isocalendar()
            h = {"week": f"{y}-W{w:02d}", "taken": h["date"] + "T00:00:00Z", "points": h.get("points"), "members": h.get("members"),
                 "th_avg": h.get("th_avg"), "th_known": h.get("members")}
        if h["week"] not in seen:
            seen.add(h["week"]); out.append(h)
    return {"timezone": "UTC", "snapshots": out}


def build_lineup(data_dir):
    """Alineaciones de CWL de la liga mas reciente que tenga alguna guardada (preparacion, batalla o finalizada)."""
    for p in sorted((data_dir / "cwl").glob("*.json"), reverse=True):
        d = load_json(p)
        if d.get("lineups"):
            return {"season": d.get("season"), "published": d.get("rounds_published"), "total": d.get("rounds_total"),
                    "rounds": sorted(d["lineups"].values(), key=lambda r: r["round"])}
    return None


def _cwl_winner(a, b):
    if a["stars"] != b["stars"]:
        return a["tag"] if a["stars"] > b["stars"] else b["tag"]
    if a["destruction"] != b["destruction"]:
        return a["tag"] if a["destruction"] > b["destruction"] else b["tag"]
    return "tie"


def _cwl_table(clans, wars):
    """Clasificacion como la muestra el juego: estrellas (+10 por guerra ganada y terminada), desempate por destruccion total
    (suma de la destruccion de cada guerra x tamano del equipo)."""
    t = {c["tag"]: {"tag": c["tag"], "name": c["name"], "badge": c.get("badge"), "level": c.get("level"), "stars": 0, "destruction": 0.0,
                    "won": 0, "lost": 0, "tie": 0, "attacks": 0, "attacks_max": 0, "missed": 0, "played": 0} for c in clans}
    for w in wars:
        if w["state"] not in ("inWar", "warEnded"):
            continue
        win = _cwl_winner(w["a"], w["b"]) if w["state"] == "warEnded" else None
        for me in (w["a"], w["b"]):
            r = t.get(me["tag"])
            if not r:
                continue
            r["stars"] += me["stars"] + (10 if win == me["tag"] else 0)
            r["destruction"] += me["destruction"] * (w.get("team_size") or 0)
            r["attacks"] += me["attacks"]
            r["attacks_max"] += w.get("team_size") or 0
            if w["state"] == "warEnded":
                r["played"] += 1
                r["missed"] += max(0, (w.get("team_size") or 0) - me["attacks"])
                if win == "tie":
                    r["tie"] += 1
                elif win == me["tag"]:
                    r["won"] += 1
                else:
                    r["lost"] += 1
    rows = sorted(t.values(), key=lambda r: (-r["stars"], -r["destruction"]))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
        r["destruction"] = round(r["destruction"])
    return rows


def build_cwlgroup(data_dir):
    """Estado del grupo de CWL (los 8 clanes): clasificacion y resultado de cada guerra de cada ronda.
    Lee lo que archiva collect_intel en data/intel/<temporada>/ (group.json + wars/*.json)."""
    seasons = sorted(p for p in (data_dir / "intel").glob("*") if (p / "group.json").exists()) if (data_dir / "intel").exists() else []
    if not seasons:
        return None
    base = seasons[-1]
    g = load_json(base / "group.json")
    us = (g.get("our_tag") or "").upper()
    raw = {}
    for p in (base / "wars").glob("*.json"):
        w = load_json(p)
        raw[w.get("war_tag")] = w
    def side(s):
        return {"tag": s.get("tag"), "name": s.get("name"), "stars": s.get("stars") or 0, "destruction": s.get("destruction") or 0,
                "attacks": sum(len(m.get("attacks") or []) for m in s.get("members") or [])}
    rounds, wars = [], []
    for idx, tags in enumerate(g.get("rounds") or [], 1):
        rw = []
        for wt in tags:
            w = raw.get(wt)
            if not w:
                continue
            e = {"round": idx, "state": w.get("state"), "start": w.get("start"), "end": w.get("end"), "team_size": w.get("team_size"), "a": side(w["a"]), "b": side(w["b"])}
            if (e["b"]["tag"] or "").upper() == us:   # nuestro clan siempre a la izquierda
                e["a"], e["b"] = e["b"], e["a"]
            e["winner"] = _cwl_winner(e["a"], e["b"]) if e["state"] == "warEnded" else None
            rw.append(e)
            wars.append(e)
        rw.sort(key=lambda e: (e["a"]["tag"] or "").upper() != us)
        states = {e["state"] for e in rw}
        st = "pending" if not rw else "inWar" if "inWar" in states else "preparation" if "preparation" in states else "warEnded" if states == {"warEnded"} else rw[0]["state"]
        rounds.append({"round": idx, "state": st, "start": min((e["start"] for e in rw if e["start"]), default=None),
                       "end": max((e["end"] for e in rw if e["end"]), default=None), "wars": rw})
    table = _cwl_table(g.get("clans") or [], wars)
    return {"season": g.get("season"), "state": g.get("state"), "our_tag": g.get("our_tag"), "rounds_total": len(rounds),
            "rounds_done": sum(1 for r in rounds if r["state"] == "warEnded"), "table": table, "rounds": rounds,
            "updated": max((e.get("end") or "" for e in wars), default=None)}


def build_clan(data_dir):
    p = data_dir / "clan.json"
    return load_json(p) if p.exists() else None


ACT_DAYS = 30   # umbral por defecto (dias); se cambia con "inactivity_days" en config.json


def _parse_iso(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) if s else None


def build_activity(data_dir, now, days=ACT_DAYS):
    """Seguimiento de participacion de los miembros ACTUALES (clan.json) en tres modos: guerras, CWL y asaltos de la Capital.
    Por modo y jugador: ok (participo en los ultimos `days` dias), absent (estuvo alineado/listado y no uso ataques),
    nochance (el modo tuvo eventos pero el jugador no fue alineado) o nodata (el modo no tuvo eventos en la ventana).
    Nivel: activo (algun modo ok) · alerta (sin ok y algun absent) · insuficiente (nada que revisar). Sin consultas nuevas a la API."""
    cf = data_dir / "clan.json"
    if not cf.exists():
        return None
    clan = load_json(cf)
    since = now - timedelta(days=days)
    ev = {"war": [], "cwl": [], "capital": []}   # (fin, {tag: ataques usados})
    wd = data_dir / "wars"
    for p in sorted(wd.glob("*.json")) if wd.exists() else []:
        w = load_json(p)
        end = _parse_iso(w.get("end"))
        if w.get("state") == "warEnded" and end:
            ev["cwl" if w.get("type") == "cwl" else "war"].append((end, {m["tag"]: len(m.get("attacks") or []) for m in w["clan"]["members"]}))
    cd = data_dir / "capital"
    for p in sorted(cd.glob("*.json")) if cd.exists() else []:
        r = load_json(p)
        end = _parse_iso(r.get("end"))
        if r.get("state") == "ended" and end:
            ev["capital"].append((end, {m["tag"]: m.get("attacks") or 0 for m in r.get("members", [])}))
    ends = [e[0] for lst in ev.values() for e in lst]
    iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ") if d else None
    rows = []
    for m in clan.get("members", []):
        tag, modes, lasts = m["tag"], {}, []
        for mode, events in ev.items():
            in_win = [e for e in events if e[0] >= since]
            last = max((e[0] for e in events if e[1].get(tag, 0) > 0), default=None)
            if last and last >= since:
                status = "ok"
            elif any(tag in e[1] for e in in_win):
                status = "absent"
            elif in_win:
                status = "nochance"
            else:
                status = "nodata"
            if last:
                lasts.append((last, mode))
            modes[mode] = {"status": status, "last": iso(last), "events": len(in_win),
                           "listed": sum(1 for e in in_win if tag in e[1]), "used": sum(e[1].get(tag, 0) for e in in_win)}
        st = [v["status"] for v in modes.values()]
        level = "activo" if "ok" in st else ("alerta" if "absent" in st else "insuficiente")
        last_any = max(lasts) if lasts else None
        rows.append({"tag": tag, "name": m["name"], "role": m.get("role"), "th": m.get("th"), "modes": modes, "level": level,
                     "last": iso(last_any[0]) if last_any else None, "last_mode": last_any[1] if last_any else None,
                     "days_since": (now - last_any[0]).days if last_any else None})
    order = {"alerta": 0, "insuficiente": 1, "activo": 2}
    rows.sort(key=lambda r: (order[r["level"]], -(r["days_since"] if r["days_since"] is not None else 10 ** 6), r["name"].lower()))
    return {"generated_at": iso(now), "window_days": days, "clan_fetched": clan.get("fetched"),
            "coverage": {"war": sum(1 for e in ev["war"] if e[0] >= since), "cwl": sum(1 for e in ev["cwl"] if e[0] >= since),
                         "capital": sum(1 for e in ev["capital"] if e[0] >= since), "history_since": iso(min(ends)) if ends else None,
                         "full_window": bool(ends) and min(ends) <= since},
            "members": rows}


def side_out(out, name):
    return out.with_name(f"{name}.json" if out.name == "stats.json" else f"{name}_{out.stem}.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=str(ROOT / "data"))
    ap.add_argument("--out", default=str(ROOT / "docs" / "data" / "stats.json"))
    ap.add_argument("--config", default=str(ROOT / "config.json"))
    ap.add_argument("--now", default=None, help="fecha fija AAAA-MM-DDTHH:MM:SSZ (solo para la demo/pruebas)")
    args = ap.parse_args()

    cfg = load_json(args.config)
    W, B = cfg["mvp_weights"], cfg["cwl_bonus"]
    data_dir = Path(args.data_dir)

    wars_dir = data_dir / "wars"
    wars = [load_json(p) for p in sorted(wars_dir.glob("*.json"))] if wars_dir.exists() else []
    cwl_dir = data_dir / "cwl"
    # La API puede dar la temporada de CWL como "AAAA-MM-DD" (p. ej. "2026-12-01");
    # se agrupa todo por mes "AAAA-MM" para que guerras y liga del mismo mes salgan juntas.
    month = lambda s: str(s)[:7]
    rosters = defaultdict(list)
    if cwl_dir.exists():
        for p in cwl_dir.glob("*.json"):
            rosters[month(p.stem)].extend(load_json(p).get("roster", []))

    by_season = defaultdict(list)
    for w in wars:
        if w.get("season"):
            by_season[month(w["season"])].append(summarize_war(w, W))

    now = _parse_iso(args.now) if args.now else datetime.now(timezone.utc)
    now_month = now.strftime("%Y-%m")
    seasons = sorted(by_season, reverse=True)
    season_data = {s: build_season(s, by_season[s], rosters.get(s, []), W, B, now_month) for s in seasons}

    # historico: todas las temporadas juntas
    all_ended = sorted(
        (w for s in seasons for w in by_season[s] if w["state"] == "warEnded"),
        key=lambda w: w["start"] or "",
    )
    all_players = {
        "all": aggregate(all_ended),
        "war": aggregate([w for w in all_ended if w["type"] == "war"]),
        "cwl": aggregate([w for w in all_ended if w["type"] == "cwl"]),
    }
    cnt_war, cnt_cwl = defaultdict(int), defaultdict(int)
    for s in seasons:
        m = season_data[s]["mvp"]
        if m["war"] and m["war_final"]:
            cnt_war[m["war"]["tag"]] += 1
        if m["cwl"] and m["cwl_final"]:
            cnt_cwl[m["cwl"]["tag"]] += 1
    for plist in all_players.values():
        for p in plist:
            p["season_mvps_war"] = cnt_war.get(p["tag"], 0)
            p["season_mvps_cwl"] = cnt_cwl.get(p["tag"], 0)

    clan_name = cfg["clan_tag"]
    if wars:
        latest = max(wars, key=lambda w: w.get("start") or "")
        clan_name = latest["clan"].get("name") or clan_name

    body = {
        "clan": {"tag": cfg["clan_tag"], "name": clan_name},
        "weights": W,
        "bonus": B,
        "seasons": seasons,
        "data": season_data,
        "all_time": {"players": all_players},
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cap = build_capital(data_dir)
    if cap is not None:
        cap_out = out.with_name("capital.json" if out.name == "stats.json" else f"capital_{out.stem}.json")
        if write_if_changed(cap_out, cap):
            print(f"Capital: {len(cap['seasons'])} temporada(s) de incursion escritas en {cap_out}.")
    for nm, obj in (("scout", build_scout(data_dir)), ("clan", build_clan(data_dir)), ("historial", build_history(data_dir)), ("lineup", build_lineup(data_dir)), ("cwlgroup", build_cwlgroup(data_dir)), ("actividad", build_activity(data_dir, now, cfg.get("inactivity_days", ACT_DAYS)))):
        if obj is not None and write_if_changed(side_out(out, nm), obj):
            print(f"{nm}: datos escritos en {side_out(out, nm)}.")
    if out.exists():
        prev = load_json(out)
        prev.pop("generated_at", None)
        if prev == body:
            print("Sin cambios en las estadisticas.")
            return
    body["generated_at"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    out.write_text(json.dumps(body, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Estadisticas escritas en {out} ({len(wars)} guerras/rondas, {len(seasons)} temporada(s)).")


if __name__ == "__main__":
    main()
