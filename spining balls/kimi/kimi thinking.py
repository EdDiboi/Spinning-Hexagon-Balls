import pygame
import math
import random

# Initialize Pygame
pygame.init()

# Constants
WIDTH, HEIGHT = 800, 800
FPS = 60
BACKGROUND = (20, 20, 20)
GRAVITY = 0.2
FRICTION = 0.99
BALL_RADIUS = 15
NUM_HEXAGONS = 5
COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]

# Initialize screen
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")
clock = pygame.time.Clock()

# Hexagon properties
hexagons = []
for i in range(NUM_HEXAGONS):
    size = 100 + i * 50
    rotation_speed = 0.5 + i * 0.2
    missing_wall = random.randint(0, 5)
    hexagons.append({
        'size': size,
        'angle': random.uniform(0, 2 * math.pi),
        'speed': rotation_speed,
        'missing_wall': missing_wall
    })

# Ball class
class Ball:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.vx = random.uniform(-3, 3)
        self.vy = random.uniform(-3, 3)
        self.color = color
        self.radius = BALL_RADIUS
        self.angular_momentum = random.uniform(-0.1, 0.1)

    def update(self):
        # Apply gravity
        self.vy += GRAVITY
        
        # Apply friction to linear velocity
        self.vx *= FRICTION
        self.vy *= FRICTION
        
        # Apply angular momentum to position
        self.x += self.angular_momentum * math.cos(math.atan2(self.vy, self.vx))
        self.y += self.angular_momentum * math.sin(math.atan2(self.vy, self.vx))
        
        # Update position
        self.x += self.vx
        self.y += self.vy

    def draw(self):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)

# Initialize balls inside innermost hexagon
balls = []
inner_hex = hexagons[0]
for i in range(5):
    angle = random.uniform(0, 2 * math.pi)
    x = WIDTH//2 + inner_hex['size'] * 0.8 * math.cos(angle)
    y = HEIGHT//2 + inner_hex['size'] * 0.8 * math.sin(angle)
    balls.append(Ball(x, y, COLORS[i]))

# Helper functions
def rotate_point(x, y, center_x, center_y, angle):
    x -= center_x
    y -= center_y
    new_x = x * math.cos(angle) - y * math.sin(angle)
    new_y = x * math.sin(angle) + y * math.cos(angle)
    return new_x + center_x, new_y + center_y

def get_hexagon_vertices(hexagon, center_x, center_y):
    vertices = []
    angle = hexagon['angle'] - math.pi/2
    for i in range(6):
        if i != hexagon['missing_wall']:
            x = center_x + hexagon['size'] * math.cos(angle)
            y = center_y + hexagon['size'] * math.sin(angle)
            vertices.append((x, y))
        angle += math.pi/3
    return vertices

def check_collision(ball, vertices):
    for i in range(len(vertices)-1):
        p1 = vertices[i]
        p2 = vertices[i+1]
        
        # Vector from p1 to p2
        line_vec = (p2[0] - p1[0], p2[1] - p1[1])
        line_length = math.sqrt(line_vec[0]**2 + line_vec[1]**2)
        line_unit_vec = (line_vec[0]/line_length, line_vec[1]/line_length)
        
        # Vector from p1 to ball
        ball_vec = (ball.x - p1[0], ball.y - p1[1])
        
        # Project ball vector onto line vector
        projection = ball_vec[0]*line_unit_vec[0] + ball_vec[1]*line_unit_vec[1]
        
        # Find closest point on line segment
        closest_point = (
            p1[0] + min(max(0, projection), line_length) * line_unit_vec[0],
            p1[1] + min(max(0, projection), line_length) * line_unit_vec[1]
        )
        
        # Calculate distance from ball to closest point
        distance = math.sqrt((ball.x - closest_point[0])**2 + (ball.y - closest_point[1])**2)
        
        if distance < ball.radius:
            # Calculate normal vector
            normal = (closest_point[0] - ball.x, closest_point[1] - ball.y)
            normal_len = math.sqrt(normal[0]**2 + normal[1]**2)
            if normal_len > 0:
                normal = (normal[0]/normal_len, normal[1]/normal_len)
                
                # Reflect velocity
                dot_product = ball.vx * normal[0] + ball.vy * normal[1]
                ball.vx -= 2 * dot_product * normal[0]
                ball.vy -= 2 * dot_product * normal[1]
                
                # Move ball outside of wall
                overlap = ball.radius - distance
                ball.x += overlap * normal[0]
                ball.y += overlap * normal[1]
                
                return True
    return False

# Main loop
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
    
    # Update hexagons
    for hexagon in hexagons:
        hexagon['angle'] += hexagon['speed'] * 0.01
    
    # Update balls
    for ball in balls:
        ball.update()
        
        # Check collisions with all hexagons
        for hexagon in hexagons:
            vertices = get_hexagon_vertices(hexagon, WIDTH//2, HEIGHT//2)
            check_collision(ball, vertices)
    
    # Draw everything
    screen.fill(BACKGROUND)
    
    # Draw hexagons
    for hexagon in hexagons:
        vertices = get_hexagon_vertices(hexagon, WIDTH//2, HEIGHT//2)
        pygame.draw.polygon(screen, (40, 40, 40), vertices, 2)
    
    # Draw balls
    for ball in balls:
        ball.draw()
    
    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()