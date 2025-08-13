import pygame
import numpy as np
import random
import math

# Adjustable parameters
WIDTH, HEIGHT = 900, 900
FPS = 60

NUM_HEXAGONS = 4
HEX_SIZES = [80, 140, 200, 260]  # Radii of hexagons from innermost to outermost
ROTATION_SPEEDS = [0.8, -0.5, 0.3, -0.2]  # radians per second for each hexagon
GRAVITY = 400  # pixels per second^2
FRICTION = 0.995  # velocity multiplier per frame (air friction)
BALL_FRICTION = 0.9  # friction on collision (energy loss)
BALL_RADIUS = 12

NUM_BALLS = 5
BALL_COLORS = [
    (255, 50, 50),
    (50, 255, 50),
    (50, 50, 255),
    (255, 255, 50),
    (255, 50, 255),
]

# Physics constants
DT = 1 / FPS

# Helper functions
def rotate_point(point, angle, origin=(0, 0)):
    """Rotate a point counterclockwise by a given angle around origin."""
    ox, oy = origin
    px, py = point
    qx = ox + math.cos(angle) * (px - ox) - math.sin(angle) * (py - oy)
    qy = oy + math.sin(angle) * (px - ox) + math.cos(angle) * (py - oy)
    return qx, qy


def line_intersection(p1, p2, p3, p4):
    """Return intersection point of lines p1p2 and p3p4 or None if no intersection."""
    # Using parametric form
    x1, y1 = p1
    x2, y2 = p2
    x3, y3 = p3
    x4, y4 = p4

    denom = (y4 - y3) * (x2 - x1) - (x4 - x3) * (y2 - y1)
    if denom == 0:
        return None  # Parallel lines

    ua = ((x4 - x3) * (y1 - y3) - (y4 - y3) * (x1 - x3)) / denom
    ub = ((x2 - x1) * (y1 - y3) - (y2 - y1) * (x1 - x3)) / denom

    if 0 <= ua <= 1 and 0 <= ub <= 1:
        x = x1 + ua * (x2 - x1)
        y = y1 + ua * (y2 - y1)
        return x, y
    return None


def point_line_distance(point, line_start, line_end):
    """Calculate shortest distance from point to line segment."""
    px, py = point
    x1, y1 = line_start
    x2, y2 = line_end

    line_mag = math.hypot(x2 - x1, y2 - y1)
    if line_mag < 1e-8:
        return math.hypot(px - x1, py - y1)

    u = ((px - x1) * (x2 - x1) + (py - y1) * (y2 - y1)) / (line_mag ** 2)
    u = max(0, min(1, u))
    ix = x1 + u * (x2 - x1)
    iy = y1 + u * (y2 - y1)
    return math.hypot(px - ix, py - iy), (ix, iy), u


class Hexagon:
    def __init__(self, center, radius, rotation_speed, missing_wall_index):
        self.center = center
        self.radius = radius
        self.rotation_speed = rotation_speed  # radians per second
        self.angle = 0  # current rotation angle
        self.missing_wall = missing_wall_index  # index of missing wall (0-5)

    def update(self, dt):
        self.angle += self.rotation_speed * dt
        self.angle %= 2 * math.pi

    def get_vertices(self):
        cx, cy = self.center
        vertices = []
        for i in range(6):
            angle = self.angle + i * math.pi / 3
            x = cx + self.radius * math.cos(angle)
            y = cy + self.radius * math.sin(angle)
            vertices.append((x, y))
        return vertices

    def get_walls(self):
        """Return list of wall segments (start, end) except missing wall."""
        verts = self.get_vertices()
        walls = []
        for i in range(6):
            if i == self.missing_wall:
                continue
            start = verts[i]
            end = verts[(i + 1) % 6]
            walls.append((start, end))
        return walls

    def wall_angular_velocity(self, wall_index):
        """Return angular velocity vector at midpoint of wall."""
        # Angular velocity vector at a point = omega cross r
        # omega = rotation_speed (scalar), r = vector from center to point
        verts = self.get_vertices()
        start = verts[wall_index]
        end = verts[(wall_index + 1) % 6]
        mid = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
        cx, cy = self.center
        rx, ry = mid[0] - cx, mid[1] - cy
        # omega vector points out of screen (z axis)
        # velocity = omega * (-ry, rx)
        vx = -self.rotation_speed * ry
        vy = self.rotation_speed * rx
        return vx, vy


class Ball:
    def __init__(self, pos, vel, color):
        self.pos = np.array(pos, dtype=float)
        self.vel = np.array(vel, dtype=float)
        self.color = color
        self.radius = BALL_RADIUS
        self.angular_velocity = 0  # spin (not visually shown but affects physics)

    def update(self, dt):
        # Apply gravity
        self.vel[1] += GRAVITY * dt
        # Apply friction (air resistance)
        self.vel *= FRICTION
        # Update position
        self.pos += self.vel * dt

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, self.pos.astype(int), self.radius)


def reflect_velocity(v, normal):
    """Reflect velocity vector v about normal vector (normalized)."""
    v = np.array(v)
    n = np.array(normal)
    n = n / np.linalg.norm(n)
    return v - 2 * np.dot(v, n) * n


