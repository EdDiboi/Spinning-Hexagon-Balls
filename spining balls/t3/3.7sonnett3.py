import pygame
import sys
import math
import random
from pygame.locals import *

# Initialize pygame
pygame.init()

# Configuration parameters (adjustable)
WIDTH, HEIGHT = 800, 800
BACKGROUND_COLOR = (10, 10, 30)
FPS = 60

# Physics parameters (adjustable)
GRAVITY = 0.2
FRICTION = 0.99
BALL_ELASTICITY = 0.8
WALL_ELASTICITY = 0.9

# Hexagon parameters (adjustable)
NUM_HEXAGONS = 4
HEX_ROTATION_SPEEDS = [0.2, 0.5, 0.8, 1.1]  # Degrees per frame
HEX_SIZES = [100, 200, 300, 400]  # Radius of each hexagon
HEX_COLORS = [(100, 100, 255), (100, 255, 100), (255, 100, 100), (255, 255, 100)]
WALL_THICKNESS = 5

# Ball parameters
NUM_BALLS = 5
BALL_RADIUS = 10
BALL_COLORS = [
    (255, 50, 50),    # Red
    (50, 255, 50),    # Green
    (50, 50, 255),    # Blue
    (255, 255, 50),   # Yellow
    (255, 50, 255)    # Magenta
]

# Set up the display
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")
clock = pygame.time.Clock()


class Ball:
    def __init__(self, x, y, radius, color):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        self.vx = random.uniform(-2, 2)
        self.vy = random.uniform(-2, 2)
        self.mass = radius * 0.5

    def update(self):
        # Apply gravity
        self.vy += GRAVITY
        
        # Apply friction
        self.vx *= FRICTION
        self.vy *= FRICTION
        
        # Update position
        self.x += self.vx
        self.y += self.vy
    
    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)


class Hexagon:
    def __init__(self, center_x, center_y, radius, color, rotation_speed):
        self.center_x = center_x
        self.center_y = center_y
        self.radius = radius
        self.color = color
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.missing_wall = random.randint(0, 5)  # Randomly select a missing wall
    
    def get_vertices(self):
        vertices = []
        for i in range(6):
            angle_rad = math.radians(self.angle + i * 60)
            x = self.center_x + self.radius * math.cos(angle_rad)
            y = self.center_y + self.radius * math.sin(angle_rad)
            vertices.append((x, y))
        return vertices
    
    def update(self):
        self.angle += self.rotation_speed
        if self.angle >= 360:
            self.angle -= 360
    
    def draw(self, surface):
        vertices = self.get_vertices()
        
        # Draw walls (except the missing one for inner hexagons)
        for i in range(6):
            if i != self.missing_wall or self.radius == max(HEX_SIZES):  # No missing wall for outermost hexagon
                start_pos = vertices[i]
                end_pos = vertices[(i + 1) % 6]
                pygame.draw.line(surface, self.color, start_pos, end_pos, WALL_THICKNESS)


def check_ball_wall_collision(ball, hexagon):
    vertices = hexagon.get_vertices()
    
    for i in range(6):
        # Skip the missing wall
        if i == hexagon.missing_wall and hexagon.radius != max(HEX_SIZES):
            continue
            
        # Get wall segment
        x1, y1 = vertices[i]
        x2, y2 = vertices[(i + 1) % 6]
        
        # Calculate the closest point on the line segment to the ball
        line_vec = (x2 - x1, y2 - y1)
        line_len = math.sqrt(line_vec[0]**2 + line_vec[1]**2)
        line_unit_vec = (line_vec[0] / line_len, line_vec[1] / line_len)
        
        # Vector from line start to ball
        ball_vec = (ball.x - x1, ball.y - y1)
        
        # Projection of ball_vec onto line_unit_vec
        proj_len = ball_vec[0] * line_unit_vec[0] + ball_vec[1] * line_unit_vec[1]
        proj_len = max(0, min(line_len, proj_len))
        
        # Closest point on line to ball
        closest_point = (x1 + line_unit_vec[0] * proj_len, y1 + line_unit_vec[1] * proj_len)
        
        # Distance from ball to closest point
        dist = math.sqrt((ball.x - closest_point[0])**2 + (ball.y - closest_point[1])**2)
        
        # Check for collision
        if dist <= ball.radius + WALL_THICKNESS/2:
            # Calculate normal vector (perpendicular to the wall)
            normal = (ball.x - closest_point[0], ball.y - closest_point[1])
            normal_len = math.sqrt(normal[0]**2 + normal[1]**2)
            
            if normal_len > 0:
                normal = (normal[0] / normal_len, normal[1] / normal_len)
                
                # Calculate relative velocity
                wall_velocity = [0, 0]
                if hexagon.rotation_speed != 0:
                    # Calculate tangential velocity of the wall at the collision point
                    angle_to_center = math.atan2(closest_point[1] - hexagon.center_y, 
                                                closest_point[0] - hexagon.center_x)
                    tangent_direction = (math.cos(angle_to_center + math.pi/2), 
                                        math.sin(angle_to_center + math.pi/2))
                    speed = hexagon.rotation_speed * math.pi / 180 * hexagon.radius
                    wall_velocity = (tangent_direction[0] * speed, tangent_direction[1] * speed)
                
                rel_vel_x = ball.vx - wall_velocity[0]
                rel_vel_y = ball.vy - wall_velocity[1]
                
                # Calculate velocity component along the normal
                vel_along_normal = rel_vel_x * normal[0] + rel_vel_y * normal[1]
                
                # Only bounce if the ball is moving toward the wall
                if vel_along_normal < 0:
                    # Calculate impulse
                    impulse = -(1 + WALL_ELASTICITY) * vel_along_normal
                    
                    # Apply impulse to ball's velocity
                    ball.vx += impulse * normal[0]
                    ball.vy += impulse * normal[1]
                    
                    # Add some of the wall's velocity to the ball
                    ball.vx += wall_velocity[0] * 0.3
                    ball.vy += wall_velocity[1] * 0.3
                    
                    # Move ball outside of wall
                    overlap = ball.radius + WALL_THICKNESS/2 - dist
                    ball.x += normal[0] * overlap * 1.1
                    ball.y += normal[1] * overlap * 1.1
                    
                    return True
    return False


