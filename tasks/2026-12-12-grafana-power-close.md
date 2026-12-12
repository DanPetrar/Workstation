# Session close 2026-12-12 — Grafana "ZaxEnergy — Power", per-minute energy panels

Focus: the owner saw that the "Active energy per minute (kWh)" and "Injected ... per minute (kWh)"
panels read like kW/min. Workstation Grafana only; no unit contacted (stored data in `zaxenergy` only).

## Done
- Analysis: the panels show the difference of the 60 s cumulative counter (`kwh`, `kwh_exp`) =
  energy per ~60 s, labelled kWh. Data correct.
- PS-Z011, 3 h (12:20-15:20 UTC), counter vs integral of `w` (1 s cadence, no gaps):
  R 2069/2078 Wh, S 1183/1198, T 479/490; injected T 1056/1055. Per minute, aligned to the
  counter's :27 s close: equal within the 1 Wh (= 60 W) step (R 13:52-13:54: 360/1260/1740 vs 377/1271/1721 W).
- Try 1 (bars per selectable interval) in a copy: refused by the owner.
- Try 2 (old line panels, value x60, unit kW): merged into `zax-power` v22 -> v23; copy
  `zax-power-bars` deleted (owner `yes`).
- Record: `INTERVENTIONS.md` entry; repo copy `infrastructure/grafana-power-dashboard.json`
  re-exported (repo was at v21; the 2026-11-08 v22 UI edit was never exported).
- Workstation repo pushed c6e5eac (rebased on 4ee22c8 of 2026-11-27, which f22 did not have; futro pulled).

## Corrected during the session
- I first called the flat PS-Z011 phase S counter an anomaly: wrong. S draws ~0 W since ~14:30; the
  133 W was a 1 h mean that still included the earlier load.

## Open
- After a data gap one counter step covers more than 60 s: x60 shows a spike (gap/60 too high).
  Left as is (owner's choice: "keep the older version", x60 only).
- Not seen in a browser; checked through the Grafana API only.
- Not investigated: PS-Z011 counter jumps between ~0, 11.2, 17.3 and 23.5 kWh on 12-10/11 (test period).

## Next
Open S1: #91, #140
- Owner looks at the dashboard; a gap-safe variant (divide by the real step time) only on his word.
