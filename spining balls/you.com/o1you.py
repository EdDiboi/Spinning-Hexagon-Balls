import pygame
import math
import random
import sys

# --------------- Adjustable Parameters --------------- #
NUM_HEXAGONS = 4                # Number of nested hexagons (outermost is not missing any walls)
HEX_SIZE_START = 100            # Size (radius) of the innermost hexagon
HEX_SIZE_STEP = 80              # Additional size for each subsequent outer hexagon
ROTATION_SPEEDS = [0.5, 1.0, 1.5, 2.0]  # Degrees per frame for each hexagon
GRAVITY_STRENGTH = 0.1          # Gravity force
FRICTION_FACTOR = 0.999         # Friction factor applied to ball velocities each update
BALL_RADIUS = 10                # Radius of balls
NUM_BALLS = 5                   # Number of balls
INITIAL_BALL_SPEED = 2          # Starting ball speed
FPS = 60                        # Frames per second
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 800
# ----------------------------------------------------- #

pygame.init()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
clock = pygame.time.Clock()

# Define colors
colors = [
    (255, 0, 0),    # Red
    (0, 255, 0),    # Green
    (0, 0, 255),    # Blue
    (255, 165, 0),  # Orange
    (255, 255, 0)   # Yellow
]

# Ball class
class Ball:
    def __init__(self, x, y, vx, vy, color):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color

    def update(self):
        # Gravity
        self.vy += GRAVITY_STRENGTH

        # Update position
        self.x += self.vx
        self.y += self.vy

        # Friction
        self.vx *= FRICTION_FACTOR
        self.vy *= FRICTION_FACTOR

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), BALL_RADIUS)

# Hexagon class
class RotatingHexagon:
    def __init__(self, center, radius, rotation_speed, missing_wall_index=None):
        self.center = center
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.angle = 0  # current rotation angle in degrees
        self.missing_wall_index = missing_wall_index  # wall to skip drawing/collision

    def get_walls(self):
        # Returns a list of line segments [(x1, y1, x2, y2), ...]
        walls = []
        for i in range(6):
            if i == self.missing_wall_index:
                continue  # skip the missing wall
            # Each corner of hexagon
            theta1 = math.radians(self.angle + i*60)
            theta2 = math.radians(self.angle + (i+1)*60)
            x1 = self.center[0] + self.radius * math.cos(theta1)
            y1 = self.center[1] + self.radius * math.sin(theta1)
            x2 = self.center[0] + self.radius * math.cos(theta2)
            y2 = self.center[1] + self.radius * math.sin(theta2)
            walls.append((x1, y1, x2, y2))
        return walls

    def update(self):
        self.angle += self.rotation_speed
        self.angle %= 360

    def draw(self, surface):
        walls = self.get_walls()
        for wall in walls:
            x1, y1, x2, y2 = wall
            pygame.draw.line(surface, (255, 255, 255), (x1, y1), (x2, y2), 2)

# Detect collision between a ball and a wall segment, and apply response
def check_ball_wall_collision(ball, wall):
    x1, y1, x2, y2 = wall
    px, py = ball.x, ball.y

    # Line segment unit vector
    dx = x2 - x1
    dy = y2 - y1
    seg_len = math.hypot(dx, dy)

    # If very short line
    if seg_len < 1e-6:
        return

    # Normalize
    dxn = dx / seg_len
    dyn = dy / seg_len

    # Step 1: Find the projection of the ball center onto the infinite line
    # Vector from line start to ball center
    vx = px - x1
    vy = py - y1

    # dot product between v and line direction
    t = vx * dxn + vy * dyn

    # Factor t to get the closest point on the line
    if t < 0:
        # Closest to first endpoint
        closest_x = x1
        closest_y = y1
    elif t > seg_len:
        # Closest to second endpoint
        closest_x = x2
        closest_y = y2
    else:
        closest_x = x1 + dxn * t
        closest_y = y1 + dyn * t

    # Distance from ball center to line
    dist = math.hypot(closest_x - px, closest_y - py)

    # Collision check
    if dist < BALL_RADIUS:
        # Compute normal
        nx = px - closest_x
        ny = py - closest_y
        n_len = math.hypot(nx, ny)
        if n_len == 0:
            return
        nx /= n_len
        ny /= n_len

        # Move ball out of collision
        overlap = BALL_RADIUS - dist
        ball.x += nx * overlap
        ball.y += ny * overlap

        # Reflect velocity around the normal
        v_dot_n = ball.vx * nx + ball.vy * ny
        # bounce factor (assuming perfectly elastic)
        ball.vx -= 2 * v_dot_n * nx
        ball.vy -= 2 * v_dot_n * ny

def main():
    hexagons = []
    center = (SCREEN_WIDTH//2, SCREEN_HEIGHT//2)

    # Create nested hexagons
    for i in range(NUM_HEXAGONS):
        radius = HEX_SIZE_START + i * HEX_SIZE_STEP
        speed = ROTATION_SPEEDS[i % len(ROTATION_SPEEDS)]
        missing_wall = random.randint(0, 5) if i < NUM_HEXAGONS - 1 else None
        hexagons.append(RotatingHexagon(center, radius, speed, missing_wall))

    # Create balls (initially inside the innermost hexagon)
    balls = []
    for i in range(NUM_BALLS):
        angle = random.uniform(0, 2*math.pi)
        # Position within the innermost hex
        r = (HEX_SIZE_START - BALL_RADIUS) * 0.5
        start_x = center[0] + r * math.cos(angle)
        start_y = center[1] + r * math.sin(angle)
        vx = random.uniform(-INITIAL_BALL_SPEED, INITIAL_BALL_SPEED)
        vy = random.uniform(-INITIAL_BALL_SPEED, INITIAL_BALL_SPEED)
        color = colors[i % len(colors)]
        balls.append(Ball(start_x, start_y, vx, vy, color))

    running = True
    while running:
        clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        screen.fill((0, 0, 0))

        # Update and draw hexagons
        for hexagon in hexagons:
            hexagon.update()
            hexagon.draw(screen)

        # Update balls
        for ball in balls:
            ball.update()
            # Collisions with each wall of each hexagon
            for hexagon in hexagons:
                for wall in hexagon.get_walls():
                    check_ball_wall_collision(ball, wall)
            # Draw ball
            ball.draw(screen)

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
