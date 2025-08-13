"""
Nested–hexagon bouncing‑ball simulation
=======================================

Five coloured balls begin inside the innermost hexagon.  Each concentric
hexagon (except the outer boundary) is missing exactly one randomly
chosen side, letting the balls migrate between layers while the frames
rotate at independent angular speeds.

Collision response takes the motion of the rotating walls into account,
adds optional friction and restitution, and applies gravity each frame.

Tested with:
    Python 3.9+
    pygame 2.5+

Run with:
    python nested_hexagon_balls.py
"""

import math
import random
import pygame

# ---------------------------------------------------------------------
# CONFIGURATION – tweak values here
# ---------------------------------------------------------------------
CONFIG = {
    # Window size and frame rate
    "WIDTH":              900,
    "HEIGHT":             900,
    "FPS":                120,

    # Physics
    "GRAVITY":            pygame.Vector2(0, 900),   # px s‑2 (positive is down)
    "LINEAR_DAMPING":     0.000,                    # 0 = no air drag, up to 1
    "RESTUTION":          0.95,                     # bounciness 0–1
    "WALL_FRICTION":      0.02,                     # tangential friction 0–1

    # Balls
    "BALL_COUNT":         5,
    "BALL_RADIUS":        16,
    "BALL_COLOURS":       [(235, 79, 55), (247, 181, 0), (102, 177, 241),
                           (0, 188, 138), (155, 108, 228)],

    # Hexagons (outer‑to‑inner)
    # Each tuple = (radius in px, angular speed deg s‑1  CCW  +ve)
    "HEXES":              [(400,  8),
                           (325, -14),
                           (250, 25),
                           (175, -40),
                           (100, 60)],             # innermost

    # Drawing options
    "BG_COLOUR":          (18, 18, 18),
    "LINE_WIDTH":         2,
    "WALL_COLOUR":        (240, 240, 240)
}
# ---------------------------------------------------------------------


# ---------------------------------------------------------------------
# Helper maths
# ---------------------------------------------------------------------
def rotate(vec: pygame.Vector2, angle_rad: float):
    """Return a new vector rotated around (0,0) by angle (radians)."""
    return pygame.Vector2(
        vec.x * math.cos(angle_rad) - vec.y * math.sin(angle_rad),
        vec.x * math.sin(angle_rad) + vec.y * math.cos(angle_rad)
    )

def reflect(vel: pygame.Vector2, normal: pygame.Vector2, restitution: float):
    """Reflect velocity across a surface normal with coefficient e."""
    return vel - (1 + restitution) * vel.dot(normal) * normal


# ---------------------------------------------------------------------
# Core classes
# ---------------------------------------------------------------------
class Ball:
    def __init__(self, pos: pygame.Vector2, vel: pygame.Vector2, radius:int,
                 colour: tuple[int, int, int]):
        self.pos = pos
        self.vel = vel
        self.radius = radius
        self.colour = colour

    def update(self, dt, gravity, damping):
        self.vel += gravity * dt
        self.vel *= max(0, 1 - damping * dt)
        self.pos += self.vel * dt

    def draw(self, surf, centre_screen):
        screen_pos = centre_screen + self.pos
        pygame.draw.circle(surf, self.colour, (int(screen_pos.x), int(screen_pos.y)),
                           self.radius)


