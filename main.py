#!/usr/bin/env python3
"""Undervisited Radar: rank Roblox experiences by predicted next-week breakout.

Physics-style projector.  For every eligible game (under 25,000 total
visits) the recent daily visits give two things:

* a robust recent level -- the last guarded day's value, where each day is
  capped at twice the window median so a single spike day cannot carry the
  level on its own;
* an exponential growth rate -- the log-slope of daily visits over the
  days since release, adjusted by staying power (favourite share and
  average session length, both capped) and by the week's own drift.

Very new launches (four days old or less) get their own branch: with only
a few days of history the slope is noise, so their rate comes from the
staying-power signals alone.

The week itself is read off the median slope of the eligible games.  A
median slope at or below the dead line means a week where nothing breaks
out, so the answer is the empty list.  Otherwise a viral week picks ten,
a normal week five, a quiet week three -- and every pick must clear a
projected-breakout bar that is strictest in quiet weeks.  Picks are
ranked by their projected breakout fraction (projected total over the
100,000 target) modulated by the slope shrunk toward the week's median,
so a sustained grower outranks a one-spike look-alike with the same
projection.
In a quiet or normal week a new launch's few days of history make its
projection a lottery ticket, so established games rank first and new
launches only fill leftover slots; in a viral week launches genuinely
break out in numbers, so they mix in on equal footing.

Reads every /input/<id>.in snapshot, writes /output/<id>.out as JSON
{"ranked": [...]}.  Standard library only, offline, deterministic.
"""

import json
import math
import os

# --- calibrated constants (fitted on the 12 public practice weeks) --------
NEW_AGE = 4                    # new-launch branch: age <= this many days
NEW_BASE = -0.01563972558498071
NEW_FAV = 2.070380732247962
NEW_SESS = 0.0061086683454125434
G0 = 0.02149745313279596        # base daily growth
G1 = 0.7867701659744908         # weight on the log-slope
G_WEEK = 1.368929618431923      # weight on the week's median slope
G_FAV = 0.5601951663583429      # weight on capped favourite share
G_SESS = 0.0676142812557598     # weight on capped session length (scaled)
GMIN = -0.0052179506473071235   # growth clamp, low end
GMAX = 0.2166343242374193       # growth clamp, high end
DECAY = 1.0                    # age decay on the slope (1.0 = none)
FAV_CAP = 0.08                 # favourite share is capped here
SESS_CAP = 20.0                # session minutes are capped here
SHRINK_K = 8.0                 # shrink weight toward the median slope
WM_DEAD = -0.013312359115981493  # median slope <= this: nothing breaks out
WM_VIRAL = 0.02244819651816719   # median slope >= this: viral week
WM_NORMAL = 0.006381239662504172  # median slope >= this: normal week
K_NORMAL = 5                   # picks in a normal week
K_QUIET = 3                    # picks in a quiet week
K_VIRAL = 10                   # picks in a viral week
T_VIRAL = 0.4202565085657901    # projected-breakout bar, viral week
T_NORMAL = 0.6029015661320989   # projected-breakout bar, normal week
T_QUIET = 0.68931776672069      # projected-breakout bar, quiet week

ELIGIBLE_MAX = 25000           # a game must be under this many visits
BREAKOUT_TARGET = 100000       # ... and is expected to pass this many
HORIZON_DAYS = 30              # ... within this many days after snapshot


def median(values):
    """Median of a non-empty list of numbers."""
    ordered = sorted(values)
    n = len(ordered)
    mid = n // 2
    if n % 2:
        return ordered[mid]
    return 0.5 * (ordered[mid - 1] + ordered[mid])


def log_slope(days):
    """Least-squares slope of log(daily visits) over the days with visits.

    Days with zero visits carry no log, so they are skipped.  Returns
    (slope, number of points used); with fewer than two points the slope
    is 0.0.
    """
    pts = [(i, math.log(v)) for i, v in enumerate(days) if v > 0]
    if len(pts) < 2:
        return 0.0, len(pts)
    n = len(pts)
    sx = sum(p[0] for p in pts)
    sy = sum(p[1] for p in pts)
    sxx = sum(p[0] * p[0] for p in pts)
    sxy = sum(p[0] * p[1] for p in pts)
    denom = n * sxx - sx * sx
    if denom == 0:
        return 0.0, n
    return (n * sxy - sx * sy) / denom, n


def guard(days):
    """Spike-guard a daily series: cap each day at 2x the window median.

    The median is taken over the days with visits, so flat zero stretches
    do not drag it down.  Returns the capped series.
    """
    live = [v for v in days if v > 0]
    if not live:
        return list(days)
    cap = 2.0 * median(live)
    return [v if v <= cap else cap for v in days]


