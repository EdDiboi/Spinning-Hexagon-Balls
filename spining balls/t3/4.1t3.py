import pygame
import math
import random
import sys

# =======================
# Adjustable Parameters
# =======================
NUM_HEXAGONS = 4
HEXAGON_SIZES = [100, 180, 260, 340]  # radii of hexagons (innermost to outermost)
HEXAGON_ROTATION_SPEEDS = [0.5, -0.3, 0.2, -0.1]  # radians/sec for each hexagon
GRAVITY = 500  # pixels/sec^2
FRICTION = 0.99  # velocity multiplier per frame
BALL_RADIUS = 14
BALL_COLORS = [(255, 80, 80), (80, 255, 80), (80, 80, 255), (255, 255, 80), (255, 80, 255)]
BALL_ANGULAR_MOMENTUM = 0.2  # how much tangential velocity is transferred to rotation
WALL_BOUNCE = 0.85  # energy loss on bounce

# =======================
# Pygame Setup
# =======================
pygame.init()
WIDTH, HEIGHT = 800, 800
CENTER = (WIDTH // 2, HEIGHT // 2)
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

# =======================
# Helper Functions
# =======================
def hex_corner(center, radius, i, rotation):
    angle_deg = 60 * i
    angle_rad = math.radians(angle_deg) + rotation
    return (
        center[0] + radius * math.cos(angle_rad),
        center[1] + radius * math.sin(angle_rad)
    )

def point_line_distance(px, py, x1, y1, x2, y2):
    # Distance from point (px,py) to line segment (x1,y1)-(x2,y2)
    line_mag = math.hypot(x2 - x1, y2 - y1)
    if line_mag < 1e-8:
        return math.hypot(px - x1, py - y1), (x1, y1)
    u = ((px - x1) * (x2 - x1) + (py - y1) * (y2 - y1)) / (line_mag ** 2)
    u = max(0, min(1, u))
    ix = x1 + u * (x2 - x1)
    iy = y1 + u * (y2 - y1)
    return math.hypot(px - ix, py - iy), (ix, iy)

# =======================
# Classes
# =======================
class Hexagon:
    def __init__(self, center, radius, rotation_speed, missing_wall=None):
        self.center = center
        self.radius = radius
        self.rotation = 0
        self.rotation_speed = rotation_speed
        self.missing_wall = missing_wall  # index of missing wall (0-5)

    def update(self, dt):
        self.rotation += self.rotation_speed * dt

    def get_walls(self):
        corners = [hex_corner(self.center, self.radius, i, self.rotation) for i in range(6)]
        walls = []
        for i in range(6):
            if self.missing_wall is not None and i == self.missing_wall:
                continue
            p1 = corners[i]
            p2 = corners[(i + 1) % 6]
            walls.append((p1, p2, i))
        return walls

    def draw(self, surface, color=(200, 200, 200), width=3):
        corners = [hex_corner(self.center, self.radius, i, self.rotation) for i in range(6)]
        for i in range(6):
            if self.missing_wall is not None and i == self.missing_wall:
                continue
            p1 = corners[i]
            p2 = corners[(i + 1) % 6]
            pygame.draw.line(surface, color, p1, p2, width)

class Ball:
    def __init__(self, pos, vel, color):
        self.pos = list(pos)
        self.vel = list(vel)
        self.color = color
        self.radius = BALL_RADIUS

    def update(self, dt):
        # Gravity
        self.vel[1] += GRAVITY * dt
        # Friction
        self.vel[0] *= FRICTION
        self.vel[1] *= FRICTION
        # Move
        self.pos[0] += self.vel[0] * dt
        self.pos[1] += self.vel[1] * dt

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.pos[0]), int(self.pos[1])), self.radius)

    def collide_with_walls(self, hexagon: Hexagon, dt):
        # For each wall, check collision
        for (p1, p2, wall_idx) in hexagon.get_walls():
            dist, (ix, iy) = point_line_distance(self.pos[0], self.pos[1], p1[0], p1[1], p2[0], p2[1])
            if dist < self.radius:
                # Wall normal (perpendicular to wall, pointing outward)
                dx = p2[0] - p1[0]
                dy = p2[1] - p1[1]
                wall_len = math.hypot(dx, dy)
                nx = dy / wall_len
                ny = -dx / wall_len
                # Check if ball is inside or outside (should only bounce if inside)
                cx, cy = hexagon.center
                to_center = (self.pos[0] - cx, self.pos[1] - cy)
                dot = nx * to_center[0] + ny * to_center[1]
                if dot > 0:
                    nx, ny = -nx, -ny  # flip normal to point inward

                # Relative velocity (including wall's angular velocity)
                # Wall's tangential velocity at impact point
                rel_x = ix - cx
                rel_y = iy - cy
                wall_ang_vel = hexagon.rotation_speed
                wall_vx = -wall_ang_vel * rel_y
                wall_vy = wall_ang_vel * rel_x
                rel_vx = self.vel[0] - wall_vx
                rel_vy = self.vel[1] - wall_vy

                # Reflect velocity
                v_dot_n = rel_vx * nx + rel_vy * ny
                if v_dot_n < 0:  # Only if moving into the wall
                    # Bounce with energy loss
                    rel_vx -= (1 + WALL_BOUNCE) * v_dot_n * nx
                    rel_vy -= (1 + WALL_BOUNCE) * v_dot_n * ny

                    # Add angular momentum (tangential velocity transfer)
                    tangent = (-ny, nx)
                    v_dot_t = rel_vx * tangent[0] + rel_vy * tangent[1]
                    rel_vx -= BALL_ANGULAR_MOMENTUM * v_dot_t * tangent[0]
                    rel_vy -= BALL_ANGULAR_MOMENTUM * v_dot_t * tangent[1]

                    # Update ball velocity (add back wall velocity)
                    self.vel[0] = rel_vx + wall_vx
                    self.vel[1] = rel_vy + wall_vy

                    # Move ball out of wall
                    overlap = self.radius - dist + 1
                    self.pos[0] += nx * overlap
                    self.pos[1] += ny * overlap

