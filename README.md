# Vacuum Sock Image

A wordless western standoff on a living-room rug — a round robot vacuum in a
cowboy hat, side brush splayed like a gunslinger's fingers, facing down one
lone stubborn sock that will not move. Entry for
[Wordless Standoff: Robot Vacuum vs. One Stubborn Sock](https://make.fun/c/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a)
on make.fun.

![competition](https://make.fun/badge/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a.svg)
![rank](https://make.fun/badge/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a/mietrea519-cyber/vacuum-sock-image/rank.svg)
![reward](https://make.fun/badge/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a/mietrea519-cyber/vacuum-sock-image/reward.svg)

## What it draws

High noon through the window, the wall clock stuck at twelve, dust motes in
the light shaft. The vacuum has braked hard on the rug — dust puffs behind
it, one bead of sweat, eyes narrowed over its bumper. Across the rug the
sock stands its ground in its own cowboy hat, toe tapping, loose-thread
fingers hovering over a holstered lint roller. Between them, where the two
stares collide, a small spark; in the foreground a tumbleweed dust bunny
watches with wide eyes and does not blink. No words anywhere in the picture.

## Layout

- `main.py` — the whole entry: a pure-stdlib rasterizer (scanline fills,
  stamped strokes, 2x supersampling) plus a zlib/struct PNG encoder.
  No Pillow, no network, no dependencies.

## Run

```sh
python3 main.py
```

Writes a 1024x1024 PNG to `/output/entry.png` (override with `ENTRY_OUT`).
