"""
Memory Decay - A platformer where the level slowly forgets itself.
Platforms fade and disappear over time. Memorize the layout and reach the goal!

Controls: Arrow keys / WASD to move, Space to jump, R to restart level
"""

import pygame
import sys
import time
import random
import heapq
import itertools

# --- Settings ---
WIDTH, HEIGHT = 800, 500
FPS = 60
TILE = 40
GRAVITY = 0.5
SPEED = 5
JUMP = -10
DOUBLE_JUMP = -9

# Colors
BG = (15, 12, 30)
WHITE = (230, 230, 240)
DIM = (120, 120, 140)
PLAYER_COL = (80, 220, 255)
PLATFORM_COL = (90, 180, 130)
SPIKE_COL = (220, 60, 80)
GOAL_COL = (255, 215, 0)
COIN_COL = (255, 200, 50)
SPELL_COL = (200, 80, 255)
BAR_BG = (40, 35, 60)
BAR_FILL = (160, 120, 255)
BAR_LOW = (255, 80, 80)
SUCCESS = (80, 255, 140)
HINT_COL = (255, 220, 100)
HINT_BORDER = (255, 180, 60)
DEMO_BG = (20, 18, 40)

# Decay settings: same for all levels, +1s delay every 5 levels
BASE_DECAY_DELAY = 8
BASE_DECAY_SPEED = 0.5

# Spell bonus seconds: 1st=3, 2nd=5, 3rd=7, 4th=9, 5th=11
SPELL_BONUS = [3, 5, 7, 9, 11]

# --- Levels ---
# P=platform, S=spike, G=goal, C=coin, M=spell, @=spawn, .=empty
LEVELS = [
    # Level 1 - Easy intro (1 spell - on a high platform)
    {
        "name": "First Steps",
        "layout": [
            "..................",
            "...........M......",
            "..........PP......",
            "........C..C......",
            "......PPPPPP......",
            "..................",
            "@..C........G.....",
            "PPPP.PPP.PP.PPPP..",
        ],
    },
    # Level 2 - Jumps (2 spells - off the main path)
    {
        "name": "Leap of Faith",
        "layout": [
            "................",
            "..............G.",
            ".............PPP",
            "..........C.....",
            ".........PPP....",
            "......C.......M.",
            ".....PPP.....PP.",
            "..C.............",
            "..PPP...........",
            "@.........M.....",
            "PPP........P....",
            "PPPPPPPPPPPPPPPP",
        ],
    },
    # Level 3 - Spikes (2 spells - above spike gaps, risky)
    {
        "name": "Danger Zone",
        "layout": [
            "...........M.....M...",
            "..........P.....P....",
            "@.C..C..C..C..C..G..",
            "PP.PP.PP.PP.PP.PPP..",
            ".S..S..S..S..S......",
            "PPPPPPPPPPPPPPPPPPPPP",
        ],
    },
    # Level 4 - Vertical (3 spells - tiny ledges off to the side)
    {
        "name": "Tower of Fog",
        "layout": [
            "..................",
            "..G...............",
            ".PPP..............",
            ".......C....M.....",
            "......PPP...P.....",
            "...C..............",
            "..PPP.......M.....",
            ".......C....P.....",
            "......PPP.........",
            "@...........M.....",
            "PPP.........P.....",
            "PPPPPPPPPPPPPPPPPP",
        ],
    },
    # Level 5 - Final (3 spells - very tricky positions)
    {
        "name": "Fading Memory",
        "layout": [
            "........................",
            "..........G.............",
            ".........PPP............",
            "...............M........",
            ".......C...C..P.........",
            "......PPP.PPP...........",
            "..M.....................",
            "..P..................M..",
            "....C.......C....PP.....",
            "...PPP.....PPP..........",
            "........................",
            "@.C..C.....C..C.........",
            "PPP.PPP.S.PPP.PPP.......",
            "PPPPPPPPPPPPPPPPPPPPPPPP",
        ],
    },
]


