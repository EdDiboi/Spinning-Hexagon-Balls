import pygame
import math
import random
import sys

# Initialize pygame
pygame.init()

# Configuration
WIDTH, HEIGHT = 1000, 800
CENTER = (WIDTH // 2, HEIGHT // 2)
FPS = 60
BACKGROUND = (10, 10, 30)

# Physics parameters (adjustable)
GRAVITY_STRENGTH = 0.5
FRICTION_LEVEL = 0.01
HEX_SIZES = [50, 100, 150, 200, 250]  # Radii for nested hexagons
ROTATION_SPEEDS = [0.3, -0.5, 0.7, -0.9, 0.0]  # Outer hex doesn't rotate

# Ball properties
BALL_COLORS = [
    (255, 50, 50),    # Red
    (50, 200, 50),    # Green
    (50, 150, 255),   # Blue
    (255, 255, 50),   # Yellow
    (200, 50, 200)    # Purple
]
BALL_RADIUS = 12
INITIAL_SPEED_RANGE = 100

class Ball:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.vx = random.uniform(-INITIAL_SPEED_RANGE, INITIAL_SPEED_RANGE)
        self.vy = random.uniform(-INITIAL_SPEED_RANGE, INITIAL_SPEED_RANGE)
        self.radius = BALL_RADIUS
        self.color = color
        self.mass = 1.0

    def update(self, gravity, friction, dt):
        # Apply gravity
        self.vy += gravity * self.mass * dt
        
        # Apply friction
        self.vx *= (1 - friction * dt)
        self.vy *= (1 - friction * dt)
        
        # Update position
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(screen, (255, 255, 255), (int(self.x), int(self.y)), 
                          self.radius - 4, 1)

class Hexagon:
    def __init__(self, center, radius, rotation_speed, gap_index=None):
        self.center = center
        self.radius = radius
        self.rotation = 0
        self.rotation_speed = rotation_speed
        self.gap_index = gap_index  # Which wall is missing (0-5)
        self.vertices = []
        self.walls = []
        self.update_vertices()

    def update_vertices(self):
        self.vertices = []
        for i in range(6):
            angle = self.rotation + i * (2 * math.pi / 6)
            x = self.center[0] + self.radius * math.cos(angle)
            y = self.center[1] + self.radius * math.sin(angle)
            self.vertices.append((x, y))
        
        # Create walls (line segments between vertices)
        self.walls = []
        for i in range(6):
            if self.gap_index is not None and i == self.gap_index:
                continue  # Skip the gap wall
            start = self.vertices[i]
            end = self.vertices[(i + 1) % 6]
            self.walls.append((start, end))

    def update(self, dt):
        self.rotation += self.rotation_speed * dt
        self.update_vertices()

    def draw(self, screen):
        for wall in self.walls:
            pygame.draw.line(screen, (200, 200, 220), wall[0], wall[1], 2)
        
        # Highlight vertices
        for vertex in self.vertices:
            pygame.draw.circle(screen, (150, 200, 255), 
                              (int(vertex[0]), int(vertex[1])), 4)

def distance(p1, p2):
    return math.sqrt((p2[0]-p1[0])**2 + (p2[1]-p1[1])**2)

def closest_point_on_segment(seg_start, seg_end, point):
    seg_vec = (seg_end[0] - seg_start[0], seg_end[1] - seg_start[1])
    pt_vec = (point[0] - seg_start[0], point[1] - seg_start[1])
    seg_length_sq = seg_vec[0]**2 + seg_vec[1]**2
    
    if seg_length_sq < 1e-6:
        return seg_start
    
    t = max(0, min(1, (pt_vec[0]*seg_vec[0] + pt_vec[1]*seg_vec[1]) / seg_length_sq))
    return (
        seg_start[0] + t * seg_vec[0],
        seg_start[1] + t * seg_vec[1]
    )

def handle_ball_wall_collision(ball, wall, hex_rotation_speed):
    seg_start, seg_end = wall
    closest = closest_point_on_segment(seg_start, seg_end, (ball.x, ball.y))
    dist = distance((ball.x, ball.y), closest)
    
    if dist > ball.radius:
        return False
    
    # Calculate collision normal
    nx = (ball.x - closest[0]) / dist
    ny = (ball.y - closest[1]) / dist
    
    # Calculate wall tangent
    tx = seg_end[0] - seg_start[0]
    ty = seg_end[1] - seg_start[1]
    length = math.sqrt(tx**2 + ty**2)
    if length > 0:
        tx /= length
        ty /= length
    
    # Calculate angular momentum effect
    center_to_collision = (closest[0] - CENTER[0], closest[1] - CENTER[1])
    tangent_vel = (-center_to_collision[1] * hex_rotation_speed, 
                    center_to_collision[0] * hex_rotation_speed)
    
    # Velocity relative to wall
    rel_vx = ball.vx - tangent_vel[0]
    rel_vy = ball.vy - tangent_vel[1]
    
    # Dot product for normal component
    dot_product = rel_vx * nx + rel_vy * ny
    
    # Apply collision response
    restitution = 0.8  # Energy retention
    ball.vx = rel_vx - (1 + restitution) * dot_product * nx + tangent_vel[0]
    ball.vy = rel_vy - (1 + restitution) * dot_product * ny + tangent_vel[1]
    
    # Position correction
    overlap = ball.radius - dist
    ball.x += nx * overlap * 1.1
    ball.y += ny * overlap * 1.1
    
    return True

def main():
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")
    clock = pygame.time.Clock()
    
    # Create nested hexagons
    hexagons = []
    for i, (radius, speed) in enumerate(zip(HEX_SIZES, ROTATION_SPEEDS)):
        gap = None if i == len(HEX_SIZES) - 1 else random.randint(0, 5)
        hexagons.append(Hexagon(CENTER, radius, speed, gap))
    
    # Create balls in innermost hexagon
    balls = []
    for i in range(5):
        angle = random.uniform(0, 2 * math.pi)
        distance_from_center = random.uniform(0, HEX_SIZES[0] * 0.6)
        x = CENTER[0] + distance_from_center * math.cos(angle)
        y = CENTER[1] + distance_from_center * math.sin(angle)
        balls.append(Ball(x, y, BALL_COLORS[i]))
    
    # Physics parameters
    gravity = GRAVITY_STRENGTH
    friction = FRICTION_LEVEL
    
    # Main loop
    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                # Adjust parameters with arrow keys
                elif event.key == pygame.K_UP:
                    gravity += 0.1
                elif event.key == pygame.K_DOWN:
                    gravity = max(0, gravity - 0.1)
                elif event.key == pygame.K_RIGHT:
                    friction = min(0.1, friction + 0.002)
                elif event.key == pygame.K_LEFT:
                    friction = max(0, friction - 0.002)
        
        # Update hexagons
        for hexagon in hexagons:
            hexagon.update(dt)
        
        # Update balls
        for ball in balls:
            ball.update(gravity, friction, dt)
            
            # Wall collisions for all hexagons
            for hexagon in hexagons:
                for wall in hexagon.walls:
                    handle_ball_wall_collision(ball, wall, hexagon.rotation_speed)
        
        # Render
        screen.fill(BACKGROUND)
        
        # Draw hexagons from largest to smallest
        for hexagon in reversed(hexagons):
            hexagon.draw(screen)
        
        # Draw balls
        for ball in balls:
            ball.draw(screen)
        
        # Display parameters
        font = pygame.font.SysFont(None, 24)
        params = [
            f"Gravity: {gravity:.1f} (UP/DOWN to adjust)",
            f"Friction: {friction:.3f} (LEFT/RIGHT to adjust)",
            "ESC to exit"
        ]
        for i, text in enumerate(params):
            text_surface = font.render(text, True, (200, 200, 255))
            screen.blit(text_surface, (10, 10 + i * 25))
        
        pygame.display.flip()
    
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
