import pygame
import sys
import math
import random
from pygame.locals import *

# Initialize pygame
pygame.init()

# Constants
WIDTH, HEIGHT = 1000, 800
BACKGROUND = (10, 10, 20)
FPS = 60
GRAVITY = 0.5
FRICTION = 0.99
ELASTICITY = 0.8
NUM_BALLS = 5
BALL_RADIUS = 15
HEXAGON_SIDES = 6
HEXAGON_ROTATION_SPEEDS = [0.002, 0.003, 0.004, 0.005, 0.006]
HEXAGON_SIZES = [100, 180, 260, 340, 420]
HEXAGON_COLORS = [
    (100, 200, 255), 
    (100, 255, 200), 
    (255, 200, 100), 
    (255, 100, 200), 
    (200, 100, 255)
]
BALL_COLORS = [
    (255, 50, 50),    # Red
    (50, 255, 50),    # Green
    (50, 50, 255),    # Blue
    (255, 255, 50),   # Yellow
    (255, 50, 255)    # Magenta
]

class Ball:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.radius = BALL_RADIUS
        self.color = color
        self.vx = random.uniform(-2, 2)
        self.vy = random.uniform(-2, 2)
        self.mass = self.radius ** 2
        self.trail = []
        self.max_trail = 20

    def update(self, gravity, friction):
        # Apply gravity
        self.vy += gravity
        
        # Apply friction
        self.vx *= friction
        self.vy *= friction
        
        # Update position
        self.x += self.vx
        self.y += self.vy
        
        # Add current position to trail
        self.trail.append((self.x, self.y))
        if len(self.trail) > self.max_trail:
            self.trail.pop(0)

    def draw(self, screen):
        # Draw trail
        for i, (trail_x, trail_y) in enumerate(self.trail):
            alpha = int(255 * i / len(self.trail))
            radius = int(self.radius * i / len(self.trail))
            trail_surface = pygame.Surface((radius*2, radius*2), pygame.SRCALPHA)
            pygame.draw.circle(trail_surface, (*self.color, alpha), (radius, radius), radius)
            screen.blit(trail_surface, (trail_x - radius, trail_y - radius))
        
        # Draw ball
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(screen, (255, 255, 255), (int(self.x), int(self.y)), self.radius, 1)

class Hexagon:
    def __init__(self, center_x, center_y, size, color, rotation_speed):
        self.center_x = center_x
        self.center_y = center_y
        self.size = size
        self.color = color
        self.rotation_speed = rotation_speed
        self.rotation = 0
        self.missing_wall = random.randint(0, HEXAGON_SIDES - 1)
        self.walls = []
        self.update_walls()

    def update_walls(self):
        self.rotation += self.rotation_speed
        self.walls = []
        
        for i in range(HEXAGON_SIDES):
            angle = self.rotation + i * (2 * math.pi / HEXAGON_SIDES)
            x1 = self.center_x + self.size * math.cos(angle)
            y1 = self.center_y + self.size * math.sin(angle)
            
            angle = self.rotation + (i + 1) % HEXAGON_SIDES * (2 * math.pi / HEXAGON_SIDES)
            x2 = self.center_x + self.size * math.cos(angle)
            y2 = self.center_y + self.size * math.sin(angle)
            
            self.walls.append(((x1, y1), (x2, y2)))

    def draw(self, screen):
        # Draw the hexagon with one wall missing
        for i, wall in enumerate(self.walls):
            if i != self.missing_wall:
                pygame.draw.line(screen, self.color, wall[0], wall[1], 3)

