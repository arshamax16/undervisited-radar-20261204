#!/usr/bin/env python3
"""Undervisited Radar: rank the games most likely to pass 100k visits.

Reads one snapshot (JSON) and writes a ranked shortlist of at most ten
eligible game ids (visits under 25,000) to the output file.

Model: a physics-style projector.  For each game we take a robust recent
level (the last day of its post-release window, with one-day spikes capped
at twice the window median before anything is measured) and an exponential
growth rate built from the log-slope of its post-release daily visits,
shrunk when the window is short, plus staying-power terms from its
favorites share and session length.  New launches (a few days old) get
their own branch because their slope is not yet meaningful.  A game is
ranked first by its shrunk growth slope, with the recent level breaking
ties, and it is only named when its 30-day projection — the recent level
grown at that rate for thirty days — clears the bar for the week.  The
week itself is typed from the median raw slope across eligible games: a
dead week answers with an empty list, a viral week may name up to ten
games, a normal week five, a quiet week three, and each week type also
sets the minimum projected total a pick must clear.  Only the standard
library is used; the program is deterministic.
"""

import json
import math
import os
import sys

# Fitted parameters (calibrated on the twelve public practice snapshots).
NEW_AGE = 4
NEW_BASE = -0.01563972558498071
NEW_FAV = 2.070380732247962
NEW_SESS = 0.0061086683454125434
G0 = 0.02149745313279596
G1 = 0.7867701659744908
# G_WEEK and DECAY were fitted with the rest of the set but dropped by
# calibration: the week-median term in the growth rate and any decay of
# the rate over the horizon did not improve the practice scores, so the
# rate uses only the slope, favorites and session terms.
G_FAV = 0.5601951663583429
G_SESS = 0.0676142812557598
GMIN = -0.0052179506473071235
GMAX = 0.2166343242374193
FAV_CAP = 0.08
SESS_CAP = 20.0
SHRINK_K = 8.0
WM_DEAD = -0.013312359115981493
WM_VIRAL = 0.02244819651816719
WM_NORMAL = 0.006381239662504172
K_NORMAL = 5
K_QUIET = 3
T_VIRAL = 0.4202565085657901
T_NORMAL = 0.6029015661320989
T_QUIET = 0.68931776672069

HORIZON = 30
TARGET = 100000.0
ELIGIBLE_MAX = 25000
MAX_PICKS = 10
SPIKE_CAP = 2.0


def median(values):
    """Middle value of a non-empty list (average of the two middles)."""
    ordered = sorted(values)
    n = len(ordered)
    mid = n // 2
    if n % 2:
        return float(ordered[mid])
    return (ordered[mid - 1] + ordered[mid]) / 2.0


def clamp(value, low, high):
    if value < low:
        return low
    if value > high:
        return high
    return value


def log_slope(days):
    """Least-squares slope of log(daily + 1) against the day index."""
    n = len(days)
    if n < 2:
        return 0.0
    xs = list(range(n))
    ys = [math.log(d + 1.0) for d in days]
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    num = 0.0
    den = 0.0
    for x, y in zip(xs, ys):
        dx = x - mean_x
        num += dx * (y - mean_y)
        den += dx * dx
    if den == 0.0:
        return 0.0
    return num / den


def release_window(game):
    """Daily counts from the release day onward (zeros before release)."""
    daily = [max(0, int(v)) for v in game.get("daily_visits") or []]
    age = int(game.get("days_since_release") or 1)
    if age < 1:
        age = 1
    if age < len(daily):
        return daily[len(daily) - age:], age
    return daily, age


def spike_guarded(window):
    """Cap one-day spikes at twice the window median before fitting."""
    if not window:
        return window
    mid = median(window)
    if mid <= 0:
        return window
    cap = SPIKE_CAP * mid
    return [min(v, cap) for v in window]


def recent_level(guarded):
    """Robust level: the last day of the spike-guarded window."""
    if not guarded:
        return 0.0
    return float(guarded[-1])


def growth_rate(game, slope_eff):
    """Daily exponential growth rate for one game."""
    visits = int(game.get("visits") or 0)
    favs = int(game.get("favorites") or 0)
    fav_share = (favs / visits) if visits > 0 else 0.0
    fav_term = min(fav_share, FAV_CAP)
    sess = float(game.get("avg_session_min") or 0.0)
    sess_term = min(sess, SESS_CAP) / SESS_CAP
    age = int(game.get("days_since_release") or 1)
    if age <= NEW_AGE:
        # New launch: too little history for a slope, so the rate comes
        # from staying power alone (favorites share, session length).
        rate = NEW_BASE + NEW_FAV * fav_term + NEW_SESS * sess_term
    else:
        rate = (
            G0
            + G1 * slope_eff
            + G_FAV * fav_term
            + G_SESS * sess_term
        )
    return clamp(rate, GMIN, GMAX)


def projected_gain(level, rate):
    """Visits added over the next HORIZON days at exponential growth:
    the recent level grown at the daily rate for the whole horizon."""
    if level <= 0.0:
        return 0.0
    return level * math.exp(rate * HORIZON)


def analyse(game):
    """Per-game features: robust level, raw and shrunk post-release slope."""
    window, _age = release_window(game)
    guarded = spike_guarded(window)
    slope_raw = log_slope(guarded)
    shrink = len(window) / (len(window) + SHRINK_K) if window else 0.0
    return recent_level(guarded), slope_raw, slope_raw * shrink


def rank_snapshot(snapshot):
    """Return the ranked list of game ids for one snapshot."""
    games = snapshot.get("games") or []
    eligible = []
    for game in games:
        try:
            visits = int(game.get("visits") or 0)
        except (TypeError, ValueError):
            continue
        if visits < ELIGIBLE_MAX:
            eligible.append(game)
    if not eligible:
        return []

    features = {}
    slopes = []
    for game in eligible:
        level, slope_raw, slope_eff = analyse(game)
        features[game["id"]] = (level, slope_eff)
        slopes.append(slope_raw)
    week_slope = median(slopes)

    # A dead week (platform-wide decline) names nobody.
    if week_slope <= WM_DEAD:
        return []
    if week_slope >= WM_VIRAL:
        max_picks = MAX_PICKS
        bar = T_VIRAL
    elif week_slope >= WM_NORMAL:
        max_picks = K_NORMAL
        bar = T_NORMAL
    else:
        max_picks = K_QUIET
        bar = T_QUIET

    scored = []
    for game in eligible:
        level, slope_eff = features[game["id"]]
        rate = growth_rate(game, slope_eff)
        final_total = int(game.get("visits") or 0) + projected_gain(level, rate)
        if final_total >= bar * TARGET:
            # Ranked first by growth slope, ties broken by recent level.
            scored.append((slope_eff * 1000.0 + math.log1p(level), game["id"]))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [gid for _key, gid in scored[:max_picks]]


def find_input(argv):
    """Locate the snapshot file: argv path, env dir, or /input."""
    if len(argv) > 1:
        return argv[1]
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    names = sorted(n for n in os.listdir(in_dir) if n.endswith(".in"))
    if not names:
        raise FileNotFoundError("no .in file in %s" % in_dir)
    return os.path.join(in_dir, names[0])


def main(argv):
    in_path = find_input(argv)
    with open(in_path, "r", encoding="utf-8") as handle:
        snapshot = json.load(handle)
    ranked = rank_snapshot(snapshot)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(in_path))[0]
    out_path = os.path.join(out_dir, stem + ".out")
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write(json.dumps({"ranked": ranked}) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
