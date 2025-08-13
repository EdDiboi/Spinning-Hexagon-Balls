import pygame
import math
import random
import sys
from pygame.locals import *

# Initialize pygame
pygame.init()

# Constants
WIDTH, HEIGHT = 800, 600
FPS = 60
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAVITY = 0.2
FRICTION = 0.99
BALL_RADIUS = 10
WALL_THICKNESS = 3

# Adjustable parameters (can be modified for experimentation)
params = {
    'gravity': 0.2,
    'friction': 0.99,
    'rotation_speeds': [0.5, -0.8, 1.2, -0.3],  # Speeds for each hexagon
    'hexagon_sizes': [250, 200, 150, 100],      # Radii for each hexagon
    'ball_colors': [
        (255, 0, 0),    # Red
        (0, 255, 0),    # Green
        (0, 0, 255),    # Blue
        (255, 255, 0),  # Yellow
        (255, 0, 255)   # Magenta
    ]
}

class Ball:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.vx = random.uniform(-3, 3)
        self.vy = random.uniform(-3, 3)
        self.radius = BALL_RADIUS
        self.color = color
        self.mass = self.radius * 0.1
    
    def update(self):
        # Apply gravity
        self.vy += params['gravity']
        
        # Apply friction
        self.vx *= params['friction']
        self.vy *= params['friction']
        
        # Update position
        self.x += self.vx
        self.y += self.vy
    
    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)
    
    def check_wall_collision(self, wall):
        # Simple line-circle collision detection
        x1, y1, x2, y2 = wall
        
        # Vector from point 1 to point 2
        d_x = x2 - x1
        d_y = y2 - y1
        
        # Vector from point 1 to ball
        ball_dx = self.x - x1
        ball_dy = self.y - y1
        
        # Project ball vector onto wall vector
        dot_product = ball_dx * d_x + ball_dy * d_y
        wall_length_sq = d_x * d_x + d_y * d_y
        projection = dot_product / wall_length_sq
        
        # Find closest point on wall to ball
        if projection < 0:
            closest_x = x1
            closest_y = y1
        elif projection > 1:
            closest_x = x2
            closest_y = y2
        else:
            closest_x = x1 + projection * d_x
            closest_y = y1 + projection * d_y
        
        # Distance from ball to closest point
        dist_x = self.x - closest_x
        dist_y = self.y - closest_y
        distance = math.sqrt(dist_x * dist_x + dist_y * dist_y)
        
        if distance < self.radius + WALL_THICKNESS/2:
            # Collision detected
            if distance > 0:  # Avoid division by zero
                # Normal vector
                nx = dist_x / distance
                ny = dist_y / distance
                
                # Relative velocity
                rvx = -self.vx
                rvy = -self.vy
                
                # Calculate impulse
                impulse = 2 * (rvx * nx + rvy * ny) / self.mass
                
                # Apply impulse
                self.vx += impulse * nx * 0.8  # 0.8 is coefficient of restitution
                self.vy += impulse * ny * 0.8
            
            # Move ball out of collision
            overlap = self.radius + WALL_THICKNESS/2 - distance
            self.x += overlap * nx
            self.y += overlap * ny

class Hexagon:
    def __init__(self, radius, rotation_speed, level):
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.level = level
        self.missing_wall = random.randint(0, 5) if level > 0 else -1  # Outermost hexagon has all walls
        
    def get_vertices(self, center_x, center_y):
        vertices = []
        for i in range(6):
            if i == self.missing_wall:
                continue  # Skip the missing wall
            angle_deg = 60 * i + self.angle
            angle_rad = math.radians(angle_deg)
            x = center_x + self.radius * math.cos(angle_rad)
            y = center_y + self.radius * math.sin(angle_rad)
            vertices.append((x, y))
        
        # Connect the vertices to form walls
        walls = []
        for i in range(len(vertices)):
            x1, y1 = vertices[i]
            x2, y2 = vertices[(i + 1) % len(vertices)]
            walls.append((x1, y1, x2, y2))
        
        return walls
    
    def update(self):
        self.angle += self.rotation_speed
        if self.angle >= 360:
            self.angle -= 360
        elif self.angle < 0:
            self.angle += 360
    
    def draw(self, screen, center_x, center_y):
        walls = self.get_vertices(center_x, center_y)
        for wall in walls:
            pygame.draw.line(screen, WHITE, (wall[0], wall[1]), (wall[2], wall[3]), WALL_THICKNESS)

