import pygame
import sys
import math
import random
from pygame.locals import *

# Initialize pygame
pygame.init()

# Screen dimensions
WIDTH, HEIGHT = 800, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
BALL_COLORS = [
    (255, 0, 0),     # Red
    (0, 255, 0),     # Green
    (0, 0, 255),     # Blue
    (255, 255, 0),   # Yellow
    (255, 0, 255)    # Magenta
]

# Adjustable parameters
NUM_HEXAGONS = 3
NUM_BALLS = 5
MAX_BALL_RADIUS = 10
MIN_BALL_RADIUS = 5

# Physics parameters (all adjustable)
GRAVITY = 0.2
FRICTION = 0.99
ELASTICITY = 0.8
ROTATION_SPEED_FACTOR = 0.5
MAX_HEXAGON_SIZE = 300

class Ball:
    def __init__(self, x, y, radius, color):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        self.vx = random.uniform(-2, 2)
        self.vy = random.uniform(-2, 2)
        self.mass = radius * radius  # Mass proportional to area

    def update(self, gravity):
        # Apply gravity
        self.vy += gravity
        
        # Apply velocity
        self.x += self.vx
        self.y += self.vy
        
        # Apply friction
        self.vx *= FRICTION
        self.vy *= FRICTION
    
    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)

class Hexagon:
    def __init__(self, center_x, center_y, size, rotation_speed, missing_wall=None):
        self.center_x = center_x
        self.center_y = center_y
        self.size = size
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.missing_wall = missing_wall  # Index of the missing wall (0-5)
        
    def get_vertices(self):
        vertices = []
        for i in range(6):
            angle_rad = math.radians(self.angle + i * 60)
            x = self.center_x + self.size * math.cos(angle_rad)
            y = self.center_y + self.size * math.sin(angle_rad)
            vertices.append((x, y))
        return vertices
    
    def get_walls(self):
        vertices = self.get_vertices()
        walls = []
        for i in range(6):
            if i != self.missing_wall:  # Skip the missing wall
                # Create a wall from current vertex to next vertex
                start = vertices[i]
                end = vertices[(i + 1) % 6]
                walls.append((start, end))
        return walls
        
    def update(self):
        self.angle += self.rotation_speed
        if self.angle >= 360:
            self.angle -= 360
    
    def draw(self, surface):
        walls = self.get_walls()
        for wall in walls:
            pygame.draw.line(surface, WHITE, wall[0], wall[1], 2)

def line_intersection(line1, line2, ball_radius):
    # Extract points from lines
    x1, y1 = line1[0]
    x2, y2 = line1[1]
    x3, y3 = line2[0]
    x4, y4 = line2[1]
    
    # Calculate direction vectors
    dx1 = x2 - x1
    dy1 = y2 - y1
    dx2 = x4 - x3
    dy2 = y4 - y3
    
    # Calculate denominator
    denom = dx1 * dy2 - dy1 * dx2
    
    # Lines are parallel if denominator is zero
    if denom == 0:
        return False
    
    # Calculate parameters t and s
    t = ((x3 - x1) * dy2 - (y3 - y1) * dx2) / denom
    s = ((x3 - x1) * dy1 - (y3 - y1) * dx1) / denom
    
    # Check if intersection lies within both line segments
    if 0 <= t <= 1 and 0 <= s <= 1:
        # Calculate intersection point
        ix = x1 + t * dx1
        iy = y1 + t * dy1
        return (ix, iy)
    
    return False

def distance(p1, p2):
    return math.sqrt((p2[0] - p1[0])**2 + (p2[1] - p1[1])**2)

