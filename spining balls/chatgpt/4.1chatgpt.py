import pygame
import numpy as np
import random
import math

# --- Adjustable Parameters ---
HEXAGON_COUNT = 4
HEXAGON_SIZES = [70, 130, 200, 270]  # radius for each hexagon, innermost to outermost
ROTATION_SPEEDS = [0.7, -0.5, 0.2, -0.15]  # radians/sec for each hexagon
GRAVITY = 420    # pixels/sec^2
FRICTION = 0.995  # friction multiplier for ball velocity per frame
BALL_RADIUS = 12
BALL_COLORS = [(220, 60, 60), (50, 130, 240), (60, 210, 70), (230, 180, 40), (170, 70, 200)]
BALL_COUNT = 5
WINDOW_SIZE = 650
FPS = 60

# --- Physics helpers ---
def rotate_point(x, y, angle):
    return (x * np.cos(angle) - y * np.sin(angle),
            x * np.sin(angle) + y * np.cos(angle))

# --- Hexagon class ---
class RotatingHexagon:
    def __init__(self, radius, center, rotation_speed, missing_wall_idx=None):
        self.radius = radius
        self.center = center
        self.angle = 0
        self.rotation_speed = rotation_speed
        self.missing_wall_idx = missing_wall_idx

    def update(self, dt):
        self.angle += self.rotation_speed * dt

    def get_walls(self):
        """Return list of wall segments, skipping the missing one if any."""
        walls = []
        points = []
        for i in range(6):
            theta = self.angle + i * np.pi / 3
            x = self.center[0] + self.radius * np.cos(theta)
            y = self.center[1] + self.radius * np.sin(theta)
            points.append((x, y))
        for i in range(6):
            if self.missing_wall_idx is not None and i == self.missing_wall_idx:
                continue
            p1 = points[i]
            p2 = points[(i+1)%6]
            walls.append((p1, p2))
        return walls

    def draw(self, surf, color=(160, 160, 160), width=3):
        points = []
        for i in range(6):
            theta = self.angle + i * np.pi / 3
            x = self.center[0] + self.radius * np.cos(theta)
            y = self.center[1] + self.radius * np.sin(theta)
            points.append((x, y))
        for i in range(6):
            if self.missing_wall_idx is not None and i == self.missing_wall_idx:
                continue
            p1 = points[i]
            p2 = points[(i+1)%6]
            pygame.draw.line(surf, color, p1, p2, width)

# --- Ball class ---
class Ball:
    def __init__(self, pos, vel, color):
        self.pos = np.array(pos, dtype=np.float64)
        self.vel = np.array(vel, dtype=np.float64)
        self.color = color

    def update(self, dt):
        self.vel[1] += GRAVITY * dt
        self.vel *= FRICTION
        self.pos += self.vel * dt

    def draw(self, surf):
        pygame.draw.circle(surf, self.color, self.pos.astype(int), BALL_RADIUS)

    def handle_hex_collisions(self, hexagons):
        # Go from innermost to outermost for containment & collisions
        for h in hexagons:
            # For each wall
            for p1, p2 in h.get_walls():
                wall_vec = np.array(p2) - np.array(p1)
                wall_len = np.linalg.norm(wall_vec)
                wall_dir = wall_vec / wall_len

                # Closest point on wall segment to ball
                ball_to_p1 = self.pos - np.array(p1)
                proj = np.dot(ball_to_p1, wall_dir)
                proj = np.clip(proj, 0, wall_len)
                closest = np.array(p1) + wall_dir * proj
                dist = np.linalg.norm(self.pos - closest)

                if dist < BALL_RADIUS:
                    # Wall normal (pointing "inward")
                    normal = np.array([-(p2[1]-p1[1]), p2[0]-p1[0]])
                    normal = normal / np.linalg.norm(normal)
                    if np.dot(self.pos - np.array(h.center), normal) < 0:
                        normal = -normal

                    # Move ball outside wall
                    overlap = BALL_RADIUS - dist + 1e-2
                    self.pos += normal * overlap

                    # Wall's tangential speed
                    wall_mid = (np.array(p1) + np.array(p2)) / 2
                    rel = wall_mid - np.array(h.center)
                    wall_ang_vel = h.rotation_speed
                    wall_tang_vel = np.array([-rel[1], rel[0]]) * wall_ang_vel

                    # Relative velocity
                    v_rel = self.vel - wall_tang_vel

                    # Reflect
                    v_norm = np.dot(v_rel, normal)
                    v_tang = np.dot(v_rel, np.array([-normal[1], normal[0]]))

                    v_norm = -v_norm * 0.9  # elasticity < 1
                    v_tang = v_tang * 0.95  # tangential friction

                    new_v_rel = v_norm * normal + v_tang * np.array([-normal[1], normal[0]])
                    self.vel = new_v_rel + wall_tang_vel

                    return  # One wall at a time

# --- Main simulation ---
def main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_SIZE, WINDOW_SIZE))
    clock = pygame.time.Clock()
    center = (WINDOW_SIZE // 2, WINDOW_SIZE // 2)

    # Create hexagons (innermost first)
    hexagons = []
    for i in range(HEXAGON_COUNT):
        miss_idx = None
        if i < HEXAGON_COUNT-1:
            miss_idx = random.randint(0,5)
        hexagons.append(
            RotatingHexagon(
                HEXAGON_SIZES[i],
                center,
                ROTATION_SPEEDS[i],
                missing_wall_idx=miss_idx
            )
        )

    # Create balls in innermost hex
    balls = []
    for i in range(BALL_COUNT):
        angle = random.uniform(0, 2 * np.pi)
        r = HEXAGON_SIZES[0] * 0.4 * random.uniform(0.7, 0.97)
        px = center[0] + r * np.cos(angle)
        py = center[1] + r * np.sin(angle)
        vel = np.array([random.uniform(-30, 30), random.uniform(-30, 30)])
        balls.append(Ball((px, py), vel, BALL_COLORS[i % len(BALL_COLORS)]))

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # Update hexagons
        for h in hexagons:
            h.update(dt)

        # Update balls
        for ball in balls:
            ball.update(dt)
            ball.handle_hex_collisions(hexagons)

        # Draw everything
        screen.fill((20, 22, 28))
        for h in reversed(hexagons):
            h.draw(screen, color=(150, 150, 190), width=4)
        for ball in balls:
            ball.draw(screen)

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