# =======================
# Simulation Setup
# =======================
# Create hexagons
hexagons = []
for i in range(NUM_HEXAGONS):
    missing_wall = None
    if i < NUM_HEXAGONS - 1:
        missing_wall = random.randint(0, 5)
    hexagons.append(
        Hexagon(
            center=CENTER,
            radius=HEXAGON_SIZES[i],
            rotation_speed=HEXAGON_ROTATION_SPEEDS[i],
            missing_wall=missing_wall,
        )
    )

# Create balls inside innermost hexagon
balls = []
angle_step = 2 * math.pi / len(BALL_COLORS)
for i, color in enumerate(BALL_COLORS):
    angle = i * angle_step
    r = HEXAGON_SIZES[0] * 0.5
    x = CENTER[0] + r * math.cos(angle)
    y = CENTER[1] + r * math.sin(angle)
    balls.append(Ball([x, y], [random.uniform(-80, 80), random.uniform(-80, 80)], color))

# =======================
# Main Loop
# =======================
running = True
while running:
    dt = clock.tick(60) / 1000.0  # seconds per frame

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Update hexagons
    for hexagon in hexagons:
        hexagon.update(dt)

    # Update balls
    for ball in balls:
        ball.update(dt)
        # Collide with hexagons from innermost to outermost
        for hexagon in hexagons:
            ball.collide_with_walls(hexagon, dt)

    # Draw everything
    screen.fill((10, 10, 20))
    for i, hexagon in enumerate(hexagons):
        color = (180, 180, 255) if i == 0 else (120, 120, 180)
        hexagon.draw(screen, color=color, width=5 if i == 0 else 3)
    for ball in balls:
        ball.draw(screen)

    pygame.display.flip()

pygame.quit()
sys.exit()