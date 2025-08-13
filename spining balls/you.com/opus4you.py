import pygame
import math
import random
from dataclasses import dataclass
from typing import List, Tuple, Optional

# Initialize Pygame
pygame.init()

# Constants and adjustable parameters
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 800
FPS = 60

# Adjustable parameters
GRAVITY = 0.3  # Gravity strength
FRICTION = 0.99  # Friction coefficient (1 = no friction)
BALL_ELASTICITY = 0.8  # Ball bounce elasticity
WALL_ELASTICITY = 0.9  # Wall bounce elasticity
NUM_HEXAGONS = 4  # Number of nested hexagons
NUM_BALLS = 5  # Number of balls

# Hexagon parameters
HEXAGON_SIZES = [100, 150, 200, 250]  # Radius of each hexagon
ROTATION_SPEEDS = [0.02, -0.015, 0.01, -0.005]  # Rotation speed for each hexagon (radians/frame)

# Ball parameters
BALL_RADIUS = 8
BALL_COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]

@dataclass
class Vector2D:
    """Simple 2D vector class for physics calculations"""
    x: float
    y: float
    
    def __add__(self, other):
        return Vector2D(self.x + other.x, self.y + other.y)
    
    def __sub__(self, other):
        return Vector2D(self.x - other.x, self.y - other.y)
    
    def __mul__(self, scalar):
        return Vector2D(self.x * scalar, self.y * scalar)
    
    def magnitude(self):
        return math.sqrt(self.x ** 2 + self.y ** 2)
    
    def normalize(self):
        mag = self.magnitude()
        if mag > 0:
            return Vector2D(self.x / mag, self.y / mag)
        return Vector2D(0, 0)
    
    def dot(self, other):
        return self.x * other.x + self.y * other.y

class Ball:
    """Ball with physics properties"""
    def __init__(self, x, y, color):
        self.pos = Vector2D(x, y)
        self.vel = Vector2D(random.uniform(-2, 2), random.uniform(-2, 2))
        self.color = color
        self.radius = BALL_RADIUS
        self.mass = 1.0
        
    def update(self):
        """Update ball position with physics"""
        # Apply gravity
        self.vel.y += GRAVITY
        
        # Apply friction
        self.vel = self.vel * FRICTION
        
        # Update position
        self.pos = self.pos + self.vel
        
    def draw(self, screen):
        """Draw the ball"""
        pygame.draw.circle(screen, self.color, 
                         (int(self.pos.x), int(self.pos.y)), 
                         self.radius)

class Hexagon:
    """Rotating hexagon with optional missing wall"""
    def __init__(self, center_x, center_y, radius, rotation_speed, missing_wall=None):
        self.center = Vector2D(center_x, center_y)
        self.radius = radius
        self.rotation = 0
        self.rotation_speed = rotation_speed
        self.missing_wall = missing_wall  # Index of missing wall (0-5) or None
        
    def get_vertices(self):
        """Get current vertices of the hexagon"""
        vertices = []
        for i in range(6):
            angle = self.rotation + (i * math.pi / 3)
            x = self.center.x + self.radius * math.cos(angle)
            y = self.center.y + self.radius * math.sin(angle)
            vertices.append(Vector2D(x, y))
        return vertices
    
    def get_walls(self):
        """Get wall segments (excluding missing wall if any)"""
        vertices = self.get_vertices()
        walls = []
        for i in range(6):
            if self.missing_wall != i:
                walls.append((vertices[i], vertices[(i + 1) % 6]))
        return walls
    
    def update(self):
        """Update rotation"""
        self.rotation += self.rotation_speed
        
    def draw(self, screen):
        """Draw the hexagon"""
        vertices = self.get_vertices()
        for i in range(6):
            if self.missing_wall != i:
                start = vertices[i]
                end = vertices[(i + 1) % 6]
                pygame.draw.line(screen, (200, 200, 200), 
                               (int(start.x), int(start.y)), 
                               (int(end.x), int(end.y)), 3)

def line_segment_intersection(p1, p2, p3, p4):
    """Check if line segments (p1,p2) and (p3,p4) intersect"""
    def ccw(A, B, C):
        return (C.y - A.y) * (B.x - A.x) > (B.y - A.y) * (C.x - A.x)
    
    return ccw(p1, p3, p4) != ccw(p2, p3, p4) and ccw(p1, p2, p3) != ccw(p1, p2, p4)

def point_to_line_distance(point, line_start, line_end):
    """Calculate shortest distance from point to line segment"""
    line_vec = line_end - line_start
    point_vec = point - line_start
    line_len = line_vec.magnitude()
    
    if line_len == 0:
        return point_vec.magnitude()
    
    line_unitvec = line_vec.normalize()
    proj_length = point_vec.dot(line_unitvec)
    proj_length = max(0.0, min(line_len, proj_length))
    
    closest_point = line_start + line_unitvec * proj_length
    return (point - closest_point).magnitude()