def ball_wall_collision(ball, wall_start, wall_end, wall_angular_velocity):
    """
    Check and resolve collision between ball and a wall segment.
    wall_angular_velocity is the velocity vector of the wall at collision point.
    """
    dist, closest_point, u = point_line_distance(ball.pos, wall_start, wall_end)
    if dist < ball.radius:
        # Collision detected
        normal = ball.pos - np.array(closest_point)
        if np.linalg.norm(normal) == 0:
            # Ball center exactly on wall line, push out along wall normal
            wall_vec = np.array(wall_end) - np.array(wall_start)
            normal = np.array([-wall_vec[1], wall_vec[0]])
        normal = normal / np.linalg.norm(normal)

        # Relative velocity of ball to wall at collision point
        rel_vel = ball.vel - np.array(wall_angular_velocity)

        # Reflect relative velocity about normal
        new_rel_vel = reflect_velocity(rel_vel, normal)

        # Apply friction and energy loss on collision
        new_rel_vel *= BALL_FRICTION

        # New ball velocity = wall velocity + reflected relative velocity
        ball.vel = np.array(wall_angular_velocity) + new_rel_vel

        # Push ball out of wall to prevent sticking
        penetration = ball.radius - dist
        ball.pos += normal * penetration

        # Angular momentum transfer (simplified)
        # Spin change proportional to tangential component of relative velocity
        tangent = np.array([-normal[1], normal[0]])
        tangential_vel = np.dot(rel_vel, tangent)
        ball.angular_velocity += tangential_vel * 0.1  # arbitrary factor


def point_in_polygon(point, polygon):
    """Check if point is inside polygon using ray casting."""
    x, y = point
    count = 0
    n = len(polygon)
    for i in range(n):
        x1, y1 = polygon[i]
        x2, y2 = polygon[(i + 1) % n]
        if y1 == y2:
            continue
        if y < min(y1, y2):
            continue
        if y >= max(y1, y2):
            continue
        xint = (y - y1) * (x2 - x1) / (y2 - y1 + 1e-10) + x1
        if xint > x:
            count += 1
    return count % 2 == 1


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Bouncing Balls in Nested Rotating Hexagons")
    clock = pygame.time.Clock()

    center = (WIDTH // 2, HEIGHT // 2)

    # Create hexagons with one missing wall each (except outermost)
    hexagons = []
    for i in range(NUM_HEXAGONS):
        missing_wall = None
        if i < NUM_HEXAGONS - 1:
            missing_wall = random.randint(0, 5)
        else:
            missing_wall = -1  # no missing wall for outermost
        hexagon = Hexagon(
            center,
            HEX_SIZES[i],
            ROTATION_SPEEDS[i],
            missing_wall,
        )
        hexagons.append(hexagon)

    # Initialize balls inside innermost hexagon
    balls = []
    inner_hex = hexagons[0]
    verts = inner_hex.get_vertices()
    # Simple approach: random points inside hexagon bounding circle, check inside polygon
    attempts = 0
    while len(balls) < NUM_BALLS and attempts < 1000:
        attempts += 1
        angle = random.uniform(0, 2 * math.pi)
        r = random.uniform(0, inner_hex.radius * 0.7)
        x = center[0] + r * math.cos(angle)
        y = center[1] + r * math.sin(angle)
        if point_in_polygon((x, y), verts):
            balls.append(Ball((x, y), (0, 0), BALL_COLORS[len(balls)]))

    running = True
    while running:
        dt = clock.tick(FPS) / 1000

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # Update hexagons rotation
        for hexagon in hexagons:
            hexagon.update(dt)

        # Update balls physics
        for ball in balls:
            ball.update(dt)

        # Collision detection and response
        # For each ball, check collisions with all hexagon walls
        # Also handle passing through missing walls between hexagons

        # Determine which hexagon each ball is currently inside
        # Balls can be inside multiple hexagons if near missing walls
        ball_hex_indices = []
        for ball in balls:
            inside_indices = []
            for i, hexagon in enumerate(hexagons):
                verts = hexagon.get_vertices()
                if point_in_polygon(ball.pos, verts):
                    inside_indices.append(i)
            ball_hex_indices.append(inside_indices)

        # For each ball, check collisions with walls of hexagons it is inside or adjacent
        for b_idx, ball in enumerate(balls):
            inside = ball_hex_indices[b_idx]
            # To allow smooth passing, check walls of hexagons inside and adjacent
            hexes_to_check = set(inside)
            for i in inside:
                if i > 0:
                    hexes_to_check.add(i - 1)
                if i < NUM_HEXAGONS - 1:
                    hexes_to_check.add(i + 1)

            for h_idx in hexes_to_check:
                hexagon = hexagons[h_idx]
                walls = hexagon.get_walls()
                for w_idx, (start, end) in enumerate(walls):
                    # Skip missing wall (already excluded)
                    # Get wall angular velocity
                    wall_ang_vel = hexagon.wall_angular_velocity(
                        (w_idx if w_idx < hexagon.missing_wall or hexagon.missing_wall == -1 else w_idx + 1)
                        if hexagon.missing_wall != -1 else w_idx
                    )
                    ball_wall_collision(ball, start, end, wall_ang_vel)

        # Clear screen
        screen.fill((30, 30, 30))

        # Draw hexagons
        for hexagon in hexagons:
            verts = hexagon.get_vertices()
            # Draw walls except missing wall
            for i in range(6):
                if i == hexagon.missing_wall:
                    continue
                start = verts[i]
                end = verts[(i + 1) % 6]
                pygame.draw.line(screen, (200, 200, 200), start, end, 3)

        # Draw balls
        for ball in balls:
            ball.draw(screen)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
    