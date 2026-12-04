# Undervisited Radar

[![Undervisited Radar](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/competitions/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/arshamax16/undervisited-radar-20261204/rank.svg)](https://make.fun/competitions/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/arshamax16/undervisited-radar-20261204/reward.svg)](https://make.fun/competitions/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

A physics-style projector that ranks Roblox experiences by predicted
next-week breakout: for each game under 25,000 total visits it takes a
robust recent level (last day's visits, spike-capped at twice the window
median) and an exponential growth rate (log-slope of daily visits since
release, adjusted by staying power from favourite share and session
length), projects visits 30 days out, and picks the games projected to
pass 100,000 visits.

The week's median slope sets the regime: a dead week (median slope at or
below the dead line) answers the empty list; a viral week picks ten, a
normal week five, a quiet week three, each pick clearing a
projected-breakout bar that is strictest in quiet weeks. Picks are ranked
by projected breakout fraction modulated by the slope shrunk toward the
week's median. New launches rank behind established games outside viral
weeks, where their few days of history make them lottery tickets.

## Run

`main.py` reads every `/input/<id>.in` snapshot and writes
`/output/<id>.out` as `{"ranked": [...]}`. Standard library only, offline,
deterministic, ~0.04 s per case.

## Dev score

100/100 on the kit's 13 public examples (ex1 exact, all 12 practice weeks
clear the 0.4 bar; weakest weeks p07/p08 at 0.44–0.45, dead weeks answered
empty for full marks).
