import pygame
import math
import random

# =========================
# Adjustable Parameters
# =========================
WIDTH, HEIGHT = 1000, 800
FPS = 60

GRAVITY = 0.2
FRICTION = 0.99
HEXAGON_SIZES = [100, 180, 260, 340, 420]  # radii of hexagons
ROTATION_SPEEDS = [0.01, -0.015, 0.02, -0.025, 0.03]  # radians/frame
BALL_RADIUS = 10
BALL_COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255),
               (255, 255, 0), (255, 0, 255)]

# =========================
# Helper Functions
# =========================
def rotate_point(px, py, angle):
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    return px * cos_a - py * sin_a, px * sin_a + py * cos_a

def point_line_distance(px, py, x1, y1, x2, y2):
    # Distance from point to line segment
    line_mag = math.hypot(x2 - x1, y2 - y1)
    if line_mag < 1e-8:
        return math.hypot(px - x1, py - y1)
    u = ((px - x1) * (x2 - x1) + (py - y1) * (y2 - y1)) / (line_mag ** 2)
    u = max(0, min(1, u))
    ix = x1 + u * (x2 - x1)
    iy = y1 + u * (y2 - y1)
    return math.hypot(px - ix, py - iy), (ix, iy)

# =========================
# Classes
# =========================
class Hexagon:
    def __init__(self, radius, rotation_speed, missing_wall=True):
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.vertices = [(math.cos(math.radians(60 * i)) * radius,
                          math.sin(math.radians(60 * i)) * radius)
                         for i in range(6)]
        self.missing_index = random.randint(0, 5) if missing_wall else None

    def update(self):
        self.angle += self.rotation_speed

    def get_world_vertices(self, center):
        return [(
            center[0] + rotate_point(x, y, self.angle)[0],
            center[1] + rotate_point(x, y, self.angle)[1]
        ) for x, y in self.vertices]

    def draw(self, surface, center):
        verts = self.get_world_vertices(center)
        for i in range(6):
            if i == self.missing_index:
                continue
            pygame.draw.line(surface, (200, 200, 200),
                             verts[i], verts[(i + 1) % 6], 2)

class Ball:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.vx = random.uniform(-2, 2)
        self.vy = random.uniform(-2, 2)
        self.color = color

    def update(self):
        self.vy += GRAVITY
        self.vx *= FRICTION
        self.vy *= FRICTION
        self.x += self.vx
        self.y += self.vy

    def collide_with_hexagon(self, hexagon, center):
        verts = hexagon.get_world_vertices(center)
        for i in range(6):
            if i == hexagon.missing_index:
                continue
            x1, y1 = verts[i]
            x2, y2 = verts[(i + 1) % 6]
            dist, (ix, iy) = point_line_distance(self.x, self.y, x1, y1, x2, y2)
            if dist < BALL_RADIUS:
                nx = self.x - ix
                ny = self.y - iy
                length = math.hypot(nx, ny)
                if length == 0:
                    continue
                nx /= length
                ny /= length
                dot = self.vx * nx + self.vy * ny
                self.vx -= 2 * dot * nx
                self.vy -= 2 * dot * ny
                overlap = BALL_RADIUS - dist
                self.x += nx * overlap
                self.y += ny * overlap

    def draw(self, surface):
        pygame.draw.circle(surface, self.color,
                           (int(self.x), int(self.y)), BALL_RADIUS)

# =========================
# Main Simulation
# =========================
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    center = (WIDTH // 2, HEIGHT // 2)

    hexagons = []
    for i, size in enumerate(HEXAGON_SIZES):
        hexagons.append(Hexagon(size, ROTATION_SPEEDS[i],
                                missing_wall=(i != len(HEXAGON_SIZES) - 1)))

    balls = [Ball(center[0], center[1], BALL_COLORS[i])
             for i in range(5)]

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        screen.fill((0, 0, 0))

        for hexagon in hexagons:
            hexagon.update()

        for ball in balls:
            ball.update()
            for hexagon in hexagons:
                ball.collide_with_hexagon(hexagon, center)
            ball.draw(screen)

        for hexagon in hexagons:
            hexagon.draw(screen, center)

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()

if __name__ == "__main__":
    main()