def check_ball_wall_collision(ball, wall):
    # Get line segment endpoints
    x1, y1 = wall[0]
    x2, y2 = wall[1]
    
    # Vector from point 1 to point 2
    line_vec_x = x2 - x1
    line_vec_y = y2 - y1
    line_len = math.sqrt(line_vec_x**2 + line_vec_y**2)
    
    # Normalize the line vector
    if line_len > 0:
        line_vec_x /= line_len
        line_vec_y /= line_len
    
    # Vector from point 1 to ball
    point_vec_x = ball.x - x1
    point_vec_y = ball.y - y1
    
    # Project point_vec onto the line vector
    proj_len = point_vec_x * line_vec_x + point_vec_y * line_vec_y
    
    # Find the closest point on the line segment to the ball
    if proj_len < 0:
        closest_x, closest_y = x1, y1
    elif proj_len > line_len:
        closest_x, closest_y = x2, y2
    else:
        closest_x = x1 + line_vec_x * proj_len
        closest_y = y1 + line_vec_y * proj_len
    
    # Calculate distance between ball and closest point
    dist_x = ball.x - closest_x
    dist_y = ball.y - closest_y
    dist = math.sqrt(dist_x**2 + dist_y**2)
    
    # Check for collision
    if dist <= ball.radius:
        # Calculate normal vector
        if dist > 0:
            normal_x = dist_x / dist
            normal_y = dist_y / dist
        else:
            # If ball center is exactly on the line, use perpendicular to line
            normal_x = -line_vec_y
            normal_y = line_vec_x
            
        # Calculate dot product of velocity and normal
        dot_product = ball.vx * normal_x + ball.vy * normal_y
        
        # Reflect velocity only if moving toward the wall
        if dot_product < 0:
            # Calculate reflection
            ball.vx = ELASTICITY * (ball.vx - 2 * dot_product * normal_x)
            ball.vy = ELASTICITY * (ball.vy - 2 * dot_product * normal_y)
            
            # Move ball out of collision
            overlap = ball.radius - dist
            ball.x += normal_x * overlap
            ball.y += normal_y * overlap
            
            # Apply angular momentum effect (wall rotation affects ball)
            tangent_x = -normal_y
            tangent_y = normal_x
            wall_speed = line_len * (wall[0][0] - CENTER_X) / 500  # Approximation of wall speed
            ball.vx += tangent_x * wall_speed * 0.02
            ball.vy += tangent_y * wall_speed * 0.02
            
            return True
    
    return False

def check_ball_ball_collision(ball1, ball2):
    dx = ball2.x - ball1.x
    dy = ball2.y - ball1.y
    distance = math.sqrt(dx*dx + dy*dy)
    
    # Check for collision
    if distance < ball1.radius + ball2.radius:
        # Calculate unit normal vector
        if distance > 0:
            nx = dx / distance
            ny = dy / distance
        else:
            nx, ny = 1, 0  # Arbitrary direction if balls are exactly at same position
            
        # Calculate relative velocity
        dvx = ball2.vx - ball1.vx
        dvy = ball2.vy - ball1.vy
        
        # Calculate velocity along the normal
        normal_vel = dvx * nx + dvy * ny
        
        # No collision if balls are moving away from each other
        if normal_vel > 0:
            return
            
        # Calculate impulse
        total_mass = ball1.mass + ball2.mass
        impulse = (2 * normal_vel) / total_mass
        
        # Apply impulse to each ball
        ball1.vx += impulse * ball2.mass * nx * ELASTICITY
        ball1.vy += impulse * ball2.mass * ny * ELASTICITY
        ball2.vx -= impulse * ball1.mass * nx * ELASTICITY
        ball2.vy -= impulse * ball1.mass * ny * ELASTICITY
        
        # Move balls apart to avoid sticking
        overlap = (ball1.radius + ball2.radius - distance) / 2
        ball1.x -= overlap * nx
        ball1.y -= overlap * ny
        ball2.x += overlap * nx
        ball2.y += overlap * ny

def point_in_hexagon(point, hexagon):
    # Ray casting algorithm to determine if point is in hexagon
    x, y = point
    vertices = hexagon.get_vertices()
    n = len(vertices)
    inside = False
    
    p1x, p1y = vertices[0]
    for i in range(n + 1):
        p2x, p2y = vertices[i % n]
        if y > min(p1y, p2y):
            if y <= max(p1y, p2y):
                if x <= max(p1x, p2x):
                    if p1y != p2y:
                        x_intersect = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                    if p1x == p2x or x <= x_intersect:
                        inside = not inside
        p1x, p1y = p2x, p2y
    
    return inside

# Create hexagons
CENTER_X, CENTER_Y = WIDTH // 2, HEIGHT // 2
hexagons = []