class PhysicsEngine:
    @staticmethod
    def distance_point_to_line(px, py, x1, y1, x2, y2):
        # Calculate distance from point to line segment
        line_vec = (x2 - x1, y2 - y1)
        point_vec = (px - x1, py - y1)
        line_len = math.sqrt(line_vec[0]**2 + line_vec[1]**2)
        
        if line_len == 0:
            return math.sqrt(point_vec[0]**2 + point_vec[1]**2)
        
        line_unit_vec = (line_vec[0]/line_len, line_vec[1]/line_len)
        point_vec_scaled = (point_vec[0]*(1.0/line_len), point_vec[1]*(1.0/line_len))
        
        t = max(0, min(1, point_vec[0]*line_unit_vec[0] + point_vec[1]*line_unit_vec[1]))
        
        nearest = (x1 + t * line_vec[0], y1 + t * line_vec[1])
        dx = px - nearest[0]
        dy = py - nearest[1]
        
        return math.sqrt(dx*dx + dy*dy), nearest

    @staticmethod
    def ball_wall_collision(ball, walls, elasticity):
        for wall in walls:
            (x1, y1), (x2, y2) = wall
            dist, nearest = PhysicsEngine.distance_point_to_line(ball.x, ball.y, x1, y1, x2, y2)
            
            if dist < ball.radius:
                # Calculate normal vector
                nx = (ball.x - nearest[0]) / dist
                ny = (ball.y - nearest[1]) / dist
                
                # Calculate dot product of velocity and normal
                dot_product = ball.vx * nx + ball.vy * ny
                
                # Only bounce if ball is moving toward the wall
                if dot_product > 0:
                    continue
                
                # Apply impulse
                ball.vx -= (1 + elasticity) * dot_product * nx
                ball.vy -= (1 + elasticity) * dot_product * ny
                
                # Move ball outside collision
                overlap = ball.radius - dist
                ball.x += nx * overlap
                ball.y += ny * overlap

    @staticmethod
    def ball_ball_collision(ball1, ball2, elasticity):
        dx = ball2.x - ball1.x
        dy = ball2.y - ball1.y
        distance = math.sqrt(dx*dx + dy*dy)
        
        if distance < ball1.radius + ball2.radius:
            # Normalize direction vector
            if distance == 0:
                nx, ny = 1, 0
            else:
                nx, ny = dx/distance, dy/distance
            
            # Calculate relative velocity
            dvx = ball2.vx - ball1.vx
            dvy = ball2.vy - ball1.vy
            dot_product = dvx * nx + dvy * ny
            
            # Only collide if balls are moving toward each other
            if dot_product > 0:
                return
                
            # Calculate impulse
            impulse = (1 + elasticity) * dot_product / (1/ball1.mass + 1/ball2.mass)
            
            # Apply impulse
            ball1.vx += impulse / ball1.mass * nx
            ball1.vy += impulse / ball1.mass * ny
            ball2.vx -= impulse / ball2.mass * nx
            ball2.vy -= impulse / ball2.mass * ny
            
            # Move balls apart to prevent overlap
            overlap = ball1.radius + ball2.radius - distance
            ball1.x -= nx * overlap * 0.5
            ball1.y -= ny * overlap * 0.5
            ball2.x += nx * overlap * 0.5
            ball2.y += ny * overlap * 0.5