def check_ball_ball_collision(ball1, ball2):
    dx = ball2.x - ball1.x
    dy = ball2.y - ball1.y
    distance = math.sqrt(dx**2 + dy**2)
    
    if distance < ball1.radius + ball2.radius:
        # Calculate normal and tangent vectors
        if distance == 0:  # Avoid division by zero
            nx, ny = 1, 0
        else:
            nx, ny = dx/distance, dy/distance
        
        # Calculate relative velocity along normal
        dvx = ball2.vx - ball1.vx
        dvy = ball2.vy - ball1.vy
        vel_along_normal = dvx * nx + dvy * ny
        
        # Don't resolve if balls are moving away from each other
        if vel_along_normal > 0:
            return
        
        # Calculate impulse
        impulse = -(1 + BALL_ELASTICITY) * vel_along_normal
        impulse /= 1/ball1.mass + 1/ball2.mass
        
        # Apply impulse
        ball1.vx -= impulse * nx / ball1.mass
        ball1.vy -= impulse * ny / ball1.mass
        ball2.vx += impulse * nx / ball2.mass
        ball2.vy += impulse * ny / ball2.mass
        
        # Separate balls to prevent sticking
        overlap = (ball1.radius + ball2.radius - distance) * 0.5
        ball1.x -= nx * overlap
        ball1.y -= ny * overlap
        ball2.x += nx * overlap
        ball2.y += ny * overlap


# Create hexagons
hexagons = []
for i in range(NUM_HEXAGONS):
    hexagons.append(Hexagon(
        WIDTH // 2, HEIGHT // 2,
        HEX_SIZES[i], HEX_COLORS[i], HEX_ROTATION_SPEEDS[i]
    ))

# Create balls (starting in the innermost hexagon)
balls = []
for i in range(NUM_BALLS):
    # Start balls in random positions within the innermost hexagon
    angle = random.uniform(0, 2 * math.pi)
    radius = random.uniform(0, HEX_SIZES[0] * 0.7)  # 70% of innermost hexagon radius
    x = WIDTH // 2 + radius * math.cos(angle)
    y = HEIGHT // 2 + radius * math.sin(angle)
    balls.append(Ball(x, y, BALL_RADIUS, BALL_COLORS[i]))

# Main game loop
running = True
while running:
    for event in pygame.event.get():
        if event.type == QUIT:
            running = False
        elif event.type == KEYDOWN:
            if event.key == K_ESCAPE:
                running = False
    
    # Fill the background
    screen.fill(BACKGROUND_COLOR)
    
    # Update and draw hexagons
    for hexagon in hexagons:
        hexagon.update()
        hexagon.draw(screen)
    
    # Update and draw balls
    for ball in balls:
        ball.update()
        
        # Check for collisions with hexagon walls
        for hexagon in hexagons:
            check_ball_wall_collision(ball, hexagon)
        
        # Draw the ball
        ball.draw(screen)
    
    # Check for ball-ball collisions
    for i in range(len(balls)):
        for j in range(i + 1, len(balls)):
            check_ball_ball_collision(balls[i], balls[j])
    
    # Update the display
    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
sys.exit()