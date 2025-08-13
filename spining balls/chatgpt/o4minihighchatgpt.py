import pygame
import sys
import math
import random

# Adjustable parameters
WIDTH, HEIGHT = 800, 800
NUM_BALLS = 5
BALL_RADIUS = 10
GRAVITY = 300.0       # pixels/s^2
FRICTION = 0.99       # velocity multiplier each frame
# Sizes of nested hexagons (outermost first)
HEX_SIZES = [350, 300, 250, 200, 150]
# Rotation speeds in radians per second for each hexagon (match HEX_SIZES length)
ROTATION_SPEEDS = [0.5, -0.4, 0.3, -0.2, 0.1]
# Factor for how much tangential wall motion transfers to ball
ANGULAR_IMPULSE_FACTOR = 0.2
FPS = 60

# Colors
BALL_COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255,255,0), (255, 0, 255)]
WALL_COLOR = (255, 255, 255)
BG_COLOR = (30, 30, 30)

# Utility: rotate a point around origin

def rotate_point(x, y, angle):
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    return x*cos_a - y*sin_a, x*sin_a + y*cos_a

# Utility: point in polygon (ray casting)
def point_in_poly(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1,y1 = poly[i]
        x2,y2 = poly[(i+1)%n]
        if ((y1>y) != (y2>y)) and (x < (x2-x1)*(y-y1)/(y2-y1)+x1):
            inside = not inside
    return inside

class Hexagon:
    def __init__(self, center, size, rotation_speed, missing_edge=None):
        self.cx, self.cy = center
        self.size = size
        self.angle = 0.0
        self.rotation_speed = rotation_speed
        self.missing_edge = missing_edge
        # Pre-compute base vertices at angle 0
        self.base_vertices = []
        for i in range(6):
            theta = math.radians(60*i - 30)
            x = math.cos(theta) * size
            y = math.sin(theta) * size
            self.base_vertices.append((x, y))

    def update(self, dt):
        self.angle += self.rotation_speed * dt

    def get_vertices(self):
        verts = []
        for x, y in self.base_vertices:
            rx, ry = rotate_point(x, y, self.angle)
            verts.append((rx + self.cx, ry + self.cy))
        return verts

    def draw(self, screen):
        verts = self.get_vertices()
        # Draw edges, skipping missing
        for i in range(6):
            if self.missing_edge is not None and i == self.missing_edge:
                continue
            start = verts[i]
            end = verts[(i+1)%6]
            pygame.draw.line(screen, WALL_COLOR, start, end, 2)

class Ball:
    def __init__(self, x, y, radius, color):
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.radius = radius
        self.color = color

    def apply_physics(self, dt):
        # Gravity
        self.vy += GRAVITY * dt
        # Friction
        self.vx *= FRICTION
        self.vy *= FRICTION
        # Position update
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)

# Collision: ball with a line segment (edge of hexagon)
def handle_collision(ball, hexagon, dt):
    verts = hexagon.get_vertices()
    cx, cy = hexagon.cx, hexagon.cy
    for i in range(6):
        if hexagon.missing_edge is not None and i == hexagon.missing_edge:
            continue
        x1, y1 = verts[i]
        x2, y2 = verts[(i+1)%6]
        # Closest point on segment to ball
        dx, dy = x2 - x1, y2 - y1
        length_sq = dx*dx + dy*dy
        if length_sq == 0:
            continue
        t = ((ball.x - x1)*dx + (ball.y - y1)*dy) / length_sq
        t = max(0, min(1, t))
        proj_x = x1 + t * dx
        proj_y = y1 + t * dy
        dist_x = ball.x - proj_x
        dist_y = ball.y - proj_y
        dist_sq = dist_x*dist_x + dist_y*dist_y
        if dist_sq < ball.radius*ball.radius:
            dist = math.sqrt(dist_sq)
            # Normal vector
            nx, ny = dist_x/dist if dist else 0, dist_y/dist if dist else 0
            # Ensure normal points inward (toward center)
            mid_x = (x1+x2)/2
            mid_y = (y1+y2)/2
            to_center_x = cx - mid_x
            to_center_y = cy - mid_y
            if to_center_x*nx + to_center_y*ny < 0:
                nx, ny = -nx, -ny
            # Reflect velocity
            v_dot_n = ball.vx*nx + ball.vy*ny
            ball.vx -= 2 * v_dot_n * nx
            ball.vy -= 2 * v_dot_n * ny
            # Angular impulse from rotating wall
            # Radius from center to contact
            crx = proj_x - cx
            cry = proj_y - cy
            contact_r = math.hypot(crx, cry)
            if contact_r > 0:
                # Tangent direction
                tx = -ny
                ty = nx
                v_wall = hexagon.rotation_speed * contact_r
                ball.vx += ANGULAR_IMPULSE_FACTOR * v_wall * tx
                ball.vy += ANGULAR_IMPULSE_FACTOR * v_wall * ty
            # Move ball out of wall
            overlap = ball.radius - dist
            ball.x += nx * overlap
            ball.y += ny * overlap

# Initialize Pygame
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    center = (WIDTH/2, HEIGHT/2)
    # Create hexagons
    hexagons = []
    random.seed()
    for idx, size in enumerate(HEX_SIZES):
        missing = None
        # All except outermost have one missing edge
        if idx != 0:
            missing = random.randint(0, 5)
        hexagon = Hexagon(center, size, ROTATION_SPEEDS[idx], missing)
        hexagons.append(hexagon)
    # Create balls inside innermost hexagon
    balls = []
    innermost = hexagons[-1]
    inner_poly = innermost.get_vertices()
    for i in range(NUM_BALLS):
        # Random position inside innermost
        while True:
            angle = random.random() * 2*math.pi
            r = random.random() * innermost.size * 0.8
            x = center[0] + math.cos(angle)*r
            y = center[1] + math.sin(angle)*r
            if point_in_poly(x, y, inner_poly):
                break
        ball = Ball(x, y, BALL_RADIUS, BALL_COLORS[i % len(BALL_COLORS)])
        balls.append(ball)

    # Main loop
    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # Update physics
        for hexagon in hexagons:
            hexagon.update(dt)
        for ball in balls:
            ball.apply_physics(dt)
            # Handle collisions
            for hexagon in hexagons:
                handle_collision(ball, hexagon, dt)

        # Draw
        screen.fill(BG_COLOR)
        for hexagon in hexagons:
            hexagon.draw(screen)
        for ball in balls:
            ball.draw(screen)

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == '__main__':
    main()
