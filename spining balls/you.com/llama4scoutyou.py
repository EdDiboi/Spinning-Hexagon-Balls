import pygame
import random
import math

# Window dimensions
WIDTH, HEIGHT = 800, 600

# Colors
WHITE = (255, 255, 255)

# Hexagon properties
HEXAGON_COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]
HEXAGON_SIZES = [100, 150, 200, 250, 300]
ROTATION_SPEEDS = [0.01, 0.02, 0.03, 0.04, 0.05]

# Ball properties
BALL_COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]
BALL_RADIUS = 10
GRAVITY = 0.1
FRICTION = 0.99

class Ball:
    def __init__(self, x, y, vx, vy, color):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color

    def update(self):
        self.vy += GRAVITY
        self.x += self.vx
        self.y += self.vy

        self.vx *= FRICTION
        self.vy *= FRICTION

class Hexagon:
    def __init__(self, x, y, size, rotation_speed, color, missing_wall=None):
        self.x = x
        self.y = y
        self.size = size
        self.rotation_speed = rotation_speed
        self.color = color
        self.missing_wall = missing_wall
        self.angle = 0

    def update(self):
        self.angle += self.rotation_speed

    def draw(self, screen):
        points = []
        for i in range(6):
            if i == self.missing_wall:
                continue
            angle = self.angle + i * math.pi / 3
            px = self.x + math.cos(angle) * self.size
            py = self.y + math.sin(angle) * self.size
            points.append((px, py))
        pygame.draw.polygon(screen, self.color, points, 2)

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    balls = []
    for _ in range(5):
        ball = Ball(WIDTH / 2, HEIGHT / 2, random.uniform(-2, 2), random.uniform(-2, 2), random.choice(BALL_COLORS))
        balls.append(ball)

    hexagons = []
    for i in range(5):
        missing_wall = random.randint(0, 5) if i > 0 else None
        hexagon = Hexagon(WIDTH / 2, HEIGHT / 2, HEXAGON_SIZES[i], ROTATION_SPEEDS[i], HEXAGON_COLORS[i], missing_wall)
        hexagons.append(hexagon)

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        screen.fill(WHITE)

        for hexagon in hexagons:
            hexagon.update()
            hexagon.draw(screen)

        for ball in balls:
            ball.update()

            # Collision with hexagons
            for hexagon in hexagons:
                distance = math.hypot(ball.x - hexagon.x, ball.y - hexagon.y)
                if distance < hexagon.size + BALL_RADIUS:
                    # Calculate normal vector
                    normal_x = ball.x - hexagon.x
                    normal_y = ball.y - hexagon.y
                    normal_length = math.hypot(normal_x, normal_y)
                    normal_x /= normal_length
                    normal_y /= normal_length

                    # Calculate tangent vector
                    tangent_x = -normal_y
                    tangent_y = normal_x

                    # Project velocity onto tangent and normal vectors
                    v_normal = ball.vx * normal_x + ball.vy * normal_y
                    v_tangent = ball.vx * tangent_x + ball.vy * tangent_y

                    # Reflect velocity around normal vector
                    v_normal = -v_normal * 0.8  # Dampen velocity

                    # Convert back to Cartesian coordinates
                    ball.vx = v_normal * normal_x + v_tangent * tangent_x
                    ball.vy = v_normal * normal_y + v_tangent * tangent_y

            # Draw ball
            pygame.draw.circle(screen, ball.color, (int(ball.x), int(ball.y)), BALL_RADIUS)

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()
