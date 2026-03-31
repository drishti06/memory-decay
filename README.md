# Memory Decay

A 2D platformer where the level slowly disappears. Memorize the layout, dodge spikes, collect spells for extra time, and reach the goal before everything fades.

## How It Works

You get **8 seconds** to memorize the level. Then a decay wave spreads from your spawn point, fading platforms until they vanish completely. Invisible platforms can't be stood on — so you better remember where they were.

## Controls

| Key | Action |
|-----|--------|
| Arrow Keys / WASD | Move |
| Space | Jump |
| Space (mid-air) | Double Jump |
| R | Restart level |

## Features

- **5 hand-crafted levels** with increasing layout complexity
- **Memory decay system** — platforms fade over time in a wave pattern from spawn
- **Double jump** — press Space again mid-air for extra height
- **Collectible coins** — scattered across levels for score
- **Spell orbs** — collect to extend the decay timer (+3s, +5s, +7s, +9s, +11s)
- **AI hint system** — when the countdown drops below 2 seconds, a HINT card appears. Click it to watch an AI demo that shows the optimal path through the level using Dijkstra's pathfinding algorithm

## Levels

1. **First Steps** — Easy intro with basic platforming
2. **Leap of Faith** — Vertical jumps and gaps
3. **Danger Zone** — Spike traps between platforms
4. **Tower of Fog** — Vertical climbing challenge
5. **Fading Memory** — The final test

## Tech

- **Python** + **Pygame**
- Physics engine with gravity, velocity clamping, and tile-based collision
- Dijkstra's algorithm with physics simulation for AI pathfinding
- Alpha-blended decay with visual noise effects

## Setup

```bash
pip install pygame
python main.py
```
