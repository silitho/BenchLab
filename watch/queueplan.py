"""When will the queued tests be done? Recomputed from the files; guesses are marked as such."""

import json
import os
import re
import time

import analysis
from i18n import Dec, Msg

MOVES = 70  # a typical game, for comparing time controls


def per_side(base, inc):
    """Seconds one side has in a typical game."""
    return base + inc * MOVES


def parse_tc(text):
    try:
        base, inc = text.split("+")
        return float(base), float(inc)
    except (AttributeError, ValueError):
        return None, None


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def prepared(root, folder):
    """Settings of a run that is set up below `folder` but may not have played yet."""
    best = None
    for path, dirs, files in os.walk(os.path.join(root, folder)):
        dirs[:] = [d for d in dirs if d not in ("build", "src", "external", "tests", "web", "website", "docs")
                   and not d.startswith(".") and "fehlstart" not in d]
        for name in ("state.json", "config.json"):
            if name in files:
                cfg = read_json(os.path.join(path, name))
                if cfg and cfg.get("engines") and cfg.get("rounds"):
                    stamp = os.path.getmtime(os.path.join(path, name))
                    if not best or stamp > best[0]:
                        best = (stamp, cfg)
    if not best:
        return {}
    cfg = best[1]
    tc = cfg["engines"][0].get("limit", {}).get("tc", {})
    sprt = cfg.get("sprt") or {}
    out = {"games": analysis.planned_games(cfg), "concurrency": cfg.get("concurrency"),
           "adjudication": bool((cfg.get("draw") or {}).get("enabled")), "sprt": bool(sprt.get("enabled"))}
    if tc.get("time"):
        out["tc"] = "%g+%g" % (tc["time"] / 1000, tc.get("increment", 0) / 1000)
    return out


def estimate(spec, references):
    """(minutes, is it only an estimate, where it comes from) for a match that has not started."""
    games, conc = spec.get("games"), spec.get("concurrency")
    base, inc = parse_tc(spec.get("tc"))
    if not games or not conc or base is None:
        return None, True, Msg("Partienzahl, Bedenkzeit oder gleichzeitige Partien nicht bekannt")
    want = per_side(base, inc)
    usable = [r for r in references if r["timing"].get("seconds_per_game") and r["timing"].get("base")]
    if not usable:
        return None, True, Msg("kein früherer Lauf mit gemessenem Tempo")

    def distance(r):
        t = r["timing"]
        other = per_side(t["base"], t["inc"])
        return (abs(other / want - 1), t.get("adjudication") != spec.get("adjudication", True), -r["changed"])
    ref = min(usable, key=distance)
    t = ref["timing"]
    seconds = t["seconds_per_game"] * want / per_side(t["base"], t["inc"])
    same = abs(per_side(t["base"], t["inc"]) - want) < 0.01
    source = "gemessen in" if same else "hochgerechnet aus"
    basis = Msg("%d Partien, %s s + %s s, %d gleichzeitig; %s s je Partie " + source + " „%s“ (%s s + %s s)",
                games, Dec("%g", base), Dec("%g", inc), conc, Dec("%.1f", seconds), ref["id"].split("/")[-1],
                Dec("%g", t["base"]), Dec("%g", t["inc"]))
    return games * seconds / conc / 60, True, basis


def estimate_go(spec, games, references):
    """estimate() for a Go match: from the time per move measured in other Go matches, those on the
    same board first; without any, the most the time control allows."""
    size, conc = spec.get("size"), spec.get("concurrency") or 1
    if not games:
        return None, True, Msg("Partienzahl nicht bekannt")
    usable = [r for r in references if r.get("go") and r.get("per_game")]
    if usable:
        ref = min(usable, key=lambda r: (r.get("size") != size, -r["changed"]))
        seconds = ref["per_game"]
        if size and ref.get("size") and ref["size"] != size:
            seconds *= (size / ref["size"]) ** 2  # longer games on a larger board
        basis = Msg("%d Partien, %d gleichzeitig; %s s je Partie, gemessen in „%s“", games, conc,
                    Dec("%.1f", seconds), ref.get("title") or ref["id"].split("/")[-1])
    elif spec.get("time"):
        main, period, stones = spec["time"]
        half = (size or 9) ** 2 / 2  # moves of one side
        seconds = 2 * (main + (half * period / stones if stones else 0))
        basis = Msg("%d Partien, %d gleichzeitig; höchstens, was die Bedenkzeit erlaubt", games, conc)
    else:
        return None, True, Msg("noch kein Go-Lauf mit gemessenen Zugzeiten")
    return games * seconds / conc / 60, True, basis


