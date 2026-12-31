"""Draw and scoring of knockout and Swiss tournaments (SPEC KO, SWISS). No files and no engines here:
progress() takes the plan and the finished games and says who meets whom, who leads and which games
are still to be played, so that the same results always give the same draw.

The plan: {"kind": "knockout" or "swiss", "seeds": [player ids, best seed first], "games": games per
match or pairing, "rounds": rounds of a Swiss tournament}.
The results: {(round, match, game): (white, black, "1-0", "0-1" or "1/2-1/2")}, all counted from 1."""

POINTS = {"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}
EXTRA = 3  # pairs of games a tied knockout match can get on top


def swiss_rounds_limit(players):
    return players - 1


def bracket_size(players):
    size = 1
    while size < players:
        size *= 2
    return size


def bracket(players):
    """Seed numbers (from 1) in the order of the first round: 1 meets the last, 1 and 2 only in the final."""
    order = [1]
    while len(order) < bracket_size(players):
        n = 2 * len(order)
        order = [x for seed in order for x in (seed, n + 1 - seed)]
    return order


def round_name(matches):
    return {1: "Final", 2: "Semifinals", 4: "Quarterfinals"}.get(matches, "Round of %d" % (2 * matches))


def planned_games(plan):
    """All games without tie-breaks (SPEC KO-6)."""
    n = len(plan["seeds"])
    if plan["kind"] == "knockout":
        return (n - 1) * plan["games"]
    return plan["rounds"] * (n // 2) * plan["games"]


def score(games, player):
    """Points of the player in these finished games."""
    out = 0.0
    for g in games:
        if g["result"]:
            out += POINTS[g["result"]] if g["white"] == player else 1 - POINTS[g["result"]]
    return out


def game_entry(results, key, white, black):
    """One game of a match: as planned, or as it was played."""
    found = results.get(key)
    if found:
        white, black, result = found
    else:
        result = None
    return {"g": key[2], "white": white, "black": black, "result": result}


def knockout(plan, results):
    seeds, per = plan["seeds"], plan["games"]
    size = bracket_size(len(seeds))
    slots = [seeds[s - 1] if s <= len(seeds) else None for s in bracket(len(seeds))]
    rank = {p: i for i, p in enumerate(seeds)}
    rounds, number, pending = [], 0, []
    count = size // 2
    while count:
        matches, winners = [], []
        for m in range(1, count + 1):
            a, b = slots[2 * m - 2], slots[2 * m - 1]
            match = {"m": m, "a": a, "b": b, "games": [], "score": [0.0, 0.0], "winner": None, "by": None}
            if rounds or (a and b):  # first-round byes are not matches
                number += 1
            if a and b:
                if rank[b] < rank[a]:
                    a, b = match["a"], match["b"] = b, a
                wanted = per
                while True:
                    games = [game_entry(results, (len(rounds) + 1, m, g), *((a, b) if g % 2 else (b, a)))
                             for g in range(1, wanted + 1)]
                    for g in games:
                        g["opening"] = (number - 1) * (per // 2 + EXTRA) + (g["g"] - 1) // 2
                    match["games"] = games
                    match["score"] = [score(games, a), score(games, b)]
                    open_games = [g for g in games if not g["result"]]
                    if open_games:
                        pending += [(len(rounds) + 1, m, g["g"], g["white"], g["black"], g["opening"])
                                    for g in open_games]
                        break
                    if match["score"][0] != match["score"][1]:
                        match["winner"] = a if match["score"][0] > match["score"][1] else b
                        match["by"] = "tiebreak" if wanted > per else "games"
                        break
                    if wanted >= per + 2 * EXTRA:
                        match["winner"], match["by"] = a, "seed"
                        break
                    wanted += 2
            elif not rounds and (a or b):
                match["winner"], match["by"] = a or b, "bye"
            matches.append(match)
            winners.append(match["winner"])
        rounds.append({"r": len(rounds) + 1, "name": round_name(count), "matches": matches})
        if None in winners:  # later rounds are not drawn yet
            while count > 1:
                count //= 2
                rounds.append({"r": len(rounds) + 1, "name": round_name(count),
                               "matches": [{"m": m, "a": None, "b": None, "games": [], "score": [0.0, 0.0],
                                            "winner": None, "by": None} for m in range(1, count + 1)]})
                if len(rounds) == 2:  # who is through already can be shown in the next round
                    for match in rounds[1]["matches"]:
                        i = 2 * match["m"] - 2
                        match["a"], match["b"] = winners[i], winners[i + 1]
            break
        slots, count = winners, count // 2
    winner = rounds[-1]["matches"][0]["winner"]
    return {"rounds": rounds, "pending": pending, "winner": winner, "done": winner is not None, "early": None,
            "table": []}


def standings(plan, played, byes):
    """Rows of a Swiss tournament in the order of SPEC SWISS-5. played: [finished game], byes: {player}."""
    rank = {p: i for i, p in enumerate(plan["seeds"])}
    rows = {p: {"id": p, "points": 0.0, "games": 0, "wins": 0, "draws": 0, "losses": 0} for p in plan["seeds"]}
    met = {p: set() for p in plan["seeds"]}
    for g in played:
        white, black, points = g["white"], g["black"], POINTS[g["result"]]
        for side, other, own in ((white, black, points), (black, white, 1 - points)):
            row = rows[side]
            row["points"] += own
            row["games"] += 1
            row["wins" if own == 1 else "draws" if own == 0.5 else "losses"] += 1
            met[side].add(other)
    for p, times in byes.items():
        rows[p]["points"] += times * plan["games"]
    for p, row in rows.items():
        row["buchholz"] = sum(rows[o]["points"] for o in met[p])
        row["sb"] = 0.0
    for g in played:
        points = POINTS[g["result"]]
        rows[g["white"]]["sb"] += points * rows[g["black"]]["points"]
        rows[g["black"]]["sb"] += (1 - points) * rows[g["white"]]["points"]
    names = plan.get("names") or {}
    return sorted(rows.values(), key=lambda r: (-r["points"], -r["buchholz"], -r["sb"], -r["wins"],
                                                names.get(r["id"], r["id"]).lower(), rank[r["id"]]))


def perfect(players, allowed):
    """Whether all these players can be paired with allowed(a, b) (Edmonds' blossom algorithm)."""
    if len(players) % 2:
        return False
    n = len(players)
    edges = [[j for j in range(n) if j != i and allowed(players[i], players[j])] for i in range(n)]
    mate = [None] * n

    def augment(root):
        parent, base = [None] * n, list(range(n))
        even, queue = {root}, [root]

        def ancestor(a, b):
            seen = set()
            while True:
                a = base[a]
                seen.add(a)
                if mate[a] is None:
                    break
                a = parent[mate[a]]
            while base[b] not in seen:
                b = parent[mate[base[b]]]
            return base[b]

        def mark(v, stem, child, blossom):
            while base[v] != stem:
                blossom.update((base[v], base[mate[v]]))
                parent[v] = child
                child = mate[v]
                v = parent[mate[v]]

        for v in queue:  # grows while it is read
            for to in edges[v]:
                if base[v] == base[to] or mate[v] == to:
                    continue
                if to == root or mate[to] is not None and parent[mate[to]] is not None:
                    stem, blossom = ancestor(v, to), set()
                    mark(v, stem, to, blossom)
                    mark(to, stem, v, blossom)
                    for i in range(n):
                        if base[i] in blossom:
                            base[i] = stem
                            if i not in even:
                                even.add(i)
                                queue.append(i)
                elif parent[to] is None:
                    parent[to] = v
                    if mate[to] is None:
                        while to is not None:
                            before = parent[to]
                            after = mate[before]
                            mate[to], mate[before] = before, to
                            to = after
                        return True
                    even.add(mate[to])
                    queue.append(mate[to])
        return False

    return all(mate[i] is not None or augment(i) for i in range(n))


def pairings(players, points, met, colours, strict):
    """Pairs of the players (given by seed order), or None if no round without a rematch exists.
    points: {player: points}, met: {player: set of opponents}. Within equal points the upper half plays
    the lower half, moving a player down where needed; if strict, two engines that must both have the
    same colour are not paired."""
    def due(p):
        last = colours.get(p, [])[-2:]
        return ("b" if last[0] == "w" else "w") if len(last) == 2 and last[0] == last[1] else None

    def allowed(a, b):
        return b not in met[a] and not (strict and due(a) and due(a) == due(b))

    rest = sorted(players, key=lambda p: (-points[p], players.index(p)))
    if not perfect(rest, allowed):
        return None
    pairs = []
    while rest:
        first = rest[0]
        group = [p for p in rest if points[p] == points[first]]
        half = max(1, len(group) // 2)
        # the partner of the other half first, then the rest of the group, then the groups below
        for other in group[half:] + group[1:half][::-1] + rest[len(group):]:
            left = [p for p in rest[1:] if p != other]
            if allowed(first, other) and perfect(left, allowed):
                pairs.append((first, other))
                rest = left
                break
    return pairs


def colour(a, b, board, colours):
    """(white, black) for a pairing of one game (SPEC SWISS-3); a is the higher seed."""
    had = {p: colours.get(p, []) for p in (a, b)}
    for p, other in ((a, b), (b, a)):
        last = had[p][-2:]
        if len(last) == 2 and last[0] == last[1] and had[other][-2:] != last:
            return (other, p) if last[0] == "w" else (p, other)
    whites = {p: had[p].count("w") - had[p].count("b") for p in (a, b)}
    if whites[a] != whites[b]:
        return (a, b) if whites[a] < whites[b] else (b, a)
    if had[a]:  # equal: the higher seed alternates
        return (b, a) if had[a][-1] == "w" else (a, b)
    return (a, b) if board % 2 else (b, a)


def swiss(plan, results):
    seeds, per = plan["seeds"], plan["games"]
    rank = {p: i for i, p in enumerate(seeds)}
    played, byes, met, colours = [], {}, {p: set() for p in seeds}, {}
    rounds, pending, early = [], [], None
    for r in range(1, plan["rounds"] + 1):
        table = standings(plan, played, byes)
        players, bye = list(seeds), None
        if len(players) % 2:
            # the lowest placed without a bye so far sits out
            bye = next((row["id"] for row in reversed(table) if row["id"] not in byes), table[-1]["id"])
            players.remove(bye)
        points = {row["id"]: row["points"] for row in table}
        pairs = (pairings(players, points, met, colours, True) if per == 1 else None) \
            or pairings(players, points, met, colours, False)
        if pairs is None:
            early = "No further round without a rematch: the tournament ends after round %d" % (r - 1)
            break
        boards = []
        pairs = sorted((tuple(sorted(pair, key=rank.get)) for pair in pairs),
                       key=lambda pair: (-max(points[pair[0]], points[pair[1]]), -min(points[pair[0]], points[pair[1]]),
                                         rank[pair[0]]))
        complete = True
        for board, (a, b) in enumerate(pairs, 1):
            first = colour(a, b, board, colours) if per == 1 else (a, b)
            games = [game_entry(results, (r, board, g), *(first if g % 2 else first[::-1])) for g in range(1, per + 1)]
            start = ((r - 1) * (len(seeds) // 2) + board - 1) * ((per + 1) // 2)
            for g in games:
                g["opening"] = start + (g["g"] - 1) // 2
            open_games = [g for g in games if not g["result"]]
            pending += [(r, board, g["g"], g["white"], g["black"], g["opening"]) for g in open_games]
            complete = complete and not open_games
            white, black = games[0]["white"], games[0]["black"]
            boards.append({"m": board, "a": white, "b": black, "games": games,
                           "score": [score(games, white), score(games, black)],
                           "winner": None, "by": None})
        rounds.append({"r": r, "name": "Round %d" % r, "matches": boards, "bye": bye})
        for match in boards:
            for g in match["games"]:
                if g["result"]:
                    played.append(g)
        if not complete:
            break
        if bye:
            byes[bye] = byes.get(bye, 0) + 1
        for match in boards:
            a, b = match["a"], match["b"]
            met[a].add(b)
            met[b].add(a)
            for g in match["games"]:
                colours.setdefault(g["white"], []).append("w")
                colours.setdefault(g["black"], []).append("b")
    table = standings(plan, played, byes)
    done = not pending and (early is not None or len(rounds) == plan["rounds"])
    return {"rounds": rounds, "pending": pending, "winner": table[0]["id"] if done else None, "done": done,
            "early": early, "table": table}


def progress(plan, results):
    return (knockout if plan["kind"] == "knockout" else swiss)(plan, results)
