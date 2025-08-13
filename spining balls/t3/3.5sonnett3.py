import pygame
import math
import random
from typing import List, Tuple

class Ball:
    def __init__(self, x: float, y: float, color: Tuple[int, int, int]):
        self.x = x
        self.y = y
        self.vx = random.uniform(-5, 5)
        self.vy = random.uniform(-5, 5)
        self.radius = 10
        self.color = color
        self.mass = 1

class Hexagon:
    def __init__(self, size: float, missing_wall: int):
        self.size = size
        self.angle = 0
        self.rotation_speed = random.uniform(0.5, 2)
        self.missing_wall = missing_wall
        
    def get_vertices(self) -> List[Tuple[float, float]]:
        vertices = []
        for i in range(6):
            angle = math.radians(self.angle + i * 60)
            x = WIDTH/2 + self.size * math.cos(angle)
            y = HEIGHT/2 + self.size * math.sin(angle)
            vertices.append((x, y))
        return vertices

def check_collision(ball: Ball, vertices: List[Tuple[float, float]]) -> bool:
    for i in range(len(vertices)):
        j = (i + 1) % len(vertices)
        wall_x1, wall_y1 = vertices[i]
        wall_x2, wall_y2 = vertices[j]
        
        wall_vec = (wall_x2 - wall_x1, wall_y2 - wall_y1)
        ball_vec = (ball.x - wall_x1, ball.y - wall_y1)
        
        wall_len = math.sqrt(wall_vec[0]**2 + wall_vec[1]**2)
        proj = (ball_vec[0]*wall_vec[0] + ball_vec[1]*wall_vec[1]) / wall_len
        
        if 0 <= proj <= wall_len:
            normal = (-wall_vec[1]/wall_len, wall_vec[0]/wall_len)
            dist = abs(ball_vec[0]*normal[0] + ball_vec[1]*normal[1])
            
            if dist < ball.radius:
                ball.vx = ball.vx - 2*(ball.vx*normal[0] + ball.vy*normal[1])*normal[0]
                ball.vy = ball.vy - 2*(ball.vx*normal[0] + ball.vy*normal[1])*normal[1]
                ball.vx *= 0.95  # friction
                ball.vy *= 0.95
                return True
    return False

# Initialize Pygame
pygame.init()
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

# Create hexagons and balls
HEXAGON_COUNT = 3
hexagons = []
for i in range(HEXAGON_COUNT):
    missing_wall = random.randint(0, 5) if i < HEXAGON_COUNT-1 else -1
    hexagons.append(Hexagon(100 + i*50, missing_wall))

balls = []
colors = [(255,0,0), (0,255,0), (0,0,255), (255,255,0), (255,0,255)]
for color in colors:
    balls.append(Ball(WIDTH/2, HEIGHT/2, color))

# Main game loop
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    screen.fill((0, 0, 0))
    
    # Update ball positions
    for ball in balls:
        ball.vy += 0.2  # gravity
        ball.x += ball.vx
        ball.y += ball.vy
        
        # Check collisions with hexagons
        for hexagon in hexagons:
            vertices = hexagon.get_vertices()
            if hexagon.missing_wall >= 0:
                vertices.pop(hexagon.missing_wall)
            check_collision(ball, vertices)
    
    # Draw hexagons
    for hexagon in hexagons:
        vertices = hexagon.get_vertices()
        if hexagon.missing_wall >= 0:
            vertices.pop(hexagon.missing_wall)
        pygame.draw.lines(screen, (255, 255, 255), True, vertices, 2)
        hexagon.angle += hexagon.rotation_speed
    
    # Draw balls
    for ball in balls:
        pygame.draw.circle(screen, ball.color, (int(ball.x), int(ball.y)), 
                         ball.radius)
    
    pygame.display.flip()
    clock.tick(60)

pygame.quit()