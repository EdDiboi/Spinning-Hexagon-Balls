import pygame
import math
import random

# ==== Adjustable Parameters ====
SCREEN_WIDTH, SCREEN_HEIGHT = 900, 900
CENTER = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)

HEXAGON_COUNT = 4                      # Number of nested hexagons
HEXAGON_SIZES = [100, 180, 270, 370]   # Radii of hexagons (innermost to outermost)
HEXAGON_ROTATION_SPEEDS = [0.01, -0.008, 0.012, -0.005]  # Radians/frame (distinct for each hex)

BALL_COUNT = 5                         # Number of balls
BALL_COLORS = [(255,0,0), (0,255,0), (0,128,255), (255,255,0), (255,0,255)]
BALL_RADIUS = 15

GRAVITY = 0.24             # Gravity strength
FRICTION = 0.993           # Ball surface friction
WALL_ELASTICITY = 0.93     # Energy loss on collision

MAX_BALL_SPEED = 15        # Clamp for runaway situations

# ==============================

pygame.init()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
clock = pygame.time.Clock()

def rotate_point(cx, cy, x, y, angle):
    """Rotates point (x, y) around (cx, cy) by angle radians."""
    s, c = math.sin(angle), math.cos(angle)
    dx, dy = x-cx, y-cy
    return (cx + dx*c - dy*s, cy + dx*s + dy*c)

class Hexagon:
    def __init__(self, center, radius, rotation_speed, missing_wall=None):
        self.center = center
        self.radius = radius
        self.rotation = 0
        self.rotation_speed = rotation_speed
        self.missing_wall = missing_wall  # None or integer [0-5]
        self.vertices = []
        self.update_vertices()

    def update_vertices(self):
        """Update vertices based on current rotation."""
        self.vertices = []
        for i in range(6):
            angle = math.pi/3 * i + self.rotation
            x = self.center[0] + self.radius * math.cos(angle)
            y = self.center[1] + self.radius * math.sin(angle)
            self.vertices.append((x, y))

    def step(self):
        self.rotation += self.rotation_speed
        self.update_vertices()

    def draw(self, surface, color=(200,200,200), thickness=5):
        for i in range(6):
            if self.missing_wall is not None and i == self.missing_wall:
                continue
            p1 = self.vertices[i]
            p2 = self.vertices[(i+1)%6]
            pygame.draw.line(surface, color, p1, p2, thickness)
    
    def get_walls(self):
        """Return list of wall segments as (start, end, wall_index)."""
        walls = []
        for i in range(6):
            if self.missing_wall is not None and i == self.missing_wall:
                continue
            p1 = self.vertices[i]
            p2 = self.vertices[(i+1)%6]
            walls.append((p1, p2, i))
        return walls

    def point_inside(self, point):
        """Check if point is inside the hexagon."""
        # Ray casting method
        x, y = point
        count = 0
        for i in range(6):
            p1 = self.vertices[i]
            p2 = self.vertices[(i+1)%6]
            if ((p1[1] > y) != (p2[1] > y)) and \
               (x < (p2[0] - p1[0]) * (y - p1[1]) / (p2[1] - p1[1] + 1e-9) + p1[0]):
                count += 1
        return count % 2 == 1

class Ball:
    def __init__(self, x, y, radius, color):
        self.pos = [x, y]
        angle = random.uniform(0, 2*math.pi)
        speed = random.uniform(3, 7)
        self.vel = [math.cos(angle)*speed, math.sin(angle)*speed]
        self.radius = radius
        self.color = color
        self.in_hex_index = 0  # Which hexagon the ball is currently in

    def step(self):
        # Gravity
        self.vel[1] += GRAVITY

        # Friction
        self.vel[0] *= FRICTION
        self.vel[1] *= FRICTION

        # Clamp speed
        speed = math.hypot(*self.vel)
        if speed > MAX_BALL_SPEED:
            ratio = MAX_BALL_SPEED / speed
            self.vel[0] *= ratio
            self.vel[1] *= ratio

        self.pos[0] += self.vel[0]
        self.pos[1] += self.vel[1]

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.pos[0]), int(self.pos[1])), self.radius)

