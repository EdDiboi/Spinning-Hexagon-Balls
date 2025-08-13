import pygame
import numpy as np
import math
import random

# ==================== Adjustable Parameters ====================
SCREEN_SIZE = 900
CENTER = np.array([SCREEN_SIZE // 2, SCREEN_SIZE // 2])

NUM_HEXAGONS = 4
HEXAGON_SIZES = [90, 180, 270, 360]  # Radius of hexagons (innermost to outermost)
ROTATION_SPEEDS = [0.8, -0.5, 0.4, -0.2]  # Radians/sec for each hexagon

GRAVITY = 700      # pixels/sec^2
FRICTION = 0.98    # 1 = no friction, <1 = more friction
BALL_RADIUS = 17
BALL_COLORS = [(220, 60, 60), (60, 180, 220), (80, 220, 100), (220, 180, 60), (190, 60, 220)]
BALL_ANGULAR_DAMPING = 0.98

FPS = 60
# ===============================================================

# =============== Helper Classes & Functions ====================

def rotate_vector(v, angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.dot(np.array([[c, -s], [s, c]]), v)

def point_in_hexagon(point, center, radius, angle, missing_wall=None):
    # Transform point to hexagon local space
    local = point - center
    local = rotate_vector(local, -angle)
    px, py = local
    # Hexagon boundaries (see https://www.redblobgames.com/grids/hexagons/)
    q2 = abs(px) * 0.57735 + py * 0.5  # 0.57735 = tan(30°)
    if abs(px) > radius: return False
    if abs(py) > radius * 0.8660: return False
    for i in range(6):
        if missing_wall == i: continue
        theta = math.pi / 3 * i
        n = np.array([math.cos(theta), math.sin(theta)])
        if np.dot(local, n) > radius:
            return False
    return True

class Hexagon:
    def __init__(self, center, radius, rotation_speed, missing_wall=None):
        self.center = np.array(center, dtype=float)
        self.radius = radius
        self.angle = 0.0
        self.rotation_speed = rotation_speed
        self.missing_wall = missing_wall

    def update(self, dt):
        self.angle += self.rotation_speed * dt

    def get_walls(self):
        # Returns list of (p1, p2) pairs for each wall, considering missing_wall
        points = []
        for i in range(6):
            theta = self.angle + math.pi/3 * i
            x = self.center[0] + self.radius * math.cos(theta)
            y = self.center[1] + self.radius * math.sin(theta)
            points.append((x, y))
        walls = []
        for i in range(6):
            if self.missing_wall is not None and i == self.missing_wall:
                continue
            p1 = points[i]
            p2 = points[(i+1)%6]
            walls.append((np.array(p1), np.array(p2)))
        return walls

    def draw(self, surface, color=(200,200,200), width=5):
        points = []
        for i in range(6):
            theta = self.angle + math.pi/3 * i
            x = self.center[0] + self.radius * math.cos(theta)
            y = self.center[1] + self.radius * math.sin(theta)
            points.append((x, y))
        for i in range(6):
            if self.missing_wall is not None and i == self.missing_wall:
                continue
            p1 = points[i]
            p2 = points[(i+1)%6]
            pygame.draw.line(surface, color, p1, p2, width)

class Ball:
    def __init__(self, pos, vel, color):
        self.pos = np.array(pos, dtype=float)
        self.vel = np.array(vel, dtype=float)
        self.radius = BALL_RADIUS
        self.color = color
        self.omega = 0  # Angular velocity (for spinning effect)
        self.angle = 0  # Current angle (for spinning effect)

    def update(self, dt):
        self.vel[1] += GRAVITY * dt
        self.pos += self.vel * dt
        self.vel *= FRICTION
        self.omega *= BALL_ANGULAR_DAMPING
        self.angle += self.omega * dt

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, self.pos.astype(int), self.radius)
        # Draw a little line to show spinning
        tip = self.pos + rotate_vector(np.array([self.radius-2,0]), self.angle)
        pygame.draw.line(surface, (0,0,0), self.pos.astype(int), tip.astype(int), 3)

def reflect_velocity(vel, normal, wall_speed=0.0):
    # Reflect velocity along wall normal, adding wall's tangential velocity
    vn = np.dot(vel, normal)
    reflected = vel - 2 * vn * normal
    # Add wall_speed in tangent direction (simulate wall rotation)
    tangent = np.array([-normal[1], normal[0]])
    reflected += wall_speed * tangent
    return reflected

# ==================== Main Simulation Code =====================

def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_SIZE, SCREEN_SIZE))
    clock = pygame.time.Clock()

    # ---- Create Hexagons ----
    hexagons = []
    missing_walls = []
    for i in range(NUM_HEXAGONS):
        mw = None
        if i < NUM_HEXAGONS-1:
            mw = random.randint(0,5)
        missing_walls.append(mw)
        hexagons.append(Hexagon(CENTER, HEXAGON_SIZES[i], ROTATION_SPEEDS[i], missing_wall=mw))

    # ---- Create Balls ----
    balls = []
    inner_radius = HEXAGON_SIZES[0] * 0.7
    for i in range(5):
        angle = i * (2*math.pi/5)
        r = inner_radius * (0.5 + 0.3*random.random())
        pos = CENTER + rotate_vector(np.array([r,0]), angle)
        vel = rotate_vector(np.array([random.uniform(-60,60), random.uniform(-30,30)]), angle)
        color = BALL_COLORS[i]
        balls.append(Ball(pos, vel, color))

    running = True
    while running:
        dt = clock.tick(FPS)/1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # ---- Update Hexagons ----
        for hex in hexagons:
            hex.update(dt)

        # ---- Ball Physics & Collisions ----
        for ball in balls:
            ball.update(dt)
            # Determine which hexagon the ball is in (innermost first)
            hex_idx = None
            for i, hex in enumerate(hexagons):
                if point_in_hexagon(ball.pos, hex.center, hex.radius-ball.radius, hex.angle, hex.missing_wall):
                    hex_idx = i
            # Clamp to outermost if outside all
            if hex_idx is None:
                hex_idx = NUM_HEXAGONS-1

            # Collide with walls of current and adjacent hexagons
            for i in [hex_idx, max(hex_idx-1,0)]:
                hex = hexagons[i]
                for wi, (p1, p2) in enumerate(hex.get_walls()):
                    # Wall vector and normal
                    wall_vec = p2 - p1
                    wall_len = np.linalg.norm(wall_vec)
                    if wall_len == 0: continue
                    wall_dir = wall_vec / wall_len
                    wall_normal = np.array([-wall_dir[1], wall_dir[0]])
                    # Closest point on wall
                    proj = np.dot(ball.pos - p1, wall_dir)
                    proj = max(0, min(wall_len, proj))
                    closest = p1 + proj * wall_dir
                    dist = np.linalg.norm(ball.pos - closest)
                    if dist < ball.radius:
                        # Move ball out of wall
                        overlap = ball.radius - dist + 0.5
                        ball.pos += wall_normal * overlap
                        # Wall's tangential velocity at