def projected_total(visits, level, growth):
    """Visits after HORIZON_DAYS if the level compounds at `growth`/day."""
    if level <= 0:
        return float(visits)
    if growth > 1e-9:
        future = level * ((1.0 + growth) ** HORIZON_DAYS - 1.0) / growth
    else:
        future = level * HORIZON_DAYS
    return visits + future


def score_game(game, week_slope):
    """Per-game features: robust level, growth rate, shrunk slope."""
    daily = game.get("daily_visits") or []
    age = int(game.get("days_since_release") or 1)
    if age < 1:
        age = 1
    # Only the days since release carry signal; older slots are pre-release
    # zeros for young games and fall outside the window anyway.
    window = daily[-min(age, len(daily)):] if daily else []
    capped = guard(window)
    level = capped[-1] if capped else 0.0

    slope, n_pts = log_slope(capped)
    # DECAY == 1.0 in the fitted constants, so no age decay is applied to
    # the slope: older games' slopes are trusted exactly as fitted.

    visits = int(game.get("visits") or 0)
    fav_share = 0.0
    if visits > 0:
        fav_share = min(int(game.get("favorites") or 0) / visits, FAV_CAP)
    sess = min(float(game.get("avg_session_min") or 0.0), SESS_CAP)

    if age <= NEW_AGE:
        # New launch: too little history for a slope, so the rate comes
        # from staying power alone.
        growth = NEW_BASE + NEW_FAV * fav_share + NEW_SESS * sess
    else:
        growth = (
            G0
            + G1 * slope
            + G_WEEK * week_slope
            + G_FAV * fav_share
            + G_SESS * (sess / SESS_CAP)
        )
    growth = max(GMIN, min(GMAX, growth))

    shrunk = (slope * n_pts + week_slope * SHRINK_K) / (n_pts + SHRINK_K)
    projected = projected_total(visits, level, growth)
    return {
        "id": game.get("id"),
        "age": age,
        "level": level,
        "slope": slope,
        "growth": growth,
        "shrunk": shrunk,
        "projected": projected,
        "frac": projected / BREAKOUT_TARGET,
        # Ranking key: projected breakout fraction, modulated by the
        # shrunk slope so a sustained grower outranks a one-spike
        # look-alike with the same projection.
        "rank": (projected / BREAKOUT_TARGET) * (1.0 + shrunk),
    }


def rank_snapshot(snapshot):
    """Ranked list of at most 10 eligible game ids, or [] for a dead week."""
    games = snapshot.get("games") or []
    eligible = [g for g in games if int(g.get("visits") or 0) < ELIGIBLE_MAX]
    if not eligible:
        return []

    # First pass: slopes only, so the week's median slope is known before
    # any growth rate is computed.
    raw = []
    for game in eligible:
        daily = game.get("daily_visits") or []
        age = int(game.get("days_since_release") or 1)
        if age < 1:
            age = 1
        window = daily[-min(age, len(daily)):] if daily else []
        slope, _ = log_slope(guard(window))
        raw.append(slope)
    week_slope = median(raw)

    # A week this cold has no breakouts: answer the empty list.
    if week_slope <= WM_DEAD:
        return []

    if week_slope >= WM_VIRAL:
        pick_count, bar, viral = K_VIRAL, T_VIRAL, True
    elif week_slope >= WM_NORMAL:
        pick_count, bar, viral = K_NORMAL, T_NORMAL, False
    else:
        pick_count, bar, viral = K_QUIET, T_QUIET, False

    scored = [score_game(g, week_slope) for g in eligible]
    contenders = [s for s in scored if s["frac"] >= bar]
    # Rank by the blended key (projected fraction modulated by the
    # shrunk slope), tie-broken by the fraction itself, then by id for
    # determinism.  Outside a viral week, new launches (a few days of
    # history, launch spikes that fade within days looking just like
    # the real thing) rank behind established games and only fill
    # leftover slots.
    def order(group):
        group.sort(key=lambda s: (-s["rank"], -s["frac"], s["id"]))
        return group

    if viral:
        ranked = order(contenders)
    else:
        old = order([s for s in contenders if s["age"] > NEW_AGE])
        young = order([s for s in contenders if s["age"] <= NEW_AGE])
        ranked = old + young
    return [s["id"] for s in ranked[:pick_count]]


def main():
    in_dir = os.environ.get("INPUT_DIR", "/input")
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(os.listdir(in_dir)):
        if not name.endswith(".in"):
            continue
        case = name[:-3]
        with open(os.path.join(in_dir, name), "r", encoding="utf-8") as fh:
            snapshot = json.load(fh)
        ranked = rank_snapshot(snapshot)
        with open(
            os.path.join(out_dir, case + ".out"), "w", encoding="utf-8"
        ) as fh:
            json.dump({"ranked": ranked}, fh)
            fh.write("\n")


if __name__ == "__main__":
    main()