def belongs(run_id, folder):
    return bool(folder) and (run_id == folder or run_id.startswith(folder + "/")) and "fehlstart" not in run_id


def played(run):
    return run.get("played", run["stats"]["games"])


def decided(run):
    if run.get("verdict") is not None:  # a Go match that sigo-match has ended
        return True
    s = run.get("sprt")
    if s and s.get("llr") is not None and (s["llr"] >= s["upper"] or s["llr"] <= s["lower"]):
        return True
    return bool(run.get("total")) and played(run) >= run["total"]


TICKET = r"(?<![a-z])[a-z]{2,5}-\d{2,5}"


def ticket(*texts, pattern=None):
    m = re.search(pattern or TICKET, " ".join(t for t in texts if t), re.I)
    return m and m.group(0).lower().replace("-", "")


def automatic(entries, runs, waiting):
    """Puts matches on the list that nobody entered by hand, and finds the folder of a
    hand entry without one by its ticket number."""
    entries = [dict(e, source=i) for i, e in enumerate(entries)]
    known = {r["id"]: r for r in waiting}
    known.update(runs)
    for e in entries:  # an entry that names only a folder, as the reordering writes it
        if e.get("folder") and not e.get("title"):
            run = known.get(e["folder"]) or {}
            e["title"] = run.get("title") or e["folder"].rstrip("/").split("/")[-1]
            e["text"] = e.get("text") or run.get("text") or Msg("Automatisch aus dem Testordner erkannt.")
    free = [r for r in list(runs.values()) + waiting
            if "fehlstart" not in r["id"] and not any(belongs(r["id"], e.get("folder")) for e in entries)]
    ids = set()
    free = [r for r in free if not (r["id"] in ids or ids.add(r["id"]))]
    for entry in entries:
        number = not entry.get("folder") and not entry.get("done") and ticket(entry.get("title"))
        for run in free:
            fresh = run.get("running") or "created" in run
            if number and fresh and ticket(run.get("title"), run["id"]) == number:
                entry["folder"] = run["id"]
                free.remove(run)
                break

    def entry(run):
        return {"folder": run["id"], "title": run.get("title") or run["id"].split("/")[-1],
                "text": run.get("text") or Msg("Automatisch aus dem Testordner erkannt.")}
    now = time.time()
    done = sorted((r for r in free if not r.get("running") and r.get("stats", {}).get("games")
                   and now - r.get("changed", 0) < 86400), key=lambda r: r["changed"])
    return ([entry(r) for r in done] + [entry(r) for r in free if r.get("running")] + entries
            + [entry(r) for r in free if "created" in r])


def reorder(items, entries, key, step):
    """The entries of the queue file after moving the waiting test `key` one place up (-1) or down (1),
    or further; a step beyond an end stops there (ME-872: to the top, to the end). None if it cannot move. `items` are those of plan(), `entries` those of the file."""
    waiting = [i for i in items if i.get("movable")]
    at = next((n for n, i in enumerate(waiting) if i["key"] == key), None)
    to = None if at is None else max(0, min(len(waiting) - 1, at + step))
    if to is None or to == at:
        return None
    waiting.insert(to, waiting.pop(at))
    moved = {i["source"] for i in waiting if i["source"] is not None}
    # Running and finished entries keep their order in front; the waiting ones follow as shown.
    return [e for n, e in enumerate(entries) if n not in moved] + \
        [entries[i["source"]] if i["source"] is not None else {"folder": i["folder"]} for i in waiting]