def point_to_line_distance(point, start, end):
    # Project point onto line segment; return min distance, and closest point
    x, y = point
    x1, y1 = start
    x2, y2 = end
    dx, dy = x2-x1, y2-y1
    if dx==dy==0:
        return math.hypot(x-x1, y-y1), start
    t = ((x-x1)*dx + (y-y1)*dy) / (dx*dx + dy*dy)
    t = max(0, min(1, t))
    closest = (x1 + t*dx, y1 + t*dy)
    return math.hypot(x-closest[0], y-closest[1]), closest

def reflect(velocity, wall_start, wall_end):
    # Reflect velocity vector across wall normal
    dx, dy = wall_end[0]-wall_start[0], wall_end[1]-wall_start[1]
    # Wall normal (perpendicular, outward)
    normal = (-dy, dx)
    norm_len = math.hypot(*normal)
    if norm_len == 0: return velocity
    normal = (normal[0]/norm_len, normal[1]/norm_len)
    v_dot_n = velocity[0]*normal[0] + velocity[1]*normal[1]
    reflected = (
        velocity[0] - 2*v_dot_n*normal[0],
        velocity[1] - 2*v_dot_n*normal[1]
    )
    return (reflected[0]*WALL_ELASTICITY, reflected[1]*WALL_ELASTICITY)

# --- Build all hexagons ---
hexagons = []
for idx in range(HEXAGON_COUNT):
    missing_wall = None
    if idx < HEXAGON_COUNT-1:
        missing_wall = random.randint(0,5)
    hexagons.append(Hexagon(CENTER, HEXAGON_SIZES[idx], HEXAGON_ROTATION_SPEEDS[idx],
                            missing_wall))

# --- Create balls inside innermost hexagon ---
balls = []
for i in range(BALL_COUNT):
    radius = BALL_RADIUS
    hex_inner = hexagons[0]
    angle = random.uniform(0, 2*math.pi)
    r = hex_inner.radius * 0.6 * random.uniform(0.3, 0.8)
    x = CENTER[0] + r * math.cos(angle)
    y = CENTER[1] + r * math.sin(angle)
    balls.append(Ball(x, y, radius, BALL_COLORS[i % len(BALL_COLORS)]))

