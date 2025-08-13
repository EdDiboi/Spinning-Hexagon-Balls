import pygame
import math
import random
import asyncio
import platform

# Initialize Pygame
pygame.init()

# Screen settings
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
FPS = 60

# Adjustable parameters
GRAVITY = 0.5  # Gravity strength (pixels per frame^2)
FRICTION = 0.8  # Coefficient of restitution (bounciness, 0 to 1)
HEXAGON_SIZES = [50, 100, 150, 200]  # Radii of nested hexagons
ROTATION_SPEEDS = [0.02, -0.03, 0.04, -0.05]  # Radians per frame
BALL_RADIUS = 5
BALL_COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]

# Ball class
class Ball:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.vx = 0
        self.vy = 0
        self.color = color
        self.radius = BALL_RADIUS

    def update(self):
        # Apply gravity
        self.vy += GRAVITY
        # Update position
        self.x += self.vx
        self.y += self.vy

    def draw(self):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)

# Hexagon class
class Hexagon:
    def __init__(self, radius, rotation_speed, missing_wall=None):
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.missing_wall = missing_wall  # Index of missing wall (0-5), None for no missing wall
        self.vertices = self.compute_vertices()

    def compute_vertices(self):
        vertices = []
        center = (WIDTH / 2, HEIGHT / 2)
        for i in range(6):
            angle = self.angle + i * math.pi / 3
            x = center[0] + self.radius * math.cos(angle)
            y = center[1] + self.radius * math.sin(angle)
            vertices.append((x, y))
        return vertices

    def update(self):
        self.angle += self.rotation_speed
        self.vertices = self.compute_vertices()

    def draw(self):
        for i in range(6):
            if self.missing_wall is not None and i == self.missing_wall:
                continue
            start = self.vertices[i]
            end = self.vertices[(i + 1) % 6]
            pygame.draw.line(screen, (255, 255, 255), start, end, 2)

# Collision detection and response
def line_circle_collision(ball, p1, p2):
    # Line segment from p1 to p2
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    line_len_sq = dx * dx + dy * dy
    if line_len_sq == 0:
        return None

    # Project ball center onto line
    t = ((ball.x - p1[0]) * dx + (ball.y - p1[1]) * dy) / line_len_sq
    t = max(0, min(1, t))  # Clamp to segment
    proj_x = p1[0] + t * dx
    proj_y = p1[1] + t * dy

    # Distance from ball to projection point
    dist_x = ball.x - proj_x
    dist_y = ball.y - proj_y
    dist_sq = dist_x * dist_x + dist_y * dist_y

    if dist_sq <= ball.radius * ball.radius:
        return (proj_x, proj_y, dx, dy, line_len_sq)
    return None

def handle_collision(ball, collision):
    if not collision:
        return
    proj_x, proj_y, dx, dy, line_len_sq = collision

    # Normal vector (perpendicular to line)
    nx = -dy
    ny = dx
    norm_len = math.sqrt(nx * nx + ny * ny)
    if norm_len == 0:
        return
    nx /= norm_len
    ny /= norm_len

    # Ensure normal points away from ball
    to_ball_x = ball.x - proj_x
    to_ball_y = ball.y - proj_y
    if nx * to_ball_x + ny * to_ball_y < 0:
        nx = -nx
        ny = -ny

    # Relative velocity
    rel_vx = ball.vx
    rel_vy = ball.vy

    # Wall velocity due to rotation
    center = (WIDTH / 2, HEIGHT / 2)
    wall_x = proj_x - center[0]
    wall_y = proj_y - center[1]
    # Hexagon's rotation speed at this point
    for i, hexagon in enumerate(hexagons):
        if abs(math.hypot(proj_x - center[0], proj_y - center[1]) - hexagon.radius) < 5:
            rot_speed = hexagon.rotation_speed
            break
    else:
        rot_speed = 0
    wall_vx = -rot_speed * wall_y
    wall_vy = rot_speed * wall_x

    rel_vx -= wall_vx
    rel_vy -= wall_vy

    # Dot product of relative velocity and normal
    v_dot_n = rel_vx * nx + rel_vy * ny
    if v_dot_n > 0:
        return  # Moving away from wall

    # Reflect velocity
    ball.vx -= 2 * v_dot_n * nx * FRICTION
    ball.vy -= 2 * v_dot_n * ny * FRICTION

    # Adjust position to prevent sticking
    penetration = ball.radius - math.sqrt((ball.x - proj_x) ** 2 + (ball.y - proj_y) ** 2)
    if penetration > 0:
        ball.x += nx * penetration
        ball.y += ny * penetration

# Setup function
def setup():
    global balls, hexagons
    balls = []
    hexagons = []
    center = (WIDTH / 2, HEIGHT / 2)
    # Create balls in the innermost hexagon
    for color in BALL_COLORS:
        # Random position within innermost hexagon
        angle = random.random() * 2 * math.pi
        r = random.random() * (HEXAGON_SIZES[0] - BALL_RADIUS)
        x = center[0] + r * math.cos(angle)
        y = center[1] + r * math.sin(angle)
        balls.append(Ball(x, y, color))
    # Create hexagons
    for i, (size, speed) in enumerate(zip(HEXAGON_SIZES, ROTATION_SPEEDS)):
        missing_wall = random.randint(0, 5) if i != len(HEXAGON_SIZES) - 1 else None
        hexagons.append(Hexagon(size, speed, missing_wall))

# Update loop
def update_loop():
    screen.fill((0, 0, 0))
    # Update hexagons
    for hexagon in hexagons:
        hexagon.update()
        hexagon.draw()
    # Update balls
    for ball in balls:
        ball.update()
        # Check collisions with each hexagon
        for hexagon in hexagons:
            for i in range(6):
                if hexagon.missing_wall is not None and i == hexagon.missing_wall:
                    continue
                p1 = hexagon.vertices[i]
                p2 = hexagon.vertices[(i + 1) % 6]
                collision = line_circle_collision(ball, p1, p2)
                handle_collision(ball, collision)
        ball.draw()
    pygame.display.flip()

# Main async function
async def main():
    setup()
    while True:
        update_loop()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return
        await asyncio.sleep(1.0 / FPS)

# Run the game
if platform.system() == "Emscripten":
    asyncio.ensure_future(main())
else:
    if __name__ == "__main__":
        asyncio.run(main())