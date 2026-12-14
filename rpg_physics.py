#!/usr/bin/python3
# coding=utf-8
"""
rpg_physics.py — Top-Down 2.5D RPG Physics Engine (Pokemon / Zelda ALttP / Undertale)
- High-resolution tile collision & elevation grid (160x120 cells = 15px world tiles on 2400x1800 maps)
- Foot-only AABB colliders with sub-stepped single-axis resolution & flush wall snapping
- Zelda-style corner auto-nudging around doorways, arches, bridge entries, and trees
- Soft Minimum Translation Vector (MTV) entity separation (NPCs never trap the player)
- Elevation-aware / clearance-weighted A* pathfinding so wandering NPCs never get stuck
- Hover / flight physics (can_fly) for drones, sentinels & Apex Sovereign over rivers/canals
- Parabolic Z-axis ledge hops, terrain traction (stairs, bridges, shallow water, grass, ice),
  dash/roll, dt-independent knockback with wall recoil, hitstop, and damped RPGCamera.
"""

from enum import IntEnum
import heapq
import math
import random
import pygame


class TileType(IntEnum):
    EMPTY = 0          # Walkable ground
    SOLID = 1          # Walls, cliffs, building footprints, arch pillars, fences, trees
    WATER_DEEP = 2     # Impassable to walkers; passable to flyers (can_fly=True)
    WATER_SHALLOW = 3  # Walkable wading water (reduced speed + splash FX)
    STAIRS = 4         # Walkable incline cutting through cliffs (step lift + slight slowdown)
    BRIDGE = 5         # Walkable deck over water
    LEDGE_DOWN = 6     # One-way hop ledge (solid from S/E/W; press Down to jump)
    LEDGE_LEFT = 7     # One-way hop ledge (press Left to jump)
    LEDGE_RIGHT = 8    # One-way hop ledge (press Right to jump)
    ICE = 9            # Low-friction sliding terrain
    TALL_GRASS = 10    # Walkable with slight drag + rustle FX


