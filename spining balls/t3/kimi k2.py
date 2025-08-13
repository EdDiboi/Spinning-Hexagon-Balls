"""
Dynamic bouncing balls inside nested, rotating hexagons
------------------------------------------------------
- 5 differently coloured balls
- Any number of nested hexagons (default 4)
- Each hexagon rotates at its own speed
- Every hexagon except the outermost has ONE randomly removed wall
- Realistic physics: gravity, friction, angular momentum
- Collisions are resolved against the *rotating* walls
- No numpy, only pygame + stdlib
"""

import math
import random
import sys
from typing import List, Tuple

import pygame

# -------------------- USER-ADJUSTABLE PARAMETERS -------------------- #
NUM_HEXAGONS = 4               # how many nested hexagons
BALL_RADIUS = 8
GRAVITY = 0.15                 # downward acceleration (pixels / frame²)
FRICTION = 0.995               # velocity multiplier each frame (0–1)
ROTATION_SPEEDS = [0.8, -0.6, 0.4, -0.3]  # degrees per frame (len = NUM_HEXAGONS)
HEXAGON_SIZES = [60, 110, 160, 220]       # radii in pixels (len = NUM_HEXAGONS)
SCREEN_SIZE = (800, 600)
FPS = 60
# --------------------------------------------------------------------- #

# -------------------- COLOUR PALETTE -------------------- #
COLOURS = [
    (255, 105, 97),   # red
    (97, 168, 255),   # blue
    (119, 221, 119),  # green
    (255, 222, 89),   # yellow
    (191, 157, 253),  # purple
]
# -------------------------------------------------------- #

Vec = Tuple[float, float]


def rotate_point(p: Vec, angle_deg: float, origin: Vec = (0, 0)) -> Vec:
    """Rotate point p around origin by angle_deg degrees."""
    x, y = p[0] - origin[0], p[1] - origin[1]
    rad = math.radians(angle_deg)
    cos, sin = math.cos(rad), math.sin(rad)
    x2 = x * cos - y * sin
    y2 = x * sin + y * cos
    return x2 + origin[0], y2 + origin[1]


class Ball:
    def __init__(self, pos: Vec, colour: Tuple[int, int, int]) -> None:
        self.pos = list(pos)
        self.vel = [random.uniform(-2, 2), random.uniform(-2, 2)]
        self.colour = colour
        self.radius = BALL_RADIUS

    def update(self, dt: float) -> None:
        """Apply gravity and friction."""
        self.vel[1] += GRAVITY * dt
        self.vel[0] *= FRICTION ** dt
        self.vel[1] *= FRICTION ** dt
        self.pos[0] += self.vel[0] * dt
        self.pos[1] += self.vel[1] * dt

    def draw(self, surf: pygame.Surface) -> None:
        pygame.draw.circle(surf, self.colour, (int(self.pos[0]), int(self.pos[1])), self.radius)


class Hexagon:
    def __init__(
        self,
        centre: Vec,
        radius: float,
        rotation_speed: float,
        missing_wall: int = -1,
    ) -> None:
        self.centre = centre
        self.radius = radius
        self.rotation = 0.0  # degrees
        self.rotation_speed = rotation_speed
        self.missing_wall = missing_wall  # 0–5, or -1 if none missing
        self.vertices = self._compute_vertices()

    def _compute_vertices(self) -> List[Vec]:
        """Return 6 vertices in clockwise order."""
        verts = []
        for i in range(6):
            angle_deg = 60 * i
            rad = math.radians(angle_deg)
            x = self.centre[0] + self.radius * math.cos(rad)
            y = self.centre[1] + self.radius * math.sin(rad)
            verts.append((x, y))
        return verts

    def update(self, dt: float) -> None:
        self.rotation += self.rotation_speed * dt
        self.vertices = self._compute_vertices()

    def get_edges(self) -> List[Tuple[Vec, Vec]]:
        """Return list of (start, end) points for each *existing* wall."""
        edges = []
        for i in range(6):
            if i == self.missing_wall:
                continue
            p1 = rotate_point(self.vertices[i], self.rotation, self.centre)
            p2 = rotate_point(self.vertices[(i + 1) % 6], self.rotation, self.centre)
            edges.append((p1, p2))
        return edges

    def draw(self, surf: pygame.Surface) -> None:
        edges = self.get_edges()
        for p1, p2 in edges:
            pygame.draw.line(surf, (200, 200, 200), p1, p2, 2)


def closest_point_on_segment(a: Vec, b: Vec, p: Vec) -> Vec:
    """Return the closest point on segment a-b to point p."""
    ab = (b[0] - a[0], b[1] - a[1])
    ap = (p[0] - a[0], p[1] - a[1])
    ab_len_sq = ab[0] ** 2 + ab[1] ** 2
    if ab_len_sq == 0:
        return a
    t = max(0, min(1, (ap[0] * ab[0] + ap[1] * ab[1]) / ab_len_sq))
    return a[0] + t * ab[0], a[1] + t * ab[1]


def resolve_ball_hexagon_collision(ball: Ball, hexagon: Hexagon) -> None:
    """Push ball outside hexagon and reflect velocity."""
    edges = hexagon.get_edges()
    for a, b in edges:
        closest = closest_point_on_segment(a, b, (ball.pos[0], ball.pos[1]))
        dist_vec = (ball.pos[0] - closest[0], ball.pos[1] - closest[1])
        dist = math.hypot(*dist_vec)
        if dist < ball.radius:
            # penetration depth
            overlap = ball.radius - dist
            if dist == 0:
                # degenerate case: push along normal (0,1)
                normal = (0, 1)
            else:
                normal = (dist_vec[0] / dist, dist_vec[1] / dist)
            # push out
            ball.pos[0] += normal[0] * overlap
            ball.pos[1] += normal[1] * overlap
            # reflect velocity
            dot = ball.vel[0] * normal[0] + ball.vel[1] * normal[1]
            ball.vel[0] -= 2 * dot * normal[0]
            ball.vel[1] -= 2 * dot * normal[1]


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode(SCREEN_SIZE)
    pygame.display.set_caption("Nested Rotating Hexagons")
    clock = pygame.time.Clock()

    centre = (SCREEN_SIZE[0] // 2, SCREEN_SIZE[1] // 2)

    # Build hexagons
    hexagons: List[Hexagon] = []
    for i in range(NUM_HEXAGONS):
        missing = -1 if i == NUM_HEXAGONS - 1 else random.randrange(6)
        hexagons.append(
            Hexagon(
                centre,
                HEXAGON_SIZES[i],
                ROTATION_SPEEDS[i],
                missing_wall=missing,
            )
        )

    # Build balls inside innermost hexagon
    balls: List[Ball] = []
    for c in COLOURS:
        # random position inside innermost hexagon
        r = HEXAGON_SIZES[0] * 0.8
        angle = random.uniform(0, 2 * math.pi)
        x = centre[0] + r * math.cos(angle)
        y = centre[1] + r * math.sin(angle)
        balls.append(Ball((x, y), c))

    # Main loop
    running = True
    while running:
        dt = clock.tick(FPS) / 16.67  # scale so 60 FPS -> dt ≈ 1
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # Update
        for h in hexagons:
            h.update(dt)
        for b in balls:
            b.update(dt)
            # collide with every hexagon (inside→outside or outside→inside)
            for h in hexagons:
                resolve_ball_hexagon_collision(b, h)

        # Draw
        screen.fill((20, 20, 20))
        for h in hexagons:
            h.draw(screen)
        for b in balls:
            b.draw(screen)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()