class Hexagon:
    """Regular hexagon that can spin and has one missing side."""
    def __init__(self, radius: float, ang_speed_deg: float,
                 missing_side: int | None, colour: tuple[int,int,int],
                 line_width: int = 2):
        self.R = radius
        self.omega = math.radians(ang_speed_deg)  # rad s‑1
        self.angle = 0.0                           # current rotation
        self.missing_side = missing_side           # 0‑5 or None
        self.colour = colour
        self.line_w = line_width

        # precompute local vertices (flat‑topped orientation)
        self.local_vertices = [
            pygame.Vector2(self.R * math.cos(i * math.pi / 3),
                           self.R * math.sin(i * math.pi / 3))
            for i in range(6)
        ]

    # -----------------------------------------------------------------
    def update(self, dt):
        self.angle = (self.angle + self.omega * dt) % (2 * math.pi)

    # -----------------------------------------------------------------
    def walls_world(self):
        """Return a list of (p1, p2, wall_index) in world coords, skipping gap."""
        verts = [rotate(v, self.angle) for v in self.local_vertices]
        walls = []
        for i in range(6):
            if i == self.missing_side:
                continue
            p1 = verts[i]
            p2 = verts[(i + 1) % 6]
            walls.append((p1, p2, i))
        return walls

    # -----------------------------------------------------------------
    def collide_ball(self, ball: Ball, dt, restitution, friction):
        """Handle collision, modifying ball.pos and ball.vel in place."""
        centre = pygame.Vector2(0, 0)

        for p1, p2, idx in self.walls_world():
            # Closest point on segment
            seg = p2 - p1
            seg_len2 = seg.length_squared()
            if seg_len2 == 0:
                continue
            t = max(0, min(1, (ball.pos - p1).dot(seg) / seg_len2))
            closest = p1 + t * seg
            dist_vec = ball.pos - closest
            dist = dist_vec.length()

            # Skip if already outside or heading away
            if dist >= ball.radius:
                continue

            normal = dist_vec.normalize() if dist != 0 else (centre - p1).normalize()
            # Relative velocity between ball and wall point
            r = closest - centre
            wall_vel = self.omega * pygame.Vector2(-r.y, r.x)  # omega z cross r
            rel_vel = ball.vel - wall_vel

            # Only collide if approaching
            if rel_vel.dot(normal) >= 0:
                continue

            # Push ball out of penetration
            penetration = ball.radius - dist
            ball.pos += normal * penetration

            # Reflect velocity with restitution
            new_rel = reflect(rel_vel, normal, restitution)

            # Add simple tangential friction
            tangent = pygame.Vector2(-normal.y, normal.x)
            new_rel -= new_rel.dot(tangent) * friction * tangent

            ball.vel = new_rel + wall_vel


# ---------------------------------------------------------------------
# Simulation setup
# ---------------------------------------------------------------------
def build_sim():
    # Build hexagons outside→inside so walls list order matches CONFIG
    hexes: list[Hexagon] = []
    for idx, (R, deg_s) in enumerate(CONFIG["HEXES"]):
        missing = None if idx == 0 else random.randrange(6)
        hexes.append(
            Hexagon(radius=R,
                    ang_speed_deg=deg_s,
                    missing_side=missing,
                    colour=CONFIG["WALL_COLOUR"],
                    line_width=CONFIG["LINE_WIDTH"])
        )

    # Balls start randomly inside innermost hexagon
    inner_R = CONFIG["HEXES"][-1][0] - CONFIG["BALL_RADIUS"]*2
    balls: list[Ball] = []
    for i in range(CONFIG["BALL_COUNT"]):
        angle = random.uniform(0, 2 * math.pi)
        r     = random.uniform(0, inner_R)
        pos   = pygame.Vector2(r * math.cos(angle), r * math.sin(angle))
        vel   = pygame.Vector2(random.uniform(-200, 200), random.uniform(-200, 200))
        colour = CONFIG["BALL_COLOURS"][i % len(CONFIG["BALL_COLOURS"])]
        balls.append(Ball(pos, vel, CONFIG["BALL_RADIUS"], colour))

    return hexes, balls


# ---------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------
def main():
    pygame.init()
    screen = pygame.display.set_mode((CONFIG["WIDTH"], CONFIG["HEIGHT"]))
    clock  = pygame.time.Clock()
    centre_screen = pygame.Vector2(CONFIG["WIDTH"] // 2, CONFIG["HEIGHT"] // 2)

    hexes, balls = build_sim()

    running = True
    while running:
        dt = clock.tick(CONFIG["FPS"]) / 1000.0    # seconds since last frame

        # Input ----------------------------------------------------------------
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (
               e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                running = False

        # Update ---------------------------------------------------------------
        for hx in hexes:
            hx.update(dt)

        for b in balls:
            b.update(dt, CONFIG["GRAVITY"], CONFIG["LINEAR_DAMPING"])

            # Collide with each hexagon (outermost first for robustness)
            for hx in hexes:
                hx.collide_ball(b, dt, CONFIG["RESTUTION"], CONFIG["WALL_FRICTION"])

        # Draw -----------------------------------------------------------------
        screen.fill(CONFIG["BG_COLOUR"])

        # Draw hexagons
        for hx in hexes:
            verts = [centre_screen + rotate(v, hx.angle)
                     for v in hx.local_vertices]
            for i in range(6):
                if hx.missing_side is not None and i == hx.missing_side:
                    continue
                pygame.draw.line(screen, hx.colour,
                                 verts[i], verts[(i + 1) % 6],
                                 hx.line_w)

        # Draw balls
        for b in balls:
            b.draw(screen, centre_screen)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