def main():
    # Set up display
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Hexagon Ball Bounce Simulation")
    clock = pygame.time.Clock()
    
    # Create hexagons
    hexagons = []
    for i, (size, speed) in enumerate(zip(params['hexagon_sizes'], params['rotation_speeds'])):
        hexagons.append(Hexagon(size, speed, i))
    
    # Create balls in the innermost hexagon
    balls = []
    for color in params['ball_colors']:
        angle = random.uniform(0, 2 * math.pi)
        radius = random.uniform(0, params['hexagon_sizes'][-1] * 0.8)
        x = WIDTH // 2 + radius * math.cos(angle)
        y = HEIGHT // 2 + radius * math.sin(angle)
        balls.append(Ball(x, y, color))
    
    # Main game loop
    running = True
    paused = False
    
    while running:
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    running = False
                elif event.key == K_SPACE:
                    paused = not paused
                elif event.key == K_r:  # Reset simulation
                    balls = []
                    for color in params['ball_colors']:
                        angle = random.uniform(0, 2 * math.pi)
                        radius = random.uniform(0, params['hexagon_sizes'][-1] * 0.8)
                        x = WIDTH // 2 + radius * math.cos(angle)
                        y = HEIGHT // 2 + radius * math.sin(angle)
                        balls.append(Ball(x, y, color))
        
        if not paused:
            # Update hexagons
            for hexagon in hexagons:
                hexagon.update()
            
            # Update balls
            for ball in balls:
                ball.update()
                
                # Check collisions with screen boundaries
                if ball.x - ball.radius < 0:
                    ball.x = ball.radius
                    ball.vx = -ball.vx * 0.8
                elif ball.x + ball.radius > WIDTH:
                    ball.x = WIDTH - ball.radius
                    ball.vx = -ball.vx * 0.8
                
                if ball.y - ball.radius < 0:
                    ball.y = ball.radius
                    ball.vy = -ball.vy * 0.8
                elif ball.y + ball.radius > HEIGHT:
                    ball.y = HEIGHT - ball.radius
                    ball.vy = -ball.vy * 0.8
                
                # Check collisions with hexagon walls
                for hexagon in hexagons:
                    walls = hexagon.get_vertices(WIDTH // 2, HEIGHT // 2)
                    for wall in walls:
                        ball.check_wall_collision(wall)
            
            # Check ball-ball collisions (simplified)
            for i in range(len(balls)):
                for j in range(i + 1, len(balls)):
                    dx = balls[j].x - balls[i].x
                    dy = balls[j].y - balls[i].y
                    distance = math.sqrt(dx * dx + dy * dy)
                    
                    if distance < balls[i].radius + balls[j].radius:
                        # Collision response
                        nx = dx / distance
                        ny = dy / distance
                        
                        # Move balls apart
                        overlap = (balls[i].radius + balls[j].radius - distance) / 2
                        balls[i].x -= overlap * nx
                        balls[i].y -= overlap * ny
                        balls[j].x += overlap * nx
                        balls[j].y += overlap * ny
                        
                        # Calculate relative velocity
                        rvx = balls[j].vx - balls[i].vx
                        rvy = balls[j].vy - balls[i].vy
                        
                        # Calculate impulse
                        impulse = (rvx * nx + rvy * ny) * 2 / (balls[i].mass + balls[j].mass)
                        
                        # Apply impulse
                        balls[i].vx += impulse * balls[j].mass * nx * 0.8
                        balls[i].vy += impulse * balls[j].mass * ny * 0.8
                        balls[j].vx -= impulse * balls[i].mass * nx * 0.8
                        balls[j].vy -= impulse * balls[i].mass * ny * 0.8
        
        # Draw everything
        screen.fill(BLACK)
        
        # Draw hexagons from outermost to innermost
        for hexagon in reversed(hexagons):
            hexagon.draw(screen, WIDTH // 2, HEIGHT // 2)
        
        # Draw balls
        for ball in balls:
            ball.draw(screen)
        
        # Display instructions
        font = pygame.font.SysFont('Arial', 16)
        text = font.render("SPACE: Pause/Resume | R: Reset | ESC: Quit", True, WHITE)
        screen.blit(text, (10, 10))
        
        pygame.display.flip()
        clock.tick(FPS)
    
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()