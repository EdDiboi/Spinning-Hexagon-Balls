import pygame
import sys
import math
import random
from pygame.locals import *

# Initialize pygame
pygame.init()

# Constants
WIDTH, HEIGHT = 1000, 800
FPS = 60
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BALL_COLORS = [
    (255, 0, 0),    # Red
    (0, 255, 0),    # Green
    (0, 0, 255),    # Blue
    (255, 255, 0),  # Yellow
    (255, 0, 255),  # Magenta
]
BALL_RADIUS = 15
GRAVITY = 0.5
FRICTION = 0.99
ELASTICITY = 0.8

# Adjustable parameters (can be modified during runtime)
params = {
    "gravity": GRAVITY,
    "friction": FRICTION,
    "hexagon_sizes": [400, 300, 200, 100],
    "rotation_speeds": [0.5, 1.0, 1.5, 2.0],
    "ball_count": 5,
}


class Ball:
    def __init__(self, x, y, color_idx):
        self.x = x
        self.y = y
        self.vx = random.uniform(-3, 3)
        self.vy = random.uniform(-3, 3)
        self.radius = BALL_RADIUS
        self.color = BALL_COLORS[color_idx % len(BALL_COLORS)]
        self.mass = self.radius ** 2

    def update(self, gravity):
        self.vy += gravity
        self.vx *= params["friction"]
        self.vy *= params["friction"]
        self.x += self.vx
        self.y += self.vy

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), 
                          self.radius)


class Hexagon:
    def __init__(self, x, y, size, rotation_speed, missing_wall=-1):
        self.x = x
        self.y = y
        self.size = size
        self.angle = 0
        self.rotation_speed = rotation_speed
        self.missing_wall = missing_wall if missing_wall != -1 else random.randint(0, 5)
        self.walls = self.calculate_walls()

    def calculate_walls(self):
        walls = []
        for i in range(6):
            if i == self.missing_wall:
                continue
            angle_rad = math.radians(self.angle + i * 60)
            x1 = self.x + self.size * math.cos(angle_rad)
            y1 = self.y + self.size * math.sin(angle_rad)
            angle_rad = math.radians(self.angle + (i + 1) * 60)
            x2 = self.x + self.size * math.cos(angle_rad)
            y2 = self.y + self.size * math.sin(angle_rad)
            walls.append((x1, y1, x2, y2))
        return walls

    def update(self):
        self.angle += self.rotation_speed
        if self.angle >= 360:
            self.angle -= 360
        self.walls = self.calculate_walls()

    def draw(self, screen):
        for wall in self.walls:
            pygame.draw.line(screen, WHITE, (wall[0], wall[1]), 
                           (wall[2], wall[3]), 2)


def point_to_line_distance(px, py, x1, y1, x2, y2):
    # Calculate distance from point (px, py) to line segment (x1,y1)-(x2,y2)
    line_length = math.hypot(x2 - x1, y2 - y1)
    if line_length == 0:
        return math.hypot(px - x1, py - y1)
    
    t = max(0, min(1, ((px - x1) * (x2 - x1) + (py - y1) * (y2 - y1)) / 
                  (line_length ** 2)))
    proj_x = x1 + t * (x2 - x1)
    proj_y = y1 + t * (y2 - y1)
    return math.hypot(px - proj_x, py - proj_y)


def check_collision(ball, hexagons):
    for hexagon in hexagons:
        for wall in hexagon.walls:
            x1, y1, x2, y2 = wall
            dist = point_to_line_distance(ball.x, ball.y, x1, y1, x2, y2)
            
            if dist < ball.radius:
                # Calculate normal vector
                nx = (y2 - y1) / math.hypot(x2 - x1, y2 - y1)
                ny = -(x2 - x1) / math.hypot(x2 - x1, y2 - y1)
                
                # Calculate relative velocity
                rvx = ball.vx
                rvy = ball.vy
                
                # Calculate velocity along normal
                vel_along_normal = rvx * nx + rvy * ny
                
                # Do not resolve if velocities are separating
                if vel_along_normal > 0:
                    continue
                
                # Calculate impulse scalar
                j = -(1 + ELASTICITY) * vel_along_normal
                
                # Apply impulse
                ball.vx += j * nx
                ball.vy += j * ny
                
                # Move ball out of collision
                overlap = ball.radius - dist
                ball.x += overlap * nx
                ball.y += overlap * ny


