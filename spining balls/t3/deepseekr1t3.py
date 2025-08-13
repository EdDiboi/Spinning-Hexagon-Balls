import pygame
import math
import random

# Configuration
WIDTH, HEIGHT = 800, 800
FPS = 60
BACKGROUND_COLOR = (0, 0, 0)
BALL_COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]
BALL_RADIUS = 8

# Adjustable parameters (can be modified during runtime)
settings = {
    'gravity': 980,       # pixels/s²
    'friction': 0.02,     # velocity multiplier per frame
    'base_radius': 100,   # outermost hexagon radius
    'rotation_speeds': [0.5, -1.0, 0.8, -1.2, 0.6],  # radians/s for each hexagon
    'num_hexagons': 3,
    'num_balls': 5
}

class Hexagon:
    def __init__(self, radius, rotation_speed, level, center):
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.level = level
        self.center = center
        self.angle = 0
        self.missing_wall = random.randint(0, 5) if level > 0 else None
        self.walls = []
        self.update_walls()

    def update_walls(self):
        self.walls = []
        angle_step = math.pi * 2 / 6
        vertices = []
        
        for i in range(6):
            theta = self.angle + i * angle_step
            x = self.center[0] + self.radius * math.cos(theta)
            y = self.center[1] + self.radius * math.sin(theta)
            vertices.append((x, y))
        
        for i in range(6):
            if i == self.missing_wall:
                continue
            start = vertices[i]
            end = vertices[(i+1)%6]
            self.walls.append((start, end))

    def rotate(self, dt):
        self.angle += self.rotation_speed * dt
        self.update_walls()

class Ball:
    def __init__(self, color, position):
        self.color = color
        self.position = list(position)
        self.velocity = [random.uniform(-100, 100), random.uniform(-100, 100)]
        self.radius = BALL_RADIUS

    def update(self, dt):
        self.velocity[1] += settings['gravity'] * dt
        self.velocity[0] *= (1 - settings['friction'])
        self.velocity[1] *= (1 - settings['friction'])
        self.position[0] += self.velocity[0] * dt
        self.position[1] += self.velocity[1] * dt

def create_hexagons(center):
    hexagons = []
    for i in range(settings['num_hexagons']):
        radius = settings['base_radius'] * (1 - i * 0.25)
        rotation_speed = settings['rotation_speeds'][i % len(settings['rotation_speeds'])]
        hexagons.append(Hexagon(radius, rotation_speed, i, center))
    return hexagons

def handle_collisions(ball, hexagons):
    for hexagon in hexagons:
        for wall in hexagon.walls:
            start, end = wall
            ax, ay = start
            bx, by = end
            px, py = ball.position
            
            # Calculate closest point on wall segment
            abx, aby = bx - ax, by - ay
            apx, apy = px - ax, py - ay
            t = (apx * abx + apy * aby) / (abx**2 + aby**2 + 1e-6)
            t = max(0, min(1, t))
            closest_x = ax + t * abx
            closest_y = ay + t * aby
            
            # Check collision
            dx = px - closest_x
            dy = py - closest_y
            dist_sq = dx**2 + dy**2
            
            if dist_sq < ball.radius**2:
                # Calculate normal vector
                nx, ny = -(by - ay), (bx - ax)
                norm = math.hypot(nx, ny) + 1e-6
                nx /= norm
                ny /= norm
                
                # Calculate wall tangential velocity
                cx, cy = hexagon.center
                dx_wall = closest_x - cx
                dy_wall = closest_y - cy
                ux = -hexagon.rotation_speed * dy_wall
                uy = hexagon.rotation_speed * dx_wall
                
                # Reflect velocity
                v_rel_x = ball.velocity[0] - ux
                v_rel_y = ball.velocity[1] - uy
                dot = v_rel_x * nx + v_rel_y * ny
                v_rel_x -= 2 * dot * nx
                v_rel_y -= 2 * dot * ny
                ball.velocity = [v_rel_x + ux, v_rel_y + uy]
                
                # Reposition ball to avoid overlap
                overlap = ball.radius - math.sqrt(dist_sq)
                ball.position[0] += nx * overlap
                ball.position[1] += ny * overlap

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    center = (WIDTH//2, HEIGHT//2)
    
    hexagons = create_hexagons(center)
    balls = [Ball(BALL_COLORS[i], center) for i in range(settings['num_balls'])]
    
    running = True
    while running:
        dt = clock.tick(FPS) / 1000
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        
        # Update hexagons
        for hexagon in hexagons:
            hexagon.rotate(dt)
        
        # Update balls
        for ball in balls:
            ball.update(dt)
            handle_collisions(ball, hexagons)
        
        # Draw
        screen.fill(BACKGROUND_COLOR)
        
        # Draw hexagons
        for hexagon in hexagons:
            for wall in hexagon.walls:
                pygame.draw.line(screen, (100, 100, 100), wall[0], wall[1], 2)
        
        # Draw balls
        for ball in balls:
            pygame.draw.circle(screen, ball.color, 
                             [int(ball.position[0]), int(ball.position[1])], 
                             ball.radius)
        
        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()