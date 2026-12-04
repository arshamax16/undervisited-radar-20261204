# Undervisited Radar — Rank the Next Roblox Breakout

[![make.fun](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/arshamax16/undervisited-radar-20261204/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/arshamax16/undervisited-radar-20261204/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

A physics-style projector that ranks the Roblox games under 25,000 visits
most likely to pass 100,000 visits within the next 30 days.

## How it works

For each eligible game the program takes a robust recent level (the last
day of its post-release window, with one-day spikes capped at twice the
window median before anything is measured) and an exponential growth rate
built from the log-slope of its post-release daily visits — shrunk when
the window is short — plus staying-power terms from its favorites share
and session length. New launches (four days old or younger) get their own
branch, since their slope is not yet meaningful. Games are ranked first
by their shrunk growth slope, ties broken by recent level, and a pick
must clear its week bar on the 30-day projection (recent level grown at
that rate for thirty days).

The week itself is typed from the median slope across eligible games: a
dead week answers with an empty list, a viral week may name up to ten
games, a normal week five, a quiet week three, and each week type also sets
a minimum projected total a pick must clear.

Parameters were calibrated on the twelve public practice snapshots.

## Running

```sh
python3 main.py            # reads /input/<id>.in, writes /output/<id>.out
```

`MAKEFUN_INPUT_DIR` and `MAKEFUN_OUTPUT_DIR` override the default
directories; a snapshot path may also be passed as the first argument.
Standard library only, no network, deterministic output.