def get_wall_normal(wall_start, wall_end):
    """Get normal vector to wall (pointing inward)"""
    wall_vec = wall_end - wall_start
    normal = Vector2D(-wall_vec.y, wall_vec.x)
    return normal.normalize()

def handle_ball_wall_collision(ball, wall_start, wall_end, wall_velocity):
    """Handle collision between ball and rotating wall"""
    # Check if ball is close enough to wall
    distance = point_to_line_distance(ball.pos, wall_start, wall_end)
    
    if distance < ball.radius:
        # Get wall normal
        normal = get_wall_normal(wall_start, wall_end)
        
        # Calculate relative velocity (ball velocity - wall velocity at contact point)
        # For rotating walls, we need to consider the tangential velocity
        wall_center = Vector2D((wall_start.x + wall_end.x) / 2, 
                              (wall_start.y + wall_end.y) / 2)
        
        # Reflect ball velocity
        vel_normal = normal * ball.vel.dot(normal)
        vel_tangent = ball.vel - vel_normal
        
        # Apply elasticity and add wall momentum transfer
        ball.vel = vel_tangent - vel_normal * WALL_ELASTICITY
        
        # Push ball out of wall
        penetration = ball.radius - distance
        ball.pos = ball.pos + normal * penetration * 1.1
        
        # Add some angular momentum from rotating wall
        if wall_velocity != 0:
            tangent = Vector2D(normal.y, -normal.x)
            ball.vel = ball.vel + tangent * wall_velocity * 0.1

def handle_ball_ball_collision(ball1, ball2):
    """Handle collision between two balls"""
    diff = ball2.pos - ball1.pos
    distance = diff.magnitude()
    
    if distance < ball1.radius + ball2.radius and distance > 0:
        # Normalize collision vector
        collision = diff.normalize()
        
        # Calculate relative velocity
        relative_vel = ball2.vel - ball1.vel
        speed = relative_vel.dot(collision)
        
        if speed < 0:  # Balls moving towards each other
            # Calculate new velocities
            impulse = collision * (2 * speed / (ball1.mass + ball2.mass))
            ball1.vel = ball1.vel + impulse * ball2.mass * BALL_ELASTICITY
            ball2.vel = ball2.vel - impulse * ball1.mass * BALL_ELASTICITY
            
            # Separate balls
            overlap = ball1.radius + ball2.radius - distance
            separation = collision * (overlap / 2)
            ball1.pos = ball1.pos - separation
            ball2.pos = ball2.pos + separation

def main():
    """Main simulation loop"""
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")
    clock = pygame.time.Clock()
    
    # Create hexagons (inner to outer)
    hexagons = []
    for i in range(NUM_HEXAGONS):
        missing_wall = None
        if i < NUM_HEXAGONS - 1:  # All except outermost have missing wall
            missing_wall = random.randint(0, 5)
        
        hexagon = Hexagon(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, 
                         HEXAGON_SIZES[i], ROTATION_SPEEDS[i], missing_wall)
        hexagons.append(hexagon)
    
    # Create balls in innermost hexagon
    balls = []
    inner_radius = HEXAGON_SIZES[0] - BALL_RADIUS - 10
    for i in range(NUM_BALLS):
        angle = (i / NUM_BALLS) * 2 * math.pi
        x = SCREEN_WIDTH // 2 + inner_radius * math.cos(angle) * 0.5
        y = SCREEN_HEIGHT // 2 + inner_radius * math.sin(angle) * 0.5
        ball = Ball(x, y, BALL_COLORS[i % len(BALL_COLORS)])
        balls.append(ball)
    
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    # Reset balls to center
                    for ball in balls:
                        ball.pos = Vector2D(SCREEN_WIDTH // 2 + random.uniform(-20, 20),
                                          SCREEN_HEIGHT // 2 + random.uniform(-20, 20))
                        ball.vel = Vector2D(random.uniform(-3, 3), random.uniform(-3, 3))
        
        # Clear screen
        screen.fill((20, 20, 20))
        
        # Update and draw hexagons
        for hexagon in hexagons:
            hexagon.update()
            hexagon.draw(screen)
        
        # Update balls
        for ball in balls:
            ball.update()
            
            # Check collisions with hexagon walls
            for hexagon in hexagons:
                walls = hexagon.get_walls()
                for wall_start, wall_end in walls:
                    handle_ball_wall_collision(ball, wall_start, wall_end, 
                                             hexagon.rotation_speed * hexagon.radius)
        
        # Check ball-ball collisions
        for i in range(len(balls)):
            for j in range(i + 1, len(balls)):
                handle_ball_ball_collision(balls[i], balls[j])
        
        # Draw balls
        for ball in balls:
            ball.draw(screen)
        
        # Draw instructions
        font = pygame.font.Font(None, 24)
        text = font.render("Press SPACE to reset balls", True, (255, 255, 255))
        screen.blit(text, (10, 10))
        
        pygame.display.flip()
        clock.tick(FPS)
    
    pygame.quit()

if __name__ == "__main__":
    main()