class Tile:
    def __init__(self, x, y, kind, spell_index=0):
        self.rect = pygame.Rect(x * TILE, y * TILE, TILE, TILE)
        self.kind = kind  # "platform", "spike", "goal", "coin", "spell"
        self.alpha = 255
        self.decaying = False
        self.decay_start = 0
        self.collected = False
        self.spell_index = spell_index  # 0-based, used for size shrink

    def start_decay(self, t, delay_offset=0):
        if not self.decaying and self.kind != "goal":
            self.decaying = True
            self.decay_start = t + delay_offset

    def update_decay(self, t, speed):
        if not self.decaying:
            return
        elapsed = t - self.decay_start
        if elapsed > 0:
            self.alpha = max(0, 255 - elapsed * speed * 50)

    def draw(self, surf, cam):
        if self.alpha < 5 or self.collected:
            return
        a = int(self.alpha)
        x = self.rect.x - cam[0]
        y = self.rect.y - cam[1]
        ts = pygame.Surface((TILE, TILE), pygame.SRCALPHA)

        if self.kind == "platform":
            ts.fill((*PLATFORM_COL, a))
            pygame.draw.rect(ts, (255, 255, 255, min(a, 50)), (0, 0, TILE, TILE), 1)
            # Noise when fading
            if self.alpha < 120:
                for _ in range(2):
                    nx, ny = random.randint(0, TILE-3), random.randint(0, TILE-3)
                    pygame.draw.rect(ts, (180, 160, 255, 40), (nx, ny, 2, 2))
        elif self.kind == "spike":
            pts = [(TILE//2, 4), (4, TILE-2), (TILE-4, TILE-2)]
            pygame.draw.polygon(ts, (*SPIKE_COL, a), pts)
        elif self.kind == "goal":
            pygame.draw.rect(ts, (*GOAL_COL, 220), (4, 4, TILE-8, TILE-8), border_radius=6)
            pulse = int(abs((pygame.time.get_ticks() % 1000) / 500 - 1) * 40)
            pygame.draw.rect(ts, (255, 255, 200, pulse), (2, 2, TILE-4, TILE-4), 2, border_radius=6)
        elif self.kind == "coin":
            bounce = int(abs((pygame.time.get_ticks() % 800) / 400 - 1) * 4)
            pygame.draw.circle(ts, (*COIN_COL, a), (TILE//2, TILE//2 - bounce), 8)
        elif self.kind == "spell":
            # Each spell is 20% smaller than the previous
            shrink = 1.0 - (self.spell_index * 0.2)
            radius = max(3, int(12 * shrink))
            bounce = int(abs((pygame.time.get_ticks() % 600) / 300 - 1) * 5)
            cx, cy = TILE // 2, TILE // 2 - bounce
            # Outer glow
            glow_r = radius + 4
            pygame.draw.circle(ts, (200, 80, 255, min(a, 60)), (cx, cy), glow_r)
            # Inner orb
            pygame.draw.circle(ts, (*SPELL_COL, a), (cx, cy), radius)
            # Sparkle
            spark = int(abs((pygame.time.get_ticks() % 400) / 200 - 1) * 3)
            pygame.draw.circle(ts, (255, 220, 255, min(a, 180)), (cx - spark, cy - spark), max(1, radius // 3))

        surf.blit(ts, (x, y))

    @property
    def hitbox(self):
        """Smaller hitbox for spells based on spell_index."""
        if self.kind == "spell":
            shrink = 1.0 - (self.spell_index * 0.2)
            size = max(8, int(TILE * shrink))
            offset = (TILE - size) // 2
            return pygame.Rect(self.rect.x + offset, self.rect.y + offset, size, size)
        return self.rect


class Player:
    W, H = 22, 30

    def __init__(self, x, y):
        self.spawn = (x, y)
        self.x, self.y = float(x), float(y)
        self.vx, self.vy = 0.0, 0.0
        self.on_ground = False
        self.alive = True
        self.won = False
        self.facing_right = True
        self.coins = 0
        self.spells_collected = 0
        self.can_double_jump = True
        self._jump_pressed_last = False

    @property
    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.W, self.H)

    def handle_input(self, keys):
        self.vx = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.vx = -SPEED
            self.facing_right = False
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.vx = SPEED
            self.facing_right = True

        jump_pressed = keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w]
        # Only trigger on fresh press (not held)
        if jump_pressed and not self._jump_pressed_last:
            if self.on_ground:
                self.vy = JUMP
                self.on_ground = False
                self.can_double_jump = True
            elif self.can_double_jump:
                self.vy = DOUBLE_JUMP
                self.can_double_jump = False
        self._jump_pressed_last = jump_pressed

    def update(self, tiles, level_h):
        if not self.alive or self.won:
            return
        self.vy = min(self.vy + GRAVITY, 12)

        # Move X
        self.x += self.vx
        r = self.rect
        for t in tiles:
            if t.kind != "platform" or t.alpha < 30:
                continue
            if r.colliderect(t.rect):
                if self.vx > 0:
                    self.x = t.rect.left - self.W
                elif self.vx < 0:
                    self.x = t.rect.right
                r = self.rect

        # Move Y
        self.y += self.vy
        self.on_ground = False
        r = self.rect
        for t in tiles:
            if t.kind != "platform" or t.alpha < 30:
                continue
            if r.colliderect(t.rect):
                if self.vy > 0:
                    self.y = t.rect.top - self.H
                    self.on_ground = True
                    self.can_double_jump = True
                elif self.vy < 0:
                    self.y = t.rect.bottom
                self.vy = 0
                r = self.rect

        # Spikes
        for t in tiles:
            if t.kind == "spike" and t.alpha > 30 and self.rect.colliderect(t.rect):
                self.alive = False

        # Coins
        for t in tiles:
            if t.kind == "coin" and not t.collected and t.alpha > 30 and self.rect.colliderect(t.rect):
                t.collected = True
                self.coins += 1

        # Spells
        for t in tiles:
            if t.kind == "spell" and not t.collected and t.alpha > 30 and self.rect.colliderect(t.hitbox):
                t.collected = True
                self.spells_collected += 1

        # Goal
        for t in tiles:
            if t.kind == "goal" and self.rect.colliderect(t.rect):
                self.won = True

        # Fall off
        if self.y > level_h + 100:
            self.alive = False

    def respawn(self):
        self.x, self.y = float(self.spawn[0]), float(self.spawn[1])
        self.vx = self.vy = 0
        self.alive = True
        self.won = False
        self.on_ground = False
        self.can_double_jump = True
        self._jump_pressed_last = False

    def draw(self, surf, cam):
        px = int(self.x - cam[0])
        py = int(self.y - cam[1])
        # Body
        pygame.draw.rect(surf, PLAYER_COL, (px+3, py+3, self.W-6, self.H-3), border_radius=4)
        # Eye
        ex = px + 13 if self.facing_right else px + 5
        pygame.draw.circle(surf, (255, 255, 255), (ex, py+10), 3)
        pygame.draw.circle(surf, (20, 20, 40), (ex + (1 if self.facing_right else -1), py+10), 1)


class BotSolver:
    """AI pathfinder that finds the fastest route through a level using Dijkstra + physics simulation."""

    def __init__(self, tiles, spawn_x, spawn_y, level_h):
        self.level_h = level_h
        self.plat_rects = [t.rect.copy() for t in tiles if t.kind == "platform"]
        self.goal_rect = next((t.rect.copy() for t in tiles if t.kind == "goal"), None)
        self.spawn = (spawn_x, spawn_y)
        self.plat_grid = set((r.x // TILE, r.y // TILE) for r in self.plat_rects)
        # Standing nodes: tiles the player can stand on (platform with space above)
        self.nodes = set()
        for tx, ty in self.plat_grid:
            if (tx, ty - 1) not in self.plat_grid:
                self.nodes.add((tx, ty))

    def _node_pos(self, node):
        """Player pixel position (top-left) when centered on a standing node."""
        tx, ty = node
        return (tx * TILE + (TILE - Player.W) // 2, ty * TILE - Player.H)

    def _snap_to_node(self, px, py):
        """Find the closest standing node for a pixel position."""
        foot_y = py + Player.H
        cx = px + Player.W // 2
        tx, ty = int(cx) // TILE, round(foot_y / TILE)
        best, best_d = None, float("inf")
        for dtx in range(-2, 3):
            for dty in range(-2, 3):
                c = (tx + dtx, ty + dty)
                if c in self.nodes:
                    d = abs(cx - (c[0] * TILE + TILE // 2)) + abs(foot_y - c[1] * TILE)
                    if d < best_d:
                        best_d, best = d, c
        return best

    def _simulate(self, sx, sy, direction, jump_type, stop_vx_after=999):
        """
        Simulate physics from (sx, sy) with given action.
        direction: -1/0/1, jump_type: 0=walk, 1=jump, 2=double-jump
        stop_vx_after: frame after which horizontal movement stops (for precise jumps)
        Returns (end_x, end_y, frame_positions, reached_goal) or None.
        """
        x, y = float(sx), float(sy)
        base_vx = float(direction * SPEED)
        vy = float(JUMP) if jump_type >= 1 else 0.0
        used_double = False
        airborne = jump_type >= 1
        start_node = self._snap_to_node(sx, sy)
        frames = []

        for f in range(300):
            vy = min(vy + GRAVITY, 12)
            if jump_type == 2 and not used_double and vy >= 0 and f > 0:
                vy = float(DOUBLE_JUMP)
                used_double = True

            # Stop horizontal movement after specified frame
            vx = base_vx if f < stop_vx_after else 0.0

            # Move X + collide
            x += vx
            r = pygame.Rect(int(x), int(y), Player.W, Player.H)
            wall_hit = False
            for pr in self.plat_rects:
                if r.colliderect(pr):
                    x = float(pr.left - Player.W) if vx > 0 else float(pr.right)
                    wall_hit = True
                    r = pygame.Rect(int(x), int(y), Player.W, Player.H)

            # Move Y + collide
            y += vy
            r = pygame.Rect(int(x), int(y), Player.W, Player.H)
            landed = False
            for pr in self.plat_rects:
                if r.colliderect(pr):
                    if vy > 0:
                        y = float(pr.top - Player.H)
                        landed = True
                    elif vy < 0:
                        y = float(pr.bottom)
                    vy = 0
                    r = pygame.Rect(int(x), int(y), Player.W, Player.H)

            frames.append((x, y))

            # Goal check
            if self.goal_rect and r.colliderect(self.goal_rect):
                return (x, y, frames, True)

            if landed:
                if airborne:
                    return (x, y, frames, False)
                else:
                    cn = self._snap_to_node(x, y)
                    if cn and cn != start_node:
                        return (x, y, frames, False)
                    if wall_hit:
                        return None
            else:
                airborne = True

            if y > self.level_h + 100:
                return None
        return None

    def solve(self):
        """Find optimal path from spawn to goal. Returns (frames, actions) or None.
        frames: list of (x,y) per frame. actions: list of (direction, jump_type) per edge."""
        if not self.goal_rect:
            return None
        start = self._snap_to_node(*self.spawn)
        if not start:
            return None

        # Goal nodes: standing positions whose player rect overlaps the goal
        goal_nodes = set()
        for n in self.nodes:
            px, py = self._node_pos(n)
            if pygame.Rect(int(px), int(py), Player.W, Player.H).colliderect(self.goal_rect):
                goal_nodes.add(n)

        # Build adjacency graph
        # Try multiple stop_vx_after values for jumps to handle short/long gaps
        vx_stops = [4, 8, 12, 18, 999]
        edges = {}
        for node in self.nodes:
            px, py = self._node_pos(node)
            el = []
            seen = {}  # track best cost per neighbor
            for d in [-1, 0, 1]:
                for jt in [0, 1, 2]:
                    if d == 0 and jt == 0:
                        continue
                    stops = vx_stops if (jt >= 1 and d != 0) else [999]
                    for svx in stops:
                        res = self._simulate(px, py, d, jt, svx)
                        if not res:
                            continue
                        ex, ey, fr, goal = res
                        if goal:
                            key = ("__GOAL__",)
                        else:
                            en = self._snap_to_node(ex, ey)
                            if not en or en == node:
                                continue
                            key = en
                        cost = len(fr)
                        if key not in seen or cost < seen[key]:
                            seen[key] = cost
                            el = [e for e in el if e[0] != key]
                            el.append((key, cost, fr, d, jt))
            edges[node] = el

        # Dijkstra
        counter = itertools.count()
        pq = [(0, next(counter), start)]
        dist = {start: 0}
        prev = {}

        while pq:
            cost, _, curr = heapq.heappop(pq)
            if curr == ("__GOAL__",) or curr in goal_nodes:
                # Reconstruct frame-by-frame path and actions
                segs, acts, n = [], [], curr
                while n in prev:
                    pn, fr, d, jt = prev[n]
                    segs.append(fr)
                    acts.append((d, jt))
                    n = pn
                segs.reverse()
                acts.reverse()
                result = [self._node_pos(start)]
                for s in segs:
                    result.extend(s)
                return result, acts
            if cost > dist.get(curr, float("inf")):
                continue
            for nb, ec, ef, ed, ejt in edges.get(curr, []):
                nc = cost + ec
                if nc < dist.get(nb, float("inf")):
                    dist[nb] = nc
                    prev[nb] = (curr, ef, ed, ejt)
                    heapq.heappush(pq, (nc, next(counter), nb))
        return None




class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Memory Decay")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Segoe UI", 20)
        self.font_big = pygame.font.SysFont("Segoe UI", 36, bold=True)
        self.font_sm = pygame.font.SysFont("Segoe UI", 14)
        self.state = "menu"  # menu, playing, win, dead, gameover
        self.current_level = 0
        self.total_coins = 0
        self.deaths = 0
        self.level_start = 0
        self.hint_demo_frames = None
        self.hint_demo_active = False
        self.hint_demo_idx = 0
        self.hint_card_visible = False

    def load_level(self, idx):
        data = LEVELS[idx]
        self.tiles = []
        self.player = None
        layout = data["layout"]
        # Same decay for all levels, +1s every 5 levels
        self.decay_delay = BASE_DECAY_DELAY + (idx // 5)
        self.decay_speed = BASE_DECAY_SPEED
        self.level_name = data["name"]
        self.spells_collected = 0
        self.decay_bonus = 0  # extra seconds added by spells

        spell_count = 0
        for ry, row in enumerate(layout):
            for cx, ch in enumerate(row):
                if ch == "@":
                    self.player = Player(cx * TILE, ry * TILE - Player.H + TILE)
                elif ch == "P":
                    self.tiles.append(Tile(cx, ry, "platform"))
                elif ch == "S":
                    self.tiles.append(Tile(cx, ry, "spike"))
                elif ch == "G":
                    self.tiles.append(Tile(cx, ry, "goal"))
                elif ch == "C":
                    self.tiles.append(Tile(cx, ry, "coin"))
                elif ch == "M":
                    self.tiles.append(Tile(cx, ry, "spell", spell_index=spell_count))
                    spell_count += 1

        max_x = max((t.rect.right for t in self.tiles), default=WIDTH)
        max_y = max((t.rect.bottom for t in self.tiles), default=HEIGHT)
        self.level_w = max_x
        self.level_h = max_y
        self.level_start = time.time()
        self.decay_started = False
        self.state = "playing"

        # Solve level for AI demo hint
        solver = BotSolver(self.tiles, self.player.spawn[0], self.player.spawn[1], self.level_h)
        result = solver.solve()
        if result:
            path, _actions = result
            self.hint_demo_frames = path  # full frame-by-frame positions
        else:
            self.hint_demo_frames = None
        self.hint_demo_active = False
        self.hint_demo_idx = 0
        self.hint_card_visible = False

    def get_camera(self):
        if not self.player:
            return (0, 0)
        cx = self.player.x - WIDTH // 2
        cy = self.player.y - HEIGHT // 2
        cx = max(0, min(cx, self.level_w - WIDTH))
        cy = max(0, min(cy, self.level_h - HEIGHT))
        return (int(cx), int(cy))

    def memory_percent(self):
        if not self.tiles:
            return 100
        return int(sum(t.alpha for t in self.tiles) / (len(self.tiles) * 255) * 100)

    def _get_hint_card_rect(self):
        """Rect for the hint card button in bottom-right corner."""
        return pygame.Rect(WIDTH - 80, HEIGHT - 50, 70, 40)

    def run(self):
        while True:
            self.clock.tick(FPS)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if self.hint_demo_active:
                        if event.key == pygame.K_ESCAPE or event.key == pygame.K_RETURN:
                            self.hint_demo_active = False
                        continue
                    if self.state == "menu":
                        if event.key == pygame.K_RETURN:
                            self.current_level = 0
                            self.total_coins = 0
                            self.deaths = 0
                            self.load_level(0)
                    elif self.state == "playing":
                        if event.key == pygame.K_r:
                            self.load_level(self.current_level)
                    elif self.state == "dead":
                        if event.key == pygame.K_r or event.key == pygame.K_RETURN:
                            self.deaths += 1
                            self.load_level(self.current_level)
                    elif self.state == "win":
                        if event.key == pygame.K_RETURN:
                            self.current_level += 1
                            if self.current_level >= len(LEVELS):
                                self.state = "gameover"
                            else:
                                self.load_level(self.current_level)
                    elif self.state == "gameover":
                        if event.key == pygame.K_RETURN:
                            self.state = "menu"
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.hint_demo_active:
                        self.hint_demo_active = False
                    elif self.hint_card_visible and self.hint_demo_frames:
                        if self._get_hint_card_rect().collidepoint(event.pos):
                            self.hint_demo_active = True
                            self.hint_demo_idx = 0

            if self.hint_demo_active:
                # Advance demo playback
                if self.hint_demo_frames:
                    self.hint_demo_idx += 1
                    if self.hint_demo_idx >= len(self.hint_demo_frames):
                        self.hint_demo_idx = 0  # loop
            elif self.state == "playing":
                self._update_playing()

            self._draw()

    def _update_playing(self):
        keys = pygame.key.get_pressed()
        self.player.handle_input(keys)
        self.player.update(self.tiles, self.level_h)

        # Check if player collected new spells — add decay bonus
        if self.player.spells_collected > self.spells_collected:
            new_spell_idx = self.spells_collected  # 0-based index of the spell just collected
            bonus = SPELL_BONUS[min(new_spell_idx, len(SPELL_BONUS) - 1)]
            self.decay_bonus += bonus
            self.spells_collected = self.player.spells_collected
            # If decay already started, push all decay_start times forward
            if self.decay_started:
                for t in self.tiles:
                    if t.decaying:
                        t.decay_start += bonus

        # Decay
        elapsed = time.time() - self.level_start
        effective_delay = self.decay_delay + self.decay_bonus
        # Show hint card when less than 2s remain before decay
        if not self.hint_card_visible and self.hint_demo_frames:
            remaining = effective_delay - elapsed
            if remaining <= 2:
                self.hint_card_visible = True
        if not self.decay_started and elapsed >= effective_delay:
            self.decay_started = True
            now = time.time()
            sx = self.player.spawn[0] // TILE
            sy = self.player.spawn[1] // TILE
            for t in self.tiles:
                dist = abs(t.rect.x // TILE - sx) + abs(t.rect.y // TILE - sy)
                t.start_decay(now, delay_offset=dist * 0.12)

        if self.decay_started:
            now = time.time()
            for t in self.tiles:
                t.update_decay(now, self.decay_speed)

        if not self.player.alive:
            self.state = "dead"
        elif self.player.won:
            self.total_coins += self.player.coins
            self.state = "win"

    def _draw(self):
        self.screen.fill(BG)

        if self.state == "menu":
            self._draw_menu()
        elif self.state in ("playing", "dead", "win"):
            cam = self.get_camera()
            for t in self.tiles:
                t.draw(self.screen, cam)
            if self.player:
                self.player.draw(self.screen, cam)
            self._draw_hud()
            # Hint card in corner
            if self.hint_card_visible and self.hint_demo_frames:
                self._draw_hint_card()
            # AI demo overlay on top of everything
            if self.hint_demo_active and self.hint_demo_frames:
                self._draw_hint_demo()
            if self.state == "dead":
                self._draw_overlay("You Died!", "Press ENTER to retry", SPIKE_COL)
            elif self.state == "win":
                self._draw_overlay("Level Complete!", "Press ENTER for next level", SUCCESS)
        elif self.state == "gameover":
            self._draw_gameover()

        pygame.display.flip()

    def _draw_menu(self):
        title = self.font_big.render("Memory Decay", True, PLAYER_COL)
        self.screen.blit(title, (WIDTH//2 - title.get_width()//2, 120))
        sub = self.font.render("A platformer where the level forgets itself", True, DIM)
        self.screen.blit(sub, (WIDTH//2 - sub.get_width()//2, 175))

        lines = [
            "Arrow Keys / WASD - Move",
            "Space - Jump (press again for double jump!)",
            "R - Restart level",
            "",
            "Reach the goal before everything fades!",
            "Click the HINT card to watch the AI solve the level",
        ]
        for i, line in enumerate(lines):
            t = self.font_sm.render(line, True, DIM)
            self.screen.blit(t, (WIDTH//2 - t.get_width()//2, 240 + i * 24))

        prompt = self.font.render("Press ENTER to start", True, WHITE)
        # Blink
        if pygame.time.get_ticks() % 1000 < 600:
            self.screen.blit(prompt, (WIDTH//2 - prompt.get_width()//2, 400))

    def _draw_hud(self):
        # Level name
        t = self.font_sm.render(f"Level {self.current_level+1}: {self.level_name}", True, DIM)
        self.screen.blit(t, (10, 8))

        # Coins
        t = self.font_sm.render(f"Coins: {self.player.coins if self.player else 0}", True, COIN_COL)
        self.screen.blit(t, (10, 28))

        # Spells
        sp = self.font_sm.render(f"Spells: {self.spells_collected}  (+{self.decay_bonus}s)", True, SPELL_COL)
        self.screen.blit(sp, (10, 46))

        # Memory bar
        mem = self.memory_percent()
        bar_w, bar_h = 160, 14
        bx = WIDTH - bar_w - 15
        by = 10
        pygame.draw.rect(self.screen, BAR_BG, (bx, by, bar_w, bar_h), border_radius=4)
        fill_w = int(bar_w * mem / 100)
        color = BAR_FILL if mem > 30 else BAR_LOW
        if fill_w > 0:
            pygame.draw.rect(self.screen, color, (bx, by, fill_w, bar_h), border_radius=4)
        label = self.font_sm.render(f"Memory: {mem}%", True, WHITE)
        self.screen.blit(label, (bx + bar_w//2 - label.get_width()//2, by - 1))

        # Decay warning
        if not self.decay_started:
            effective_delay = self.decay_delay + self.decay_bonus
            remaining = max(0, effective_delay - (time.time() - self.level_start))
            if remaining > 0:
                warn = self.font_sm.render(f"Decay in {remaining:.1f}s — memorize the layout!", True, (255, 200, 100))
                self.screen.blit(warn, (WIDTH//2 - warn.get_width()//2, HEIGHT - 25))

    def _draw_hint_card(self):
        """Draw a clickable HINT card in the bottom-right corner with glowing border."""
        rect = self._get_hint_card_rect()
        # Pulsing border glow
        pulse = abs((pygame.time.get_ticks() % 1000) / 500 - 1)
        glow_alpha = int(120 + pulse * 135)
        # Card background
        card = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        card.fill((30, 25, 50, 220))
        self.screen.blit(card, rect.topleft)
        # Glowing border
        border_col = (*HINT_BORDER, glow_alpha)
        bs = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        pygame.draw.rect(bs, border_col, (0, 0, rect.w, rect.h), 2, border_radius=8)
        self.screen.blit(bs, rect.topleft)
        # Text
        t = self.font_sm.render("HINT", True, HINT_COL)
        self.screen.blit(t, (rect.centerx - t.get_width() // 2, rect.centery - t.get_height() // 2))

    def _draw_hint_demo(self):
        """Draw the AI demo overlay — a mini window showing AI playing the level."""
        # Dim the background
        dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 160))
        self.screen.blit(dim, (0, 0))

        # Dialog box
        margin = 40
        dw = WIDTH - margin * 2
        dh = HEIGHT - margin * 2
        dx, dy = margin, margin
        pygame.draw.rect(self.screen, DEMO_BG, (dx, dy, dw, dh), border_radius=10)
        pygame.draw.rect(self.screen, HINT_BORDER, (dx, dy, dw, dh), 2, border_radius=10)

        # Title bar
        title = self.font.render("AI Demo — Watch & Learn", True, HINT_COL)
        self.screen.blit(title, (dx + 12, dy + 8))
        close_text = self.font_sm.render("Click or ESC to close", True, DIM)
        self.screen.blit(close_text, (dx + dw - close_text.get_width() - 12, dy + 12))

        # Render the level miniature inside the dialog
        view_x = dx + 8
        view_y = dy + 36
        view_w = dw - 16
        view_h = dh - 44

        # Calculate scale to fit level in view
        scale_x = view_w / max(1, self.level_w)
        scale_y = view_h / max(1, self.level_h)
        scale = min(scale_x, scale_y, 1.0)
        # Center the level in the view
        scaled_lw = int(self.level_w * scale)
        scaled_lh = int(self.level_h * scale)
        ox = view_x + (view_w - scaled_lw) // 2
        oy = view_y + (view_h - scaled_lh) // 2

        # Draw tiles (miniature)
        for t in self.tiles:
            tx = int(t.rect.x * scale) + ox
            ty = int(t.rect.y * scale) + oy
            tw = max(1, int(TILE * scale))
            th = max(1, int(TILE * scale))
            if t.kind == "platform":
                pygame.draw.rect(self.screen, PLATFORM_COL, (tx, ty, tw, th))
            elif t.kind == "spike":
                pts = [(tx + tw // 2, ty + 2), (tx + 2, ty + th - 1), (tx + tw - 2, ty + th - 1)]
                pygame.draw.polygon(self.screen, SPIKE_COL, pts)
            elif t.kind == "goal":
                pygame.draw.rect(self.screen, GOAL_COL, (tx + 2, ty + 2, tw - 4, th - 4), border_radius=3)
            elif t.kind == "coin" and not t.collected:
                pygame.draw.circle(self.screen, COIN_COL, (tx + tw // 2, ty + th // 2), max(2, int(4 * scale)))
            elif t.kind == "spell" and not t.collected:
                pygame.draw.circle(self.screen, SPELL_COL, (tx + tw // 2, ty + th // 2), max(2, int(5 * scale)))

        # Draw AI player at current demo frame
        fx, fy = self.hint_demo_frames[self.hint_demo_idx]
        px = int(fx * scale) + ox
        py = int(fy * scale) + oy
        pw = max(2, int(Player.W * scale))
        ph = max(3, int(Player.H * scale))
        pygame.draw.rect(self.screen, PLAYER_COL, (px, py, pw, ph), border_radius=max(1, int(3 * scale)))

        # Draw trail (last 30 frames)
        trail_start = max(0, self.hint_demo_idx - 30)
        for i in range(trail_start, self.hint_demo_idx):
            tfx, tfy = self.hint_demo_frames[i]
            tpx = int(tfx * scale) + ox + pw // 2
            tpy = int(tfy * scale) + oy + ph // 2
            alpha = int(40 + 60 * (i - trail_start) / max(1, self.hint_demo_idx - trail_start))
            trail_s = pygame.Surface((4, 4), pygame.SRCALPHA)
            pygame.draw.circle(trail_s, (*PLAYER_COL, alpha), (2, 2), 2)
            self.screen.blit(trail_s, (tpx - 2, tpy - 2))

        # Progress bar
        progress = self.hint_demo_idx / max(1, len(self.hint_demo_frames) - 1)
        bar_y = dy + dh - 14
        bar_x = dx + 12
        bar_w = dw - 24
        pygame.draw.rect(self.screen, BAR_BG, (bar_x, bar_y, bar_w, 6), border_radius=3)
        pygame.draw.rect(self.screen, HINT_COL, (bar_x, bar_y, int(bar_w * progress), 6), border_radius=3)

    def _draw_overlay(self, title, subtitle, color):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        self.screen.blit(overlay, (0, 0))
        t = self.font_big.render(title, True, color)
        self.screen.blit(t, (WIDTH//2 - t.get_width()//2, HEIGHT//2 - 40))
        s = self.font.render(subtitle, True, DIM)
        self.screen.blit(s, (WIDTH//2 - s.get_width()//2, HEIGHT//2 + 10))

    def _draw_gameover(self):
        t = self.font_big.render("You Escaped the Decay!", True, SUCCESS)
        self.screen.blit(t, (WIDTH//2 - t.get_width()//2, 120))

        lines = [
            f"Total Coins: {self.total_coins}",
            f"Deaths: {self.deaths}",
            f"Levels Completed: {len(LEVELS)}",
        ]
        for i, line in enumerate(lines):
            s = self.font.render(line, True, WHITE)
            self.screen.blit(s, (WIDTH//2 - s.get_width()//2, 220 + i * 35))

        prompt = self.font.render("Press ENTER for menu", True, DIM)
        if pygame.time.get_ticks() % 1000 < 600:
            self.screen.blit(prompt, (WIDTH//2 - prompt.get_width()//2, 380))


if __name__ == "__main__":
    Game().run()
