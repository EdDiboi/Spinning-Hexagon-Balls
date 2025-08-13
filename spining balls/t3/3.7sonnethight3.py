import pygame
import sys
import math
import random
import colorsys

# Initialize pygame
pygame.init()

# Adjustable parameters
WIDTH, HEIGHT = 800, 800
BACKGROUND_COLOR = (10, 10, 30)
NUM_HEXAGONS = 4
NUM_BALLS = 5
GRAVITY = 0.2
FRICTION = 0.995
WALL_ELASTICITY = 0.8
BALL_ELASTICITY = 0.95
MAX_BALL_SPEED = 15
HEXAGON_ROTATION_SPEEDS = [0.2, 0.5, 0.8, 1.1]  # Degrees per frame
HEXAGON_SIZES = [80, 160, 240, 320]  # Radii of hexagons
BALL_RADIUS = 15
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

# Generate hexagon colors with gradient effect
def generate_hexagon_colors(num_hexagons):
    colors = []
    for i in range(num_hexagons):
        h = i / num_hexagons
        s = 0.7
        v = 0.9
        r, g, b = colorsys.hsv_to_rgb(h, s, v)
        colors.append((int(r * 255), int(g * 255), int(b * 255)))
    return colors

HEXAGON_COLORS = generate_hexagon_colors(NUM_HEXAGONS)