class Simulation:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Dynamic Hexagon Ball Simulation")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont(None, 24)
        
        self.gravity = GRAVITY
        self.friction = FRICTION
        self.elasticity = ELASTICITY
        self.rotation_speeds = HEXAGON_ROTATION_SPEEDS.copy()
        self.hexagon_sizes = HEXAGON_SIZES.copy()
        
        self.create_objects()
        self.create_ui()
        
    def create_objects(self):
        # Create hexagons
        self.hexagons = []
        for i, size in enumerate(self.hexagon_sizes):
            hexagon = Hexagon(WIDTH//2, HEIGHT//2, size, HEXAGON_COLORS[i], self.rotation_speeds[i])
            self.hexagons.append(hexagon)
        
        # Create balls inside innermost hexagon
        self.balls = []
        for i in range(NUM_BALLS):
            angle = i * (2 * math.pi / NUM_BALLS)
            distance = self.hexagon_sizes[0] * 0.3
            x = WIDTH//2 + distance * math.cos(angle)
            y = HEIGHT//2 + distance * math.sin(angle)
            self.balls.append(Ball(x, y, BALL_COLORS[i]))
    
    def create_ui(self):
        # Create UI elements
        self.ui_elements = []
        
        # Gravity slider
        self.ui_elements.append({
            'label': 'Gravity',
            'value': self.gravity,
            'min': 0.0,
            'max': 2.0,
            'rect': pygame.Rect(20, 20, 150, 20),
            'active': False
        })
        
        # Friction slider
        self.ui_elements.append({
            'label': 'Friction',
            'value': self.friction,
            'min': 0.9,
            'max': 1.0,
            'rect': pygame.Rect(20, 60, 150, 20),
            'active': False
        })
        
        # Elasticity slider
        self.ui_elements.append({
            'label': 'Elasticity',
            'value': self.elasticity,
            'min': 0.1,
            'max': 1.0,
            'rect': pygame.Rect(20, 100, 150, 20),
            'active': False
        })
        
        # Rotation speed sliders
        for i in range(5):
            self.ui_elements.append({
                'label': f'Rot Speed {i+1}',
                'value': self.rotation_speeds[i],
                'min': -0.01,
                'max': 0.01,
                'rect': pygame.Rect(20, 140 + i*40, 150, 20),
                'active': False
            })
        
        # Hexagon size sliders
        for i in range(5):
            self.ui_elements.append({
                'label': f'Size {i+1}',
                'value': self.hexagon_sizes[i],
                'min': 50,
                'max': 500,
                'rect': pygame.Rect(20, 340 + i*40, 150, 20),
                'active': False
            })
    
    def handle_ui_events(self, event):
        for element in self.ui_elements:
            if event.type == MOUSEBUTTONDOWN:
                if element['rect'].collidepoint(event.pos):
                    element['active'] = True
            
            elif event.type == MOUSEBUTTONUP:
                element['active'] = False
            
            elif event.type == MOUSEMOTION and element['active']:
                # Update slider value
                rel_x = max(0, min(event.pos[0] - element['rect'].x, element['rect'].width))
                normalized = rel_x / element['rect'].width
                element['value'] = element['min'] + normalized * (element['max'] - element['min'])
                
                # Update simulation parameters
                if element['label'] == 'Gravity':
                    self.gravity = element['value']
                elif element['label'] == 'Friction':
                    self.friction = element['value']
                elif element['label'] == 'Elasticity':
                    self.elasticity = element['value']
                elif 'Rot Speed' in element['label']:
                    index = int(element['label'][-1]) - 1
                    self.rotation_speeds[index] = element['value']
                    self.hexagons[index].rotation_speed = element['value']
                elif 'Size' in element['label']:
                    index = int(element['label'][-1]) - 1
                    self.hexagon_sizes[index] = element['value']
                    self.hexagons[index].size = element['value']
    
    def update(self):
        # Update hexagon walls
        for hexagon in self.hexagons:
            hexagon.update_walls()
        
        # Update balls
        for ball in self.balls:
            ball.update(self.gravity, self.friction)
            
            # Check collisions with walls
            all_walls = []
            for hexagon in self.hexagons:
                all_walls.extend(hexagon.walls)
            
            PhysicsEngine.ball_wall_collision(ball, all_walls, self.elasticity)
        
        # Check ball-ball collisions
        for i in range(len(self.balls)):
            for j in range(i+1, len(self.balls)):
                PhysicsEngine.ball_ball_collision(self.balls[i], self.balls[j], self.elasticity)
    
    def draw_ui(self):
        # Draw UI background
        pygame.draw.rect(self.screen, (30, 30, 40), (10, 10, 180, 540))
        pygame.draw.rect(self.screen, (60, 60, 80), (10, 10, 180, 540), 2)
        
        # Draw sliders
        for element in self.ui_elements:
            # Draw label
            label = self.font.render(element['label'], True, (200, 200, 220))
            self.screen.blit(label, (element['rect'].x, element['rect'].y - 20))
            
            # Draw slider background
            pygame.draw.rect(self.screen, (50, 50, 60), element['rect'])
            
            # Draw slider value
            normalized = (element['value'] - element['min']) / (element['max'] - element['min'])
            pos_x = element['rect'].x + normalized * element['rect'].width
            pygame.draw.line(self.screen, (100, 200, 255), 
                           (element['rect'].x, element['rect'].y + element['rect'].height//2),
                           (element['rect'].x + element['rect'].width, element['rect'].y + element['rect'].height//2), 2)
            pygame.draw.circle(self.screen, (200, 230, 255), (int(pos_x), element['rect'].y + element['rect'].height//2), 8)
            
            # Draw value text
            value_text = self.font.render(f"{element['value']:.3f}", True, (200, 200, 220))
            self.screen.blit(value_text, (element['rect'].x + element['rect'].width + 10, element['rect'].y))
    
    def draw(self):
        self.screen.fill(BACKGROUND)
        
        # Draw hexagons
        for hexagon in self.hexagons:
            hexagon.draw(self.screen)
        
        # Draw balls
        for ball in self.balls:
            ball.draw(self.screen)
        
        # Draw UI
        self.draw_ui()
        
        # Draw instructions
        instructions = [
            "CONTROLS:",
            "Use sliders to adjust parameters",
            "R - Reset simulation",
            "Space - Randomize hexagons",
            "C - Change ball colors"
        ]
        
        for i, text in enumerate(instructions):
            text_surface = self.font.render(text, True, (180, 180, 200))
            self.screen.blit(text_surface, (WIDTH - 220, 20 + i*25))
        
        pygame.display.flip()
    
    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == QUIT:
                    running = False
                
                self.handle_ui_events(event)
                
                if event.type == KEYDOWN:
                    if event.key == K_r:
                        # Reset simulation
                        self.create_objects()
                    elif event.key == K_SPACE:
                        # Randomize hexagon walls
                        for hexagon in self.hexagons[:-1]:  # Skip outermost hexagon
                            hexagon.missing_wall = random.randint(0, HEXAGON_SIDES - 1)
                    elif event.key == K_c:
                        # Change ball colors
                        for ball in self.balls:
                            ball.color = random.choice(BALL_COLORS)
            
            self.update()
            self.draw()
            self.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    sim = Simulation()
    sim.run()