for i in range(NUM_HEXAGONS):
    size = MAX_HEXAGON_SIZE - (i * (MAX_HEXAGON_SIZE // NUM_HEXAGONS))
    rotation_speed = ROTATION_SPEED_FACTOR * (i + 1) * (1 if i % 2 == 0 else -1)
    
    # All hexagons except the outermost have a missing wall
    missing_wall = None if i == 0 else random.randint(0, 5)
    
    hexagons.append(Hexagon(CENTER_X, CENTER_Y, size, rotation_speed, missing_wall))

# Create balls inside the innermost hexagon
innermost_hexagon = hexagons[-1]
inner_radius = innermost_hexagon.size * 0.7  # Keep balls away from edges initially

balls = []
for i in range(NUM_BALLS):
    # Place balls in random positions inside the innermost hexagon
    angle = random.uniform(0, 2 * math.pi)
    distance_from_center = random.uniform(0, inner_radius * 0.5)
    x = CENTER_X + distance_from_center * math.cos(angle)
    y = CENTER_Y + distance_from_center * math.sin(angle)
    
    radius = random.randint(MIN_BALL_RADIUS, MAX_BALL_RADIUS)
    color = BALL_COLORS[i % len(BALL_COLORS)]
    
    balls.append(Ball(x, y, radius, color))

# Main game loop
clock = pygame.time.Clock()
running = True

# Display instructions
font = pygame.font.SysFont(None, 24)
instructions = [
    "Controls:",
    "G/g: Increase/decrease gravity",
    "F/f: Increase/decrease friction",
    "E/e: Increase/decrease elasticity",
    "R/r: Increase/decrease rotation speed",
    "Space: Reset simulation",
    "Esc: Quit"
]

while running:
    for event in pygame.event.get():
        if event.type == QUIT:
            running = False
        elif event.type == KEYDOWN:
            # Control parameters with keyboard
            if event.key == K_ESCAPE:
                running = False
            elif event.key == K_g:
                GRAVITY += 0.05
            elif event.key == K_G:
                GRAVITY = max(0, GRAVITY - 0.05)
            elif event.key == K_f:
                FRICTION += 0.01
                if FRICTION > 1:
                    FRICTION = 1
            elif event.key == K_F:
                FRICTION -= 0.01
                if FRICTION < 0:
                    FRICTION = 0
            elif event.key == K_e:
                ELASTICITY += 0.05
                if ELASTICITY > 1:
                    ELASTICITY = 1
            elif event.key == K_E:
                ELASTICITY -= 0.05
                if ELASTICITY < 0:
                    ELASTICITY = 0
            elif event.key == K_r:
                ROTATION_SPEED_FACTOR += 0.1
            elif event.key == K_R:
                ROTATION_SPEED_FACTOR = max(0, ROTATION_SPEED_FACTOR - 0.1)
                
                # Update hexagon rotation speeds
                for i, hexagon in enumerate(hexagons):
                    hexagon.rotation_speed = ROTATION_SPEED_FACTOR * (i + 1) * (1 if i % 2 == 0 else -1)
            elif event.key == K_SPACE:
                # Reset ball positions
                balls = []
                for i in range(NUM_BALLS):
                    angle = random.uniform(0, 2 * math.pi)
                    distance_from_center = random.uniform(0, inner_radius * 0.5)
                    x = CENTER_X + distance_from_center * math.cos(angle)
                    y = CENTER_Y + distance_from_center * math.sin(angle)
                    
                    radius = random.randint(MIN_BALL_RADIUS, MAX_BALL_RADIUS)
                    color = BALL_COLORS[i % len(BALL_COLORS)]
                    
                    balls.append(Ball(x, y, radius, color))
    
    # Clear screen
    screen.fill(BLACK)
    
    # Update and draw hexagons
    for hexagon in hexagons:
        hexagon.update()
        hexagon.draw(screen)
    
    # Update ball physics
    for ball in balls:
        ball.update(GRAVITY)
        
        # Check ball-ball collisions
        for other_ball in balls:
            if ball != other_ball:
                check_ball_ball_collision(ball, other_ball)
        
        # Check ball-wall collisions with all hexagons
        for hexagon in hexagons:
            walls = hexagon.get_walls()
            for wall in walls:
                check_ball_wall_collision(ball, wall)
    
    # Draw balls
    for ball in balls:
        ball.draw(screen)
    
    # Display parameters
    y_offset = 10
    for instruction in instructions:
        text = font.render(instruction, True, WHITE)
        screen.blit(text, (10, y_offset))
        y_offset += 25
    
    # Display current parameter values
    params = [
        f"Gravity: {GRAVITY:.2f}",
        f"Friction: {FRICTION:.2f}",
        f"Elasticity: {ELASTICITY:.2f}",
        f"Rotation Speed: {ROTATION_SPEED_FACTOR:.2f}"
    ]
    
    y_offset = 10
    for param in params:
        text = font.render(param, True, WHITE)
        screen.blit(text, (WIDTH - text.get_width() - 10, y_offset))
        y_offset += 25
    
    # Update display
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()