class Ball:
    def __init__(self, x, y, radius, color):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        self.vx = random.uniform(-2, 2)
        self.vy = random.uniform(-2, 2)
        self.mass = radius ** 2  # Mass proportional to area
        self.collision_time = 0  # For collision effect
        
    def update(self):
        # Apply gravity
        self.vy += GRAVITY
        
        # Apply friction
        self.vx *= FRICTION
        self.vy *= FRICTION
        
        # Limit maximum speed
        speed = math.sqrt(self.vx**2 + self.vy**2)
        if speed > MAX_BALL_SPEED:
            self.vx = (self.vx / speed) * MAX_BALL_SPEED
            self.vy = (self.vy / speed) * MAX_BALL_SPEED
        
        # Update position
        self.x += self.vx
        self.y += self.vy
        
        # Decrease collision time effect
        if self.collision_time > 0:
            self.collision_time -= 1
        
        # Keep ball within screen bounds
        if self.x < self.radius:
            self.x = self.radius
            self.vx = abs(self.vx) * WALL_ELASTICITY
        elif self.x > WIDTH - self.radius:
            self.x = WIDTH - self.radius
            self.vx = -abs(self.vx) * WALL_ELASTICITY
        
        if self.y < self.radius:
            self.y = self.radius
            self.vy = abs(self.vy) * WALL_ELASTICITY
        elif self.y > HEIGHT - self.radius:
            self.y = HEIGHT - self.radius
            self.vy = -abs(self.vy) * WALL_ELASTICITY
        
    def draw(self, screen):
        # Draw glow effect if ball recently collided
        if self.collision_time > 0:
            glow_radius = self.radius + 5
            glow_color = (min(self.color[0] + 50, 255), 
                         min(self.color[1] + 50, 255), 
                         min(self.color[2] + 50, 255))
            pygame.draw.circle(screen, glow_color, (int(self.x), int(self.y)), glow_radius)
        
        # Draw ball
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)
        
        # Draw a small circle inside to show rotation
        inner_x = self.x + self.radius * 0.5 * math.cos(pygame.time.get_ticks() * 0.01)
        inner_y = self.y + self.radius * 0.5 * math.sin(pygame.time.get_ticks() * 0.01)
        pygame.draw.circle(screen, (255, 255, 255), (int(inner_x), int(inner_y)), self.radius // 4)

class Hexagon:
    def __init__(self, center_x, center_y, size, rotation_speed, color, missing_wall=None):
        self.center_x = center_x
        self.center_y = center_y
        self.size = size
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.color = color
        self.missing_wall = missing_wall  # Index of the missing wall (0-5)
        
    def get_points(self):
        points = []
        for i in range(6):
            angle_rad = math.radians(self.angle + i * 60)
            x = self.center_x + self.size * math.cos(angle_rad)
            y = self.center_y + self.size * math.sin(angle_rad)
            points.append((x, y))
        return points
    
    def get_walls(self):
        points = self.get_points()
        walls = []
        for i in range(6):
            if i != self.missing_wall:
                walls.append((points[i], points[(i+1) % 6], i))  # Include wall index
        return walls
    
    def update(self):
        self.angle += self.rotation_speed
        
    def draw(self, screen):
        walls = self.get_walls()
        
        # Draw lines with a subtle glow effect
        glow_color = (min(self.color[0] + 30, 255), 
                     min(self.color[1] + 30, 255), 
                     min(self.color[2] + 30, 255))
        
        for wall in walls:
            # Draw glow
            pygame.draw.line(screen, glow_color, wall[0], wall[1], 4)
            # Draw main line
            pygame.draw.line(screen, self.color, wall[0], wall[1], 2)

def check_ball_wall_collision(ball, wall, hexagon):
    # Wall is defined by two points (x1, y1) and (x2, y2) and an index
    x1, y1 = wall[0]
    x2, y2 = wall[1]
    
    # Calculate vector from wall start to end
    wall_vec_x = x2 - x1
    wall_vec_y = y2 - y1
    wall_length = math.sqrt(wall_vec_x**2 + wall_vec_y**2)
    
    # Normalize wall vector
    wall_norm_x = wall_vec_x / wall_length
    wall_norm_y = wall_vec_y / wall_length
    
    # Calculate perpendicular vector (normal to the wall)
    normal_x = -wall_norm_y
    normal_y = wall_norm_x
    
    # Vector from wall start to ball
    to_ball_x = ball.x - x1
    to_ball_y = ball.y - y1
    
    # Project to_ball vector onto the wall vector to find closest point
    proj_length = to_ball_x * wall_norm_x + to_ball_y * wall_norm_y
    
    # Calculate the closest point on the wall
    if proj_length < 0:
        closest_x, closest_y = x1, y1
    elif proj_length > wall_length:
        closest_x, closest_y = x2, y2
    else:
        closest_x = x1 + proj_length * wall_norm_x
        closest_y = y1 + proj_length * wall_norm_y
    
    # Calculate distance from the ball to the closest point
    dist_x = ball.x - closest_x
    dist_y = ball.y - closest_y
    distance = math.sqrt(dist_x**2 + dist_y**2)
    
    # Check if ball is colliding with the wall
    if distance < ball.radius:
        # Set collision effect
        ball.collision_time = 10
        
        # Calculate penetration depth
        penetration = ball.radius - distance
        
        # Move ball away from the wall
        if distance > 0:
            ball.x += penetration * dist_x / distance
            ball.y += penetration * dist_y / distance
        else:
            # If ball is exactly on the wall, move it in the normal direction
            ball.x += penetration * normal_x
            ball.y += penetration * normal_y
        
        # Calculate the wall's angular velocity in radians per frame
        angular_velocity = math.radians(hexagon.rotation_speed)
        
        # Calculate the collision point's distance from the hexagon center
        collision_x = closest_x
        collision_y = closest_y
        
        # Calculate the wall's tangential velocity at the collision point
        radius_x = collision_x - hexagon.center_x
        radius_y = collision_y - hexagon.center_y
        radius_length = math.sqrt(radius_x**2 + radius_y**2)
        
        if radius_length > 0:
            # Calculate the tangential direction
            tangent_x = -radius_y / radius_length
            tangent_y = radius_x / radius_length
            
            # Calculate the wall's velocity at the collision point
            wall_velocity_magnitude = angular_velocity * radius_length
            wall_velocity_x = tangent_x * wall_velocity_magnitude
            wall_velocity_y = tangent_y * wall_velocity_magnitude
            
            # Calculate relative velocity between ball and wall
            rel_vel_x = ball.vx - wall_velocity_x
            rel_vel_y = ball.vy - wall_velocity_y
            
            # Calculate velocity component along the normal
            rel_vel_normal = rel_vel_x * normal_x + rel_vel_y * normal_y
            
            # Only bounce if the ball is moving toward the wall
            if rel_vel_normal < 0:
                # Apply bounce with elasticity
                impulse = -(1 + WALL_ELASTICITY) * rel_vel_normal
                ball.vx += impulse * normal_x
                ball.vy += impulse * normal_y
                
                # Transfer some of the wall's momentum to the ball
                ball.vx += wall_velocity_x * 0.3
                ball.vy += wall_velocity_y * 0.3
            
        return True
    return False

def check_ball_ball_collision(ball1, ball2):
    # Calculate distance between ball centers
    dx = ball2.x - ball1.x
    dy = ball2.y - ball1.y
    distance = math.sqrt(dx*dx + dy*dy)
    
    # Check for collision
    if distance < ball1.radius + ball2.radius:
        # Set collision effect
        ball1.collision_time = 10
        ball2.collision_time = 10
        
        # Calculate penetration depth
        penetration = ball1.radius + ball2.radius - distance
        
        # Move balls away from each other
        if distance > 0:
            # Normal vector from ball1 to ball2
            nx = dx / distance
            ny = dy / distance
            
            # Move balls away from each other based on their masses
            total_mass = ball1.mass + ball2.mass
            ball1.x -= penetration * nx * ball2.mass / total_mass
            ball1.y -= penetration * ny * ball2.mass / total_mass
            ball2.x += penetration * nx * ball1.mass / total_mass
            ball2.y += penetration * ny * ball1.mass / total_mass
            
            # Calculate relative velocity
            rel_vel_x = ball2.vx - ball1.vx
            rel_vel_y = ball2.vy - ball1.vy
            
            # Calculate relative velocity along the normal
            rel_vel_normal = rel_vel_x * nx + rel_vel_y * ny
            
            # Only bounce if the balls are moving toward each other
            if rel_vel_normal < 0:
                # Calculate impulse
                impulse = -(1 + BALL_ELASTICITY) * rel_vel_normal
                impulse /= 1/ball1.mass + 1/ball2.mass
                
                # Apply impulse
                ball1.vx -= impulse * nx / ball1.mass
                ball1.vy -= impulse * ny / ball1.mass
                ball2.vx += impulse * nx / ball2.mass
                ball2.vy += impulse * ny / ball2.mass
                
            return True
    return False

def is_point_in_hexagon(x, y, hexagon):
    # Check if a point is inside a hexagon
    dx = x - hexagon.center_x
    dy = y - hexagon.center_y
    distance = math.sqrt(dx*dx + dy*dy)
    return distance <= hexagon.size * 0.95  # Slightly smaller to avoid edge cases

# Create hexagons
hexagons = []
center_x, center_y = WIDTH // 2, HEIGHT // 2
for i in range(NUM_HEXAGONS):
    missing_wall = random.randint(0, 5) if i < NUM_HEXAGONS - 1 else None
    hexagons.append(Hexagon(center_x, center_y, HEXAGON_SIZES[i], 
                           HEXAGON_ROTATION_SPEEDS[i], HEXAGON_COLORS[i], missing_wall))

# Create balls (starting in the innermost hexagon)
balls = []
for i in range(NUM_BALLS):
    while True:
        angle = random.uniform(0, 2 * math.pi)
        distance = random.uniform(0, HEXAGON_SIZES[0] * 0.7)
        x = center_x + distance * math.cos(angle)
        y = center_y + distance * math.sin(angle)
        
        if is_point_in_hexagon(x, y, hexagons[0]):
            balls.append(Ball(x, y, BALL_RADIUS, BALL_COLORS[i % len(BALL_COLORS)]))
            break

# Main game loop
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key == pygame.K_SPACE:
                # Reset ball positions on space
                balls.clear()
                for i in range(NUM_BALLS):
                    while True:
                        angle = random.uniform(0, 2 * math.pi)
                        distance = random.uniform(0, HEXAGON_SIZES[0] * 0.7)
                        x = center_x + distance * math.cos(angle)
                        y = center_y + distance * math.sin(angle)
                        
                        if is_point_in_hexagon(x, y, hexagons[0]):
                            balls.append(Ball(x, y, BALL_RADIUS, BALL_COLORS[i % len(BALL_COLORS)]))
                            break
            elif event.key == pygame.K_g:
                # Toggle gravity
                GRAVITY = 0 if GRAVITY else 0.2
    
    # Clear the screen
    screen.fill(BACKGROUND_COLOR)
    
    # Update hexagons
    for hexagon in hexagons:
        hexagon.update()
    
    # Draw hexagons from outermost to innermost
    for hexagon in reversed(hexagons):
        hexagon.draw(screen)
    
    # Update balls
    for ball in balls:
        ball.update()
        
        # Check for collisions with all walls of all hexagons
        for hexagon in hexagons:
            for wall in hexagon.get_walls():
                check_ball_wall_collision(ball, wall, hexagon)
        
        # Check for ball-to-ball collisions
        for other_ball in balls:
            if ball != other_ball:
                check_ball_ball_collision(ball, other_ball)
    
    # Draw balls
    for ball in balls:
        ball.draw(screen)
    
    # Display information
    font = pygame.font.SysFont('Arial', 18)
    gravity_status = "ON" if GRAVITY else "OFF"
    info_text = f"FPS: {int(clock.get_fps())} | Gravity: {gravity_status} | SPACE: reset | G: toggle gravity | ESC: quit"
    text_surface = font.render(info_text, True, (200, 200, 200))
    screen.blit(text_surface, (10, HEIGHT - 30))
    
    # Update the display
    pygame.display.flip()
    
    # Control the frame rate
    clock.tick(60)

pygame.quit()
sys.exit()