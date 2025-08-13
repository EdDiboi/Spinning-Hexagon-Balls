
import pygame
import math
import random
from typing import List, Tuple

################################################################################
# Adjustable parameters
################################################################################
WIDTH, HEIGHT             = 1000, 800          # Window size (pixels)
GRAVITY_STRENGTH          = 300.0              # pixels/s²
FRICTION_COEFFICIENT      = 0.999              # 1 → no friction, <1 → loses energy
RESTIUTION                = 0.92               # Elasticity of ball–wall collisions
BALL_RADIUS               = 12                 # pixels
BALL_COUNT                = 5
BALL_START_SPEED_RANGE    = (-120, 120)        # Initial vx, vy range
HEXAGON_RADII             = [120, 220, 320]    # Innermost → outermost (pixels)
HEXAGON_ROTATION_SPEEDS   = [ 45, -30, 15 ]    # degrees per second for each hex
BACKGROUND_COLOR          = (10, 10, 17)
FPS                       = 60
################################################################################


def vec_len(v):
    return math.hypot(v[0], v[1])


def vec_normalize(v):
    l = vec_len(v)
    if l == 0:
        return (0.0, 0.0)
    return (v[0]/l, v[1]/l)


def reflect(velocity, normal):
    # Reflect velocity over normal with restitution
    vn = velocity[0]*normal[0] + velocity[1]*normal[1]
    return (
        velocity[0] - (1 + RESTIUTION)*vn*normal[0],
        velocity[1] - (1 + RESTIUTION)*vn*normal[1]
    )


class Hexagon:
    def __init__(self, radius: float, rotation_speed_deg: float, missing_wall_idx: int):
        self.radius = radius
        self.omega = math.radians(rotation_speed_deg)  # rad/s
        self.angle = 0.0  # current rotation angle
        self.missing_idx = missing_wall_idx

    def update(self, dt: float):
        self.angle += self.omega * dt

    def walls(self) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
        """Return a list of line segments (two points) for the current walls."""
        walls = []
        for i in range(6):
            if i == self.missing_idx:
                continue
            a_angle = self.angle + i * math.tau / 6
            b_angle = self.angle + (i + 1) * math.tau / 6
            ax = WIDTH/2 + self.radius * math.cos(a_angle)
            ay = HEIGHT/2 + self.radius * math.sin(a_angle)
            bx = WIDTH/2 + self.radius * math.cos(b_angle)
            by = HEIGHT/2 + self.radius * math.sin(b_angle)
            walls.append(((ax, ay), (bx, by)))
        return walls

    def wall_velocity_at(self, point: Tuple[float, float]) -> Tuple[float, float]:
        """Linear velocity of rotating wall at a given point (due to rotation)."""
        cx, cy = WIDTH/2, HEIGHT/2
        rx, ry = point[0] - cx, point[1] - cy
        return (-self.omega*ry, self.omega*rx)


class Ball:
    def __init__(self, color: Tuple[int,int,int]):
        self.pos = [WIDTH/2, HEIGHT/2]  # start at center
        self.vel = [
            random.uniform(*BALL_START_SPEED_RANGE),
            random.uniform(*BALL_START_SPEED_RANGE)
        ]
        self.color = color

    def update(self, dt: float):
        self.vel[1] += GRAVITY_STRENGTH * dt
        self.vel[0] *= FRICTION_COEFFICIENT ** dt
        self.vel[1] *= FRICTION_COEFFICIENT ** dt
        self.pos[0] += self.vel[0] * dt
        self.pos[1] += self.vel[1] * dt

    def draw(self, surf: pygame.Surface):
        pygame.draw.circle(surf, self.color, (int(self.pos[0]), int(self.pos[1])), BALL_RADIUS)


def point_line_distance(p, a, b):
    ax, ay = a
    bx, by = b
    px, py = p
    abx, aby = bx - ax, by - ay
    apx, apy = px - ax, py - ay
    ab_len_sq = abx*abx + aby*aby
    if ab_len_sq == 0:
        return math.hypot(apx, apy), a, (0,0)
    t = max(0, min(1, (apx*abx + apy*aby) / ab_len_sq))
    closest = (ax + t*abx, ay + t*aby)
    dist_vec = (px - closest[0], py - closest[1])
    dist = math.hypot(dist_vec[0], dist_vec[1])
    normal = vec_normalize(dist_vec)
    return dist, closest, normal


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    pygame.display.set_caption("Nested Rotating Hexagon Ball Simulation")

    hexagons = []
    for r, rs in zip(HEXAGON_RADII, HEXAGON_ROTATION_SPEEDS):
        hexagons.append(Hexagon(r, rs, random.randint(0,5)))

    colors = [
        (220, 70, 70),
        (70, 220, 70),
        (70, 120, 230),
        (230, 220, 70),
        (170, 70, 230)
    ]
    balls = [Ball(colors[i % len(colors)]) for i in range(BALL_COUNT)]

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        for hexagon in hexagons:
            hexagon.update(dt)

        for ball in balls:
            ball.update(dt)
            for hexagon in hexagons:
                for a, b in hexagon.walls():
                    dist, closest, normal = point_line_distance(ball.pos, a, b)
                    if dist < BALL_RADIUS:
                        v_wall = hexagon.wall_velocity_at(closest)
                        v_rel = (ball.vel[0]-v_wall[0], ball.vel[1]-v_wall[1])
                        if v_rel[0]*normal[0] + v_rel[1]*normal[1] < 0:
                            penetration = BALL_RADIUS - dist
                            ball.pos[0] += normal[0] * penetration
                            ball.pos[1] += normal[1] * penetration
                            v_rel_ref = reflect(v_rel, normal)
                            ball.vel = [v_rel_ref[0] + v_wall[0], v_rel_ref[1] + v_wall[1]]

        screen.fill(BACKGROUND_COLOR)
        for hexagon in hexagons:
            for a, b in hexagon.walls():
                pygame.draw.line(screen, (180,180,180), a, b, 3)
        for ball in balls:
            ball.draw(screen)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