def handle_ball_hexagon_collisions(ball, idx):
    """Detect and handle ball collisions with hex walls. Advance ball to next hex if it escapes."""
    current_hex = hexagons[idx]
    next_hex = hexagons[idx+1] if idx+1 < len(hexagons) else None
    prev_hex = hexagons[idx-1] if idx > 0 else None

    to_outside = False
    to_inside = False

    for wall_start, wall_end, wall_index in current_hex.get_walls():
        # Distance from ball center to wall segment:
        dist, closest = point_to_line_distance(ball.pos, wall_start, wall_end)
        # If ball overlaps wall, reflect
        if dist < ball.radius:
            # Move ball out of wall
            overlap = ball.radius - dist + 1.0
            n = ((ball.pos[0]-closest[0]), (ball.pos[1]-closest[1]))
            norm = math.hypot(n[0], n[1])
            if norm != 0:
                n = (n[0]/norm, n[1]/norm)
                ball.pos[0] += n[0]*overlap
                ball.pos[1] += n[1]*overlap

            # Reflect velocity, adding the wall's angular momentum as a tangential velocity kick
            tangential_angle = math.atan2(wall_end[1]-wall_start[1], wall_end[0]-wall_start[0]) + math.pi/2
            wall_ang_speed = current_hex.rotation_speed
            tangential_kick = wall_ang_speed * current_hex.radius * 0.2
            tx = math.cos(tangential_angle) * tangential_kick
            ty = math.sin(tangential_angle) * tangential_kick
            ball.vel = reflect(ball.vel, wall_start, wall_end)
            ball.vel = [ball.vel[0]+tx, ball.vel[1]+ty]

    # If there's a missing wall, and the ball is close enough to that edge, transition to next hex
    if current_hex.missing_wall is not None and next_hex is not None:
        i = current_hex.missing_wall
        wall_start = current_hex.vertices[i]
        wall_end = current_hex.vertices[(i+1)%6]
        dist, _ = point_to_line_distance(ball.pos, wall_start, wall_end)
        # Compute a thin "gate region" to detect passage
        midpoint = ((wall_start[0]+wall_end[0])/2, (wall_start[1]+wall_end[1])/2)
        gate_vec = (wall_end[0]-wall_start[0], wall_end[1]-wall_start[1])
        gate_len = math.hypot(*gate_vec)
        if dist < ball.radius+5:
            # Is ball center between the endpoints (project along wall vector)
            to_gate = (ball.pos[0]-wall_start[0], ball.pos[1]-wall_start[1])
            proj = (to_gate[0]*gate_vec[0] + to_gate[1]*gate_vec[1]) / (gate_len*gate_len+1e-9)
            if 0.05 < proj < 0.96:  # not near endpoints
                # Transfer to next hex
                if not next_hex.point_inside(ball.pos):
                    # Clamp to just inside next hex
                    norm_angle = math.atan2(ball.pos[1]-CENTER[1], ball.pos[0]-CENTER[0])
                    ball.pos[0] = CENTER[0] + (next_hex.radius-ball.radius-5)*math.cos(norm_angle)
                    ball.pos[1] = CENTER[1] + (next_hex.radius-ball.radius-5)*math.sin(norm_angle)
                ball.in_hex_index = idx+1

    # Similarly, if there's a missing wall in prev hex and near boundary, can return inward
    if prev_hex is not None and prev_hex.missing_wall is not None:
        i = prev_hex.missing_wall
        wall_start = prev_hex.vertices[i]
        wall_end = prev_hex.vertices[(i+1)%6]
        dist, _ = point_to_line_distance(ball.pos, wall_start, wall_end)
        gate_vec = (wall_end[0]-wall_start[0], wall_end[1]-wall_start[1])
        gate_len = math.hypot(*gate_vec)
        if dist < ball.radius+5:
            to_gate = (ball.pos[0]-wall_start[0], ball.pos[1]-wall_start[1])
            proj = (to_gate[0]*gate_vec[0] + to_gate[1]*gate_vec[1]) / (gate_len*gate_len+1e-9)
            if 0.05 < proj < 0.96:
                if not prev_hex.point_inside(ball.pos):
                    norm_angle = math.atan2(ball.pos[1]-CENTER[1], ball.pos[0]-CENTER[0])
                    ball.pos[0] = CENTER[0] + (prev_hex.radius-ball.radius-7)*math.cos(norm_angle)
                    ball.pos[1] = CENTER[1] + (prev_hex.radius-ball.radius-7)*math.sin(norm_angle)
                ball.in_hex_index = idx-1

# --- Main Simulation Loop ---
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    screen.fill((15,17,22))

    # Update hexagons
    for hexagon in hexagons:
        hexagon.step()

    # Draw hexagons
    for i,hexagon in enumerate(hexagons):
        color = (165,190,255) if i % 2 == 0 else (70,110,205)
        hexagon.draw(screen, color=color, thickness=7)
        # Draw "gate"
        if hexagon.missing_wall is not None:
            iwall = hexagon.missing_wall
            vs = hexagon.vertices[iwall]
            ve = hexagon.vertices[(iwall+1)%6]
            pygame.draw.line(screen, (60,255,120), vs, ve, 7)

    # Update and draw balls
    for ball in balls:
        ball.step()
        # Handle collisions with the current hexagon and possible transfer via open walls
        handle_ball_hexagon_collisions(ball, ball.in_hex_index)
        ball.draw(screen)

    pygame.display.flip()
    clock.tick(60) # 60 FPS

pygame.quit()
