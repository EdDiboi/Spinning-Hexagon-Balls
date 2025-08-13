import pygame
import math
import random

# Constants
WIDTH = 800
HEIGHT = 600
FPS = 60
COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]

# Adjustable parameters
GRAVITY = 0.5
FRICTION = 0.01
ROTATION_SPEEDS = [0.01, 0.02, 0.03, 0.04, 0.05]
HEXAGON_SIZES = [200, 150, 100, 50, 25]

class Ball:
    def __init__(self, x, y, radius, color):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        self.vx = 0
        self.vy = 0

    def update(self):
        self.vy += GRAVITY
        self.x += self.vx
        self.y += self.vy
        self.vx *= 1 - FRICTION
        self.vy *= 1 - FRICTION

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)

class Hexagon:
    def __init__(self, x, y, size, rotation_speed, missing_wall=None):
        self.x = x
        self.y = y
        self.size = size
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.missing_wall = missing_wall

    def update(self):
        self.angle += self.rotation_speed

    def draw(self, screen):
        points = []
        for i in range(6):
            if i != self.missing_wall:
                angle_deg = 60 * i + math.degrees(self.angle)
                angle_rad = math.radians(angle_deg)
                x = self.x + self.size * math.cos(angle_rad)
                y = self.y + self.size * math.sin(angle_rad)
                points.append((int(x), int(y)))
        pygame.draw.polygon(screen, (255, 255, 255), points, 2)

def handle_collision(ball, hexagon):
    # Check collision with walls
    for i in range(6):
        if i != hexagon.missing_wall:
            angle_deg = 60 * i + math.degrees(hexagon.angle)
            angle_rad = math.radians(angle_deg)
            wall_x = hexagon.x + hexagon.size * math.cos(angle_rad)
            wall_y = hexagon.y + hexagon.size * math.sin(angle_rad)
            
            # Check if ball is close to the wall
            dx = ball.x - wall_x
            dy = ball.y - wall_y
            distance = math.sqrt(dx**2 + dy**2)
            if distance <= ball.radius:
                # Reflect the ball's velocity
                normal_x = dx / distance
                normal_y = dy / distance
                dot_product = ball.vx * normal_x + ball.vy * normal_y
                ball.vx -= 2 * dot_product * normal_x
                ball.vy -= 2 * dot_product * normal_y

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    balls = []
    for i in range(5):
        x = WIDTH // 2
        y = HEIGHT // 2
        radius = 10
        color = COLORS[i]
        ball = Ball(x, y, radius, color)
        balls.append(ball)

    hexagons = []
    for i in range(len(HEXAGON_SIZES)):
        x = WIDTH // 2
        y = HEIGHT // 2
        size = HEXAGON_SIZES[i]
        rotation_speed = ROTATION_SPEEDS[i]
        missing_wall = random.randint(0, 5) if i < len(HEXAGON_SIZES) - 1 else None
        hexagon = Hexagon(x, y, size, rotation_speed, missing_wall)
        hexagons.append(hexagon)

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        screen.fill((0, 0, 0))

        for hexagon in hexagons:
            hexagon.update()
            hexagon.draw(screen)

        for ball in balls:
            ball.update()
            ball.draw(screen)
            for hexagon in hexagons:
                handle_collision(ball, hexagon)

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()

if __name__ == "__main__":
    main()