def optimization(b, spec, references, now):
    """The part of a queue item that comes from a Bayesian optimization. It plays no match and leaves
    no PGN, only its process and its state file."""
    total = b.get("total_games") or spec.get("games")
    item = {"games": b["games"], "total_games": total, "at_latest": False}
    if not b["running"]:
        if total and b["games"] < total:
            left, guess, basis = estimate(dict(spec, games=total - b["games"]), references)
            item.update(state="angehalten", remaining_minutes=left, estimate=guess, basis=basis)
        else:
            item.update(state="erledigt", remaining_minutes=0, basis=Msg("tatsächlich, aus dem Testordner"))
        return item
    item.update(state="läuft", start=now - b["elapsed"], estimate=True)
    if spec.get("minutes"):
        left = spec["minutes"] * max(0, 1 - b["games"] / total)
        basis = Msg("Dauer nicht festgelegt, von Hand angesetzt")
    elif b["iteration"]:
        left = b["elapsed"] / b["iteration"] * max(0, b["total"] - b["iteration"]) / 60
        basis = Msg("bisheriges Tempo der Abstimmung")
    else:
        left, _, basis = estimate(dict(spec, games=total), references)
    item.update(remaining_minutes=left, basis=basis)
    return item


def plan(queue, root, live, history, measuring, waiting=(), tunings=(), optimizing=()):
    """queue: the hand-written file or None; live: summaries of the shown runs; history: those of
    all runs; waiting: runs set up but not started; tunings: SPSA runs; optimizing: Bayesian ones."""
    now = time.time()
    queue = queue or {"items": [], "changed": None}
    runs = {r["id"]: r for r in history if not r.get("pending")}
    runs.update({r["id"]: r for r in live})
    references = [r for r in runs.values() if r.get("timing") and "fehlstart" not in r["id"]]
    entries = automatic(queue.get("items", []), runs, list(waiting))
    items, matched = [], []
    for entry in entries:
        folder = entry.get("folder")
        own = [r for r in runs.values() if belongs(r["id"], folder)]
        own.sort(key=lambda r: (bool(r.get("running")), r["changed"]))
        matched.append(own[-1] if own else None)
    for i, (entry, run) in enumerate(zip(entries, matched)):
        item = {k: entry.get(k) for k in ("title", "text", "folder", "code", "note", "source")}
        later = any(m and (m.get("running") or played(m)) for m in matched[i + 1:])
        spec = dict(entry.get("plan") or {})
        folder = entry.get("folder")
        if entry.get("folder"):
            spec.update({k: v for k, v in prepared(root, entry["folder"]).items() if v is not None})
        if run and played(run) or run and run.get("running"):
            t = run.get("timing") or {}
            item.update(games=played(run), total_games=run.get("total"), start=t.get("started"),
                        at_latest=bool(run.get("sprt") or run.get("sprt_on")))
            if run.get("running") or not (decided(run) or later):
                item["state"] = "läuft" if run.get("running") else "angehalten"
                pace = run.get("pace") or {}
                left = pace.get("remaining_minutes")
                # A rate from the first few games swings widely; until then earlier runs are the better guide.
                if run.get("go") and run.get("total") and (left is None or played(run) < 10):
                    own = run if run.get("per_game") else None
                    minutes, _, basis = estimate_go({"size": run.get("size"), "concurrency": run.get("concurrency")},
                                                    run["total"] - played(run), [own] if own else references)
                    left, item["estimate"], item["basis"] = minutes, True, basis
                elif not run.get("go") and (left is None or played(run) < 100) and run.get("total"):
                    minutes, _, basis = estimate(dict(spec, games=run["total"] - played(run)), references)
                    left, item["estimate"], item["basis"] = minutes, True, basis
                else:
                    item["basis"] = Msg("gemessenes Tempo: %s Partien je Minute (%s)",
                                        Dec("%s", pace.get("per_minute")), pace.get("basis"))
                item["remaining_minutes"] = left
            else:
                item.update(state="erledigt", remaining_minutes=0, at_latest=False, end=t.get("ended"))
                if t.get("started") and t.get("ended") and not t.get("resumed"):
                    item["total_minutes"] = (t["ended"] - t["started"]) / 60
                    item["basis"] = Msg("tatsächlich, aus dem Testordner")
                else:
                    item["basis"] = Msg("Dauer nicht erkennbar (unterbrochen oder ohne Zeitstempel)")
        elif not entry.get("done") and any(belongs(b["folder"], folder) for b in optimizing):
            own = [b for b in optimizing if belongs(b["folder"], folder)]
            item.update(optimization(max(own, key=lambda b: b["running"]), spec, references, now))
        elif entry.get("done"):
            item.update(state="erledigt", remaining_minutes=0, total_minutes=entry.get("actual_minutes"),
                        basis=Msg("von Hand als erledigt eingetragen"))
        # matches may change places; they leave a folder anyway. A run that is set up and waits has not
        # happened, whatever runs behind it (ME-880): a Go match names no rounds to tell it by.
        elif later and not spec.get("games") and not any(belongs(w["id"], folder) for w in waiting):
            item.update(state="vermutlich erledigt", remaining_minutes=0,
                        basis=Msg("ein späterer Test läuft schon; hier liegt kein Testordner vor"))
        else:
            item["state"] = "läuft" if measuring and spec.get("kind") == "bench" else "geplant"
            go = next((w["go"] for w in waiting if w["id"] == folder and w.get("go")), None)
            item["at_latest"] = bool(go["sprt"] if go else spec.get("sprt"))
            item["earliest"] = bool(entry.get("not_before"))
            item["total_games"] = go["games"] if go else spec.get("games")
            if spec.get("minutes"):
                minutes, guess, basis = spec["minutes"], True, Msg("Dauer nicht festgelegt, von Hand angesetzt")
            elif go:
                minutes, guess, basis = estimate_go(go, go["games"], references)
            else:
                minutes, guess, basis = estimate(spec, references)
            item.update(total_minutes=minutes, remaining_minutes=minutes, estimate=guess,
                        basis=Msg("%s; %s", basis, entry["assumption"]) if entry.get("assumption") else basis)
        item["key"] = entry.get("folder") or entry.get("title")
        item["movable"] = item["state"] in ("geplant", "angehalten")
        items.append(item)
    for t in tunings:
        if t["running"]:
            items.insert(0, {"title": Msg("Parameter-Abstimmung (SPSA) %s", t["id"].split("/")[-1]), "state": "läuft",
                             "text": Msg("Iteration %d von %d.", t["iteration"], t["total"]),
                             "remaining_minutes": t["remaining_minutes"], "estimate": True,
                             "basis": Msg("bisheriges Tempo der Abstimmung"), "game": "go" if t.get("go") else "chess"})
    for b in optimizing:
        if b["running"] and not any(belongs(b["folder"], e.get("folder")) for e in entries):
            item = {"title": Msg("Bayes-Optimierung %s", b["id"].split("/")[-1]),
                    "text": Msg("Iteration %d von %d.", b["iteration"], b["total"])}
            item.update(optimization(b, {}, references, now))
            item.update(key=item["title"], movable=False, game="go" if b.get("go") else "chess")
            items.insert(0, item)
    if not items:
        return None

    cursor, unknown = now, False
    for item in sorted(items, key=lambda x: x["state"] != "läuft"):
        left = item.get("remaining_minutes")
        if item["state"] in ("erledigt", "vermutlich erledigt"):
            continue
        if left is None:
            unknown = True
            continue
        if item["state"] == "geplant":
            item["start"] = None if unknown else round(cursor)
        cursor += 60 * left
        item["end"] = None if unknown else round(cursor)
        if item["state"] != "geplant" and item.get("start"):
            item["total_minutes"] = (cursor - item["start"]) / 60
        elif item["state"] != "geplant" and item.get("total_minutes") is None and item.get("total_games"):
            # no time of the start (a Go match by hand, or stopped): the whole from the share left
            share = 1 - (item.get("games") or 0) / item["total_games"]
            if share > 0:
                item["total_minutes"] = left / share
    for item in items:
        for key in ("total_minutes", "remaining_minutes"):
            if item.get(key) is not None:
                item[key] = round(item[key])
    open_items = [x for x in items if x["state"] not in ("erledigt", "vermutlich erledigt")]
    total = {"items": len(open_items), "unknown": sum(x.get("remaining_minutes") is None for x in open_items),
             "remaining_minutes": sum(x.get("remaining_minutes") or 0 for x in open_items),
             "total_minutes": sum(x.get("total_minutes") or 0 for x in open_items),
             "end": None if unknown or not open_items else round(cursor),
             "at_latest": any(x.get("at_latest") for x in open_items),
             "estimate": any(x.get("estimate") for x in open_items)}
    return {"items": items, "total": total, "changed": queue.get("changed")}