class TileCollisionMap:
    """High-resolution tile collision & walkability map."""

    def __init__(self, cols, rows, tile_size=15):
        self.cols = cols
        self.rows = rows
        self.tile_size = tile_size
        self.world_w = cols * tile_size
        self.world_h = rows * tile_size
        self.grid = [[TileType.EMPTY for _ in range(cols)] for _ in range(rows)]

    def fill_rect_src(self, x0, y0, x1, y1, ttype, src_w=1600, src_h=1200):
        """Stamp a TileType using exact source-image pixel coords (1600x1200)."""
        c0 = max(0, int(math.floor(x0 * self.cols / src_w)))
        c1 = min(self.cols - 1, int(math.ceil(x1 * self.cols / src_w)) - 1)
        r0 = max(0, int(math.floor(y0 * self.rows / src_h)))
        r1 = min(self.rows - 1, int(math.ceil(y1 * self.rows / src_h)) - 1)
        for r in range(r0, r1 + 1):
            row = self.grid[r]
            for c in range(c0, c1 + 1):
                row[c] = ttype


    def fill_poly_src(self, points, ttype, src_w=1600, src_h=1200):
        """Rasterize a polygon defined in source-image pixels (1600x1200) onto the grid."""
        if len(points) < 3:
            return
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        c0 = max(0, int(math.floor(min(xs) * self.cols / src_w)))
        c1 = min(self.cols - 1, int(math.ceil(max(xs) * self.cols / src_w)))
        r0 = max(0, int(math.floor(min(ys) * self.rows / src_h)))
        r1 = min(self.rows - 1, int(math.ceil(max(ys) * self.rows / src_h)))
        n = len(points)
        for r in range(r0, r1 + 1):
            py = (r + 0.5) * src_h / self.rows
            row = self.grid[r]
            for c in range(c0, c1 + 1):
                px = (c + 0.5) * src_w / self.cols
                inside = False
                j = n - 1
                for i in range(n):
                    xi, yi = points[i]
                    xj, yj = points[j]
                    if ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / (yj - yi + 1e-9) + xi):
                        inside = not inside
                    j = i
                if inside:
                    row[c] = ttype

    def add_bridge_src(self, x1, y1, x2, y2, deck_half_w=24, rail_w=14, src_w=1600, src_h=1200):
        """
        Stamp an oriented bridge (horizontal, vertical, OR diagonal) from (x1,y1) to (x2,y2):
        - SOLID railings along BOTH long sides so the player can NEVER step off into water!
        - Walkable BRIDGE deck strictly down the center.
        """
        dx, dy = float(x2 - x1), float(y2 - y1)
        length = max(1.0, math.hypot(dx, dy))
        ux, uy = dx / length, dy / length      # Along bridge
        nx, ny = -uy, ux                        # Perpendicular to bridge

        def box_poly(t0, t1, s0, s1):
            return [
                (x1 + ux * t0 + nx * s0, y1 + uy * t0 + ny * s0),
                (x1 + ux * t1 + nx * s0, y1 + uy * t1 + ny * s0),
                (x1 + ux * t1 + nx * s1, y1 + uy * t1 + ny * s1),
                (x1 + ux * t0 + nx * s1, y1 + uy * t0 + ny * s1),
            ]

        # 1. Solid side railings strictly over water (generous end inset so entrances funnel effortlessly)
        inset = min(38.0, length * 0.22)
        if length - 2.0 * inset > 12.0:
            self.fill_poly_src(box_poly(inset, length - inset, deck_half_w, deck_half_w + rail_w), TileType.SOLID, src_w, src_h)
            self.fill_poly_src(box_poly(inset, length - inset, -(deck_half_w + rail_w), -deck_half_w), TileType.SOLID, src_w, src_h)
        # 2. Inner walkable plank deck extended cleanly onto both shores
        self.fill_poly_src(box_poly(-14.0, length + 14.0, -deck_half_w, deck_half_w), TileType.BRIDGE, src_w, src_h)

    def fill_border(self, thickness=1, ttype=TileType.SOLID):
        for r in range(self.rows):
            for c in range(self.cols):
                if r < thickness or r >= self.rows - thickness or c < thickness or c >= self.cols - thickness:
                    self.grid[r][c] = ttype

    def tile_at_grid(self, c, r):
        if 0 <= c < self.cols and 0 <= r < self.rows:
            return self.grid[r][c]
        return TileType.SOLID

    def tile_at_world(self, wx, wy):
        return self.tile_at_grid(int(wx // self.tile_size), int(wy // self.tile_size))

    def is_blocking(self, ttype, can_fly=False, hopping=False):
        if ttype == TileType.SOLID:
            return True
        if ttype == TileType.WATER_DEEP:
            return not can_fly
        if ttype in (TileType.LEDGE_DOWN, TileType.LEDGE_LEFT, TileType.LEDGE_RIGHT):
            return not (hopping or can_fly)
        return False

    def is_cell_walkable(self, c, r, can_fly=False):
        if c < 0 or c >= self.cols or r < 0 or r >= self.rows:
            return False
        return not self.is_blocking(self.grid[r][c], can_fly=can_fly, hopping=False)

    def find_nearest_walkable(self, wx, wy, can_fly=False, max_rad=24, margin=1):
        """Find nearest walkable world center with clearance so nobody spawns inside a wall."""
        sc = max(1, min(self.cols - 2, int(wx // self.tile_size)))
        sr = max(1, min(self.rows - 2, int(wy // self.tile_size)))

        def clear_at(c, r, m):
            for dr in range(-m, m + 1):
                for dc in range(-m, m + 1):
                    if not self.is_cell_walkable(c + dc, r + dr, can_fly=can_fly):
                        return False
            return True

        for m in (margin, 0):
            if clear_at(sc, sr, m):
                return (sc + 0.5) * self.tile_size, (sr + 0.5) * self.tile_size
            for rad in range(1, max_rad + 1):
                for dr in range(-rad, rad + 1):
                    for dc in range(-rad, rad + 1):
                        if abs(dr) != rad and abs(dc) != rad:
                            continue
                        nc, nr = sc + dc, sr + dr
                        if 1 <= nc < self.cols - 1 and 1 <= nr < self.rows - 1:
                            if clear_at(nc, nr, m):
                                return (nc + 0.5) * self.tile_size, (nr + 0.5) * self.tile_size
        return wx, wy

    def has_line_of_sight(self, x1, y1, x2, y2):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(4, int(dist / 12.0))
        for i in range(1, steps):
            t = i / steps
            tt = self.tile_at_world(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t)
            if tt == TileType.SOLID:
                return False
        return True


def find_path_astar(cmap, start_x, start_y, goal_x, goal_y, can_fly=False, max_nodes=320):
    """
    Clearance-weighted A* pathfinder on the fine collision grid.
    Prefers 1-tile clearance from walls so NPCs smoothly navigate alleys,
    doorways, and bridges without scraping or getting stuck.
    """
    ts = cmap.tile_size
    sc = max(0, min(cmap.cols - 1, int(start_x // ts)))
    sr = max(0, min(cmap.rows - 1, int(start_y // ts)))
    gc = max(0, min(cmap.cols - 1, int(goal_x // ts)))
    gr = max(0, min(cmap.rows - 1, int(goal_y // ts)))

    if (sc, sr) == (gc, gr) or not cmap.is_cell_walkable(gc, gr, can_fly=can_fly):
        return []

    open_heap = [(abs(gc - sc) + abs(gr - sr), 0.0, sc, sr)]
    g_cost = {(sc, sr): 0.0}
    parent = {(sc, sr): None}
    explored = 0

    while open_heap and explored < max_nodes:
        _, g, c, r = heapq.heappop(open_heap)
        if g > g_cost.get((c, r), 1e9):
            continue
        explored += 1
        if (c, r) == (gc, gr):
            raw = []
            cur = (c, r)
            while cur and cur != (sc, sr):
                raw.append(((cur[0] + 0.5) * ts, (cur[1] + 0.5) * ts))
                cur = parent[cur]
            raw.reverse()
            # Simplify collinear waypoints for smooth walking
            if len(raw) <= 2:
                return raw
            out = [raw[0]]
            for i in range(1, len(raw) - 1):
                ax, ay = out[-1]
                bx, by = raw[i]
                cx, cy = raw[i + 1]
                if (bx - ax) * (cy - by) != (by - ay) * (cx - bx):
                    out.append((bx, by))
            out.append(raw[-1])
            return out

        for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nc, nr = c + dc, r + dr
            if not cmap.is_cell_walkable(nc, nr, can_fly=can_fly):
                continue
            # Slight penalty for hugging solid walls so NPCs walk down road centers
            wall_pen = 0.0
            if not can_fly:
                for wc, wr in ((nc + 1, nr), (nc - 1, nr), (nc, nr + 1), (nc, nr - 1)):
                    if not cmap.is_cell_walkable(wc, wr, can_fly=False):
                        wall_pen += 0.35
            ng = g + 1.0 + wall_pen
            if ng < g_cost.get((nc, nr), 1e9):
                g_cost[(nc, nr)] = ng
                parent[(nc, nr)] = (c, r)
                h = abs(gc - nc) + abs(gr - nr)
                heapq.heappush(open_heap, (ng + h, ng, nc, nr))

    return []


class PhysicsBody:
    """
    Kinematic 2.5D top-down RPG body.
    (x, y) is the CENTER of the character's foot hitbox.
    z >= 0 is elevation above the ground (for ledge hops, hover bob, knock-ups).
    """

    def __init__(
        self,
        x,
        y,
        half_w=8.5,
        half_h=5.5,
        max_speed=195.0,
        inv_mass=0.5,
        can_fly=False,
        corner_nudge=12.0,
    ):
        self.x = float(x)
        self.y = float(y)
        self.z = 0.0
        self.half_w = float(half_w)
        self.half_h = float(half_h)

        self.vx = 0.0
        self.vy = 0.0
        self.kvx = 0.0
        self.kvy = 0.0

        self.max_speed = float(max_speed)
        self.inv_mass = float(inv_mass)
        self.can_fly = can_fly
        self.corner_nudge = float(corner_nudge)
        self.facing = "down"

        # Terrain & state flags
        self.ground_tile = TileType.EMPTY
        self.moving = False
        self.on_stairs = False
        self.on_bridge = False
        self.in_shallow_water = False
        self.in_tall_grass = False
        self.just_landed = False
        self.wall_bonked = False

        # One-way ledge hop state
        self._ledge_push_timer = 0.0
        self.hopping = False
        self._hop_t = 0.0
        self._hop_dur = 0.34
        self._hop_start = (0.0, 0.0)
        self._hop_end = (0.0, 0.0)
        self._hop_peak = 24.0

        # Dash / roll state
        self.dash_timer = 0.0
        self.dash_cd = 0.0
        self._dash_dir = (0.0, 0.0)

    @property
    def foot_rect(self):
        return pygame.Rect(
            int(self.x - self.half_w),
            int(self.y - self.half_h),
            int(self.half_w * 2),
            int(self.half_h * 2),
        )

    def apply_knockback(self, from_x, from_y, force=280.0):
        dx = self.x - from_x
        dy = self.y - from_y
        dist = max(1.0, math.hypot(dx, dy))
        self.kvx = (dx / dist) * force
        self.kvy = (dy / dist) * force

    def trigger_dash(self, ix=0.0, iy=0.0, duration=0.17, cooldown=0.52):
        if self.dash_cd > 0 or self.hopping:
            return False
        if abs(ix) < 0.05 and abs(iy) < 0.05:
            dmap = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
            ix, iy = dmap.get(self.facing, (0, 1))
        d = max(1.0, math.hypot(ix, iy))
        self._dash_dir = (ix / d, iy / d)
        self.dash_timer = duration
        self.dash_cd = cooldown
        return True

    def _overlaps_solid(self, cmap, cx, cy):
        ts = cmap.tile_size
        eps = 0.02
        c0 = int((cx - self.half_w + eps) // ts)
        c1 = int((cx + self.half_w - eps) // ts)
        r0 = int((cy - self.half_h + eps) // ts)
        r1 = int((cy + self.half_h - eps) // ts)
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1):
                if cmap.is_blocking(cmap.tile_at_grid(c, r), self.can_fly, self.hopping):
                    return True, c, r
        return False, -1, -1

    def _try_ledge_hop(self, cmap, ix, iy, dt):
        ts = cmap.tile_size
        probe_x = self.x + ix * (self.half_w + 4)
        probe_y = self.y + iy * (self.half_h + 4)
        t = cmap.tile_at_world(probe_x, probe_y)

        valid = (
            (t == TileType.LEDGE_DOWN and iy > 0.4)
            or (t == TileType.LEDGE_LEFT and ix < -0.4)
            or (t == TileType.LEDGE_RIGHT and ix > 0.4)
        )
        if not valid:
            self._ledge_push_timer = 0.0
            return False

        self._ledge_push_timer += dt
        if self._ledge_push_timer < 0.10:
            return False

        step_x = 0 if t == TileType.LEDGE_DOWN else (-1 if t == TileType.LEDGE_LEFT else 1)
        step_y = 1 if t == TileType.LEDGE_DOWN else 0
        tc = int(probe_x // ts) + step_x * 2
        tr = int(probe_y // ts) + step_y * 2
        land_x = (tc + 0.5) * ts if step_x != 0 else self.x
        land_y = (tr + 0.5) * ts if step_y != 0 else self.y

        if not self._overlaps_solid(cmap, land_x, land_y)[0]:
            self.hopping = True
            self._hop_t = 0.0
            self._hop_start = (self.x, self.y)
            self._hop_end = (land_x, land_y)
            self._ledge_push_timer = 0.0
            self.vx = self.vy = 0.0
            return True
        return False

    def _move_axis(self, cmap, delta, axis, allow_nudge=True, dt=1 / 60):
        """Sub-stepped single-axis resolve with flush edge snap + Zelda corner auto-nudge."""
        if abs(delta) < 1e-6:
            return False
        ts = cmap.tile_size
        eps = 0.02
        steps = max(1, int(math.ceil(abs(delta) / 3.0)))
        step = delta / steps
        hit_wall = False

        for _ in range(steps):
            nx = self.x + (step if axis == 0 else 0.0)
            ny = self.y + (step if axis == 1 else 0.0)
            blocked, bc, br = self._overlaps_solid(cmap, nx, ny)
            if not blocked:
                self.x, self.y = nx, ny
                continue

            # Zelda-style Corner Correction: smoothly guide around doorway/bridge/tree corners
            nudged = False
            if allow_nudge and self.corner_nudge > 0:
                nudge_step = min(self.corner_nudge, 165.0 * dt)
                for sign in (-1.0, 1.0):
                    test_x = nx + (0.0 if axis == 0 else sign * self.corner_nudge)
                    test_y = ny + (sign * self.corner_nudge if axis == 0 else 0.0)
                    if not self._overlaps_solid(cmap, test_x, test_y)[0]:
                        slide_x = self.x + (0.0 if axis == 0 else sign * nudge_step)
                        slide_y = self.y + (sign * nudge_step if axis == 0 else 0.0)
                        if not self._overlaps_solid(cmap, slide_x, slide_y)[0]:
                            self.x, self.y = slide_x, slide_y
                            nudged = True
                        break
            if nudged:
                continue

            # Flush snap against blocking tile edge
            if axis == 0:
                self.x = (bc * ts - self.half_w - eps) if step > 0 else ((bc + 1) * ts + self.half_w + eps)
            else:
                self.y = (br * ts - self.half_h - eps) if step > 0 else ((br + 1) * ts + self.half_h + eps)
            hit_wall = True
            break

        return hit_wall

    def update(self, dt, cmap, input_x=0.0, input_y=0.0, speed_mult=1.0):
        self.just_landed = False
        self.wall_bonked = False
        if self.dash_cd > 0:
            self.dash_cd = max(0.0, self.dash_cd - dt)

        # 1. Active ledge hop arc
        if self.hopping:
            self._hop_t += dt / self._hop_dur
            if self._hop_t >= 1.0:
                self.x, self.y = self._hop_end
                self.z = 0.0
                self.hopping = False
                self.just_landed = True
            else:
                t = self._hop_t
                self.x = self._hop_start[0] + (self._hop_end[0] - self._hop_start[0]) * t
                self.y = self._hop_start[1] + (self._hop_end[1] - self._hop_start[1]) * t
                self.z = 4.0 * self._hop_peak * t * (1.0 - t)
            return

        # 2. Sample ground surface
        self.ground_tile = cmap.tile_at_world(self.x, self.y)
        self.on_stairs = (self.ground_tile == TileType.STAIRS) and not self.can_fly
        self.on_bridge = (self.ground_tile == TileType.BRIDGE) and not self.can_fly
        self.in_shallow_water = (self.ground_tile == TileType.WATER_SHALLOW) and not self.can_fly
        self.in_tall_grass = (self.ground_tile == TileType.TALL_GRASS) and not self.can_fly

        terrain_speed = 1.0
        accel_rate = 25.0
        decel_rate = 28.0
        if not self.can_fly:
            if self.ground_tile == TileType.STAIRS:
                terrain_speed = 0.80
            elif self.ground_tile == TileType.WATER_SHALLOW:
                terrain_speed = 0.65
                accel_rate, decel_rate = 14.0, 18.0
            elif self.ground_tile == TileType.TALL_GRASS:
                terrain_speed = 0.90
            elif self.ground_tile == TileType.ICE:
                terrain_speed = 1.15
                accel_rate, decel_rate = 3.2, 1.6

        # 3. Normalize directional input
        mag = math.hypot(input_x, input_y)
        if mag > 1e-4:
            ix, iy = input_x / mag, input_y / mag
            if abs(ix) >= abs(iy):
                self.facing = "right" if ix > 0 else "left"
            else:
                self.facing = "down" if iy > 0 else "up"
        else:
            ix, iy = 0.0, 0.0

        if mag > 1e-4 and not self.can_fly and self._try_ledge_hop(cmap, ix, iy, dt):
            return

        # 4. Compute velocity (dash or damped walk)
        if self.dash_timer > 0:
            self.dash_timer = max(0.0, self.dash_timer - dt)
            d_spd = self.max_speed * 2.15
            self.vx = self._dash_dir[0] * d_spd
            self.vy = self._dash_dir[1] * d_spd
        else:
            tvx = ix * self.max_speed * speed_mult * terrain_speed
            tvy = iy * self.max_speed * speed_mult * terrain_speed
            rate = accel_rate if mag > 1e-4 else decel_rate
            blend = 1.0 - math.exp(-rate * dt)
            self.vx += (tvx - self.vx) * blend
            self.vy += (tvy - self.vy) * blend
            if mag <= 1e-4 and math.hypot(self.vx, self.vy) < 4.0:
                self.vx = self.vy = 0.0

        # 5. Frame-rate-independent knockback decay
        k_decay = math.exp(-9.5 * dt)
        self.kvx *= k_decay
        self.kvy *= k_decay
        if abs(self.kvx) < 3.0:
            self.kvx = 0.0
        if abs(self.kvy) < 3.0:
            self.kvy = 0.0

        # 6. Move & resolve against tile map
        dx = (self.vx + self.kvx) * dt
        dy = (self.vy + self.kvy) * dt
        pure_x = abs(ix) > 0.5 and abs(iy) < 0.25
        pure_y = abs(iy) > 0.5 and abs(ix) < 0.25

        hit_x = self._move_axis(cmap, dx, 0, allow_nudge=pure_x, dt=dt)
        hit_y = self._move_axis(cmap, dy, 1, allow_nudge=pure_y, dt=dt)

        if hit_x:
            self.vx = 0.0
            if abs(self.kvx) > 80:
                self.kvx *= -0.35
                self.wall_bonked = True
        if hit_y:
            self.vy = 0.0
            if abs(self.kvy) > 80:
                self.kvy *= -0.35
                self.wall_bonked = True

        self.moving = math.hypot(self.vx, self.vy) > 12.0


def resolve_entity_separation(bodies, cmap):
    """Soft AABB MTV separation so NPCs, chests & player never wedge or trap each other."""
    n = len(bodies)
    for i in range(n):
        a = bodies[i]
        if a.hopping:
            continue
        for j in range(i + 1, n):
            b = bodies[j]
            if b.hopping or (a.inv_mass == 0 and b.inv_mass == 0):
                continue
            dx = b.x - a.x
            dy = b.y - a.y
            ox = (a.half_w + b.half_w) - abs(dx)
            oy = (a.half_h + b.half_h) - abs(dy)
            if ox <= 0 or oy <= 0:
                continue
            total_inv = a.inv_mass + b.inv_mass
            if total_inv <= 0:
                continue
            if ox < oy:
                sign = 1.0 if dx >= 0 else -1.0
                a._move_axis(cmap, -sign * ox * (a.inv_mass / total_inv), 0, allow_nudge=False)
                b._move_axis(cmap, sign * ox * (b.inv_mass / total_inv), 0, allow_nudge=False)
            else:
                sign = 1.0 if dy >= 0 else -1.0
                a._move_axis(cmap, -sign * oy * (a.inv_mass / total_inv), 1, allow_nudge=False)
                b._move_axis(cmap, sign * oy * (b.inv_mass / total_inv), 1, allow_nudge=False)


class RPGCamera:
    """Smooth critically damped camera with directional lookahead and trauma screen shake."""

    def __init__(self, view_w, view_h, smooth=8.5, lookahead=20.0):
        self.view_w = view_w
        self.view_h = view_h
        self.smooth = smooth
        self.lookahead = lookahead
        self.x = 0.0
        self.y = 0.0
        self.trauma = 0.0
        self.shake_x = 0
        self.shake_y = 0

    def snap(self, target_x, target_y, world_w, world_h):
        self.x = max(0.0, min(max(0, world_w - self.view_w), target_x - self.view_w * 0.5))
        self.y = max(0.0, min(max(0, world_h - self.view_h), target_y - self.view_h * 0.5))

    def add_trauma(self, amount):
        self.trauma = min(1.0, self.trauma + amount)

    def update(self, dt, body, world_w, world_h):
        look = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
        lx, ly = look.get(body.facing, (0, 0))
        tx = body.x + lx * self.lookahead - self.view_w * 0.5
        ty = body.y + ly * self.lookahead - self.view_h * 0.5
        tx = max(0.0, min(max(0, world_w - self.view_w), tx))
        ty = max(0.0, min(max(0, world_h - self.view_h), ty))

        t = 1.0 - math.exp(-self.smooth * dt)
        self.x += (tx - self.x) * t
        self.y += (ty - self.y) * t

        if self.trauma > 0:
            self.trauma = max(0.0, self.trauma - 2.4 * dt)
            mag = (self.trauma ** 2) * 14.0
            self.shake_x = int(random.uniform(-mag, mag))
            self.shake_y = int(random.uniform(-mag, mag))
        else:
            self.shake_x = self.shake_y = 0

    @property
    def offset(self):
        return int(self.x) + self.shake_x, int(self.y) + self.shake_y


def draw_physics_debug(screen, cmap, bodies, cam_offset, doors=None, portals=None, overheads=None):
    """Toggle with [F1] to inspect exact tile walls, stairs, bridges, doors, portals & 2.5D cutouts."""
    ox, oy = cam_offset
    ts = cmap.tile_size
    sw, sh = screen.get_size()
    c0 = max(0, ox // ts)
    c1 = min(cmap.cols - 1, (ox + sw) // ts + 1)
    r0 = max(0, oy // ts)
    r1 = min(cmap.rows - 1, (oy + sh) // ts + 1)

    dcols = {
        TileType.SOLID: (255, 60, 60),
        TileType.WATER_DEEP: (60, 140, 255),
        TileType.WATER_SHALLOW: (80, 235, 255),
        TileType.STAIRS: (255, 225, 60),
        TileType.BRIDGE: (205, 145, 80),
        TileType.LEDGE_DOWN: (255, 140, 0),
    }

    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            col = dcols.get(cmap.grid[r][c])
            if col:
                pygame.draw.rect(screen, col, (c * ts - ox, r * ts - oy, ts, ts), 1)

    if overheads:
        for ov in overheads:
            rr = ov["rect"].move(-ox, -oy)
            if rr.colliderect(pygame.Rect(0, 0, sw, sh)):
                pygame.draw.rect(screen, (215, 95, 255), rr, 1)
                sy = int(ov["sort_y"] - oy)
                pygame.draw.line(screen, (255, 160, 255), (rr.left, sy), (rr.right, sy), 2)

    if doors:
        for d in doors:
            dr = d["anim_rect"].move(-ox, -oy)
            pygame.draw.rect(screen, (255, 235, 70), dr, 2)
            pygame.draw.circle(screen, (80, 255, 140), (int(d["exit_x"] - ox), int(d["exit_y"] - oy)), 4)

    if portals:
        for p in portals:
            pr = p["rect"].move(-ox, -oy)
            pygame.draw.rect(screen, (80, 240, 255), pr, 2)

    for b in bodies:
        fr = b.foot_rect.move(-ox, -oy)
        pygame.draw.rect(screen, (0, 255, 120), fr, 2)
        if b.z > 0:
            pygame.draw.circle(screen, (255, 255, 0), (int(b.x - ox), int(b.y - b.z - oy)), 4)