def main():
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Hexagon Ball Physics")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont('Arial', 18)

    # Create hexagons
    hexagons = []
    for i, size in enumerate(params["hexagon_sizes"]):
        missing_wall = random.randint(0, 5) if i < len(params["hexagon_sizes"]) - 1 else -1
        hexagon = Hexagon(WIDTH // 2, HEIGHT // 2, size, 
                         params["rotation_speeds"][i], missing_wall)
        hexagons.append(hexagon)

    # Create balls in the innermost hexagon
    balls = []
    for i in range(params["ball_count"]):
        angle = random.uniform(0, 2 * math.pi)
        distance = random.uniform(0, params["hexagon_sizes"][-1] * 0.8)
        x = WIDTH // 2 + distance * math.cos(angle)
        y = HEIGHT // 2 + distance * math.sin(angle)
        balls.append(Ball(x, y, i))

    # Main game loop
    running = True
    paused = False
    show_help = False

    while running:
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    running = False
                elif event.key == K_SPACE:
                    paused = not paused
                elif event.key == K_h:
                    show_help = not show_help
                elif event.key == K_g:
                    params["gravity"] = 0 if params["gravity"] else GRAVITY
                elif event.key == K_UP:
                    params["gravity"] += 0.1
                elif event.key == K_DOWN:
                    params["gravity"] -= 0.1
                elif event.key == K_LEFT:
                    params["friction"] = max(0.9, params["friction"] - 0.01)
                elif event.key == K_RIGHT:
                    params["friction"] = min(0.999, params["friction"] + 0.01)
                elif event.key == K_r:
                    # Reset simulation
                    balls = []
                    for i in range(params["ball_count"]):
                        angle = random.uniform(0, 2 * math.pi)
                        distance = random.uniform(0, params["hexagon_sizes"][-1] * 0.8)
                        x = WIDTH // 2 + distance * math.cos(angle)
                        y = HEIGHT // 2 + distance * math.sin(angle)
                        balls.append(Ball(x, y, i))

        if not paused:
            # Update hexagons
            for hexagon in hexagons:
                hexagon.update()

            # Update balls
            for ball in balls:
                ball.update(params["gravity"])
                check_collision(ball, hexagons)

                # Boundary checks
                if ball.x < ball.radius:
                    ball.x = ball.radius
                    ball.vx = -ball.vx * ELASTICITY
                elif ball.x > WIDTH - ball.radius:
                    ball.x = WIDTH - ball.radius
                    ball.vx = -ball.vx * ELASTICITY
                if ball.y < ball.radius:
                    ball.y = ball.radius
                    ball.vy = -ball.vy * ELASTICITY
                elif ball.y > HEIGHT - ball.radius:
                    ball.y = HEIGHT - ball.radius
                    ball.vy = -ball.vy * ELASTICITY

        # Draw everything
        screen.fill(BLACK)

        for hexagon in hexagons:
            hexagon.draw(screen)

        for ball in balls:
            ball.draw(screen)

        # Display parameters
        param_text = [
            f"Gravity: {params['gravity']:.1f} (UP/DOWN to adjust, G to toggle)",
            f"Friction: {params['friction']:.3f} (LEFT/RIGHT to adjust)",
            f"Ball Count: {params['ball_count']}",
            "SPACE: Pause/Resume  R: Reset  H: Toggle Help  ESC: Quit"
        ]

        for i, text in enumerate(param_text):
            text_surface = font.render(text, True, WHITE)
            screen.blit(text_surface, (10, 10 + i * 25))

        if show_help:
            help_text = [
                "HELP:",
                "- Balls bounce realistically off hexagon walls",
                "- Each inner hexagon has one missing wall",
                "- Balls can pass through missing walls",
                "- Adjust physics parameters in real-time",
                "- Watch the mesmerizing patterns emerge!"
            ]
            for i, text in enumerate(help_text):
                text_surface = font.render(text, True, WHITE)
                screen.blit(text_surface, (WIDTH - 400, 10 + i * 25))

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()