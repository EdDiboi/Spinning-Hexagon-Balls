import pygame
import sys
import math
import random

# Initialize Pygame
pygame.init()

# Adjustable Parameters
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 800
GRAVITY = 0.2
FRICTION = 0.995
NUM_HEXAGONS = 4
BASE_ROTATION_SPEED = 0.5
HEX_SIZE_MULTIPLIER = 1.8
BALL_RADIUS = 10
FPS = 60

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BALL_COLORS = [
    (255, 0, 0),     # Red
    (0, 255, 0),     # Green
    (0, 0, 255),     # Blue
    (255, 255, 0),   # Yellow
    (255, 0, 255)    # Magenta
]

# Set up the display
screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")
clock = pygame.time.Clock()

class Ball:
    def __init__(self, x, y, color, radius=BALL_RADIUS):
        self.x = x
        self.y = y
        self.color = color
        self.radius = radius
        self.velocity_x = random.uniform(-2, 2)
        self.velocity_y = random.uniform(-2, 2)
        self.angular_velocity = 0
        self.angle = 0  # For visual rotation
        self.mass = radius * radius * math.pi  # Mass proportional to area
    
    def update(self, gravity, friction):
        # Apply gravity
        self.velocity_y += gravity
        
        # Update position
        self.x += self.velocity_x
        self.y += self.velocity_y
        
        # Apply friction
        self.velocity_x *= friction
        self.velocity_y *= friction
        self.angular_velocity *= friction
        
        # Update visual rotation
        self.angle += self.angular_velocity
        if self.angle >= 360:
            self.angle -= 360
    
    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)
        
        # Draw a small line to show rotation
        end_x = self.x + self.radius * 0.8 * math.cos(math.radians(self.angle))
        end_y = self.y + self.radius * 0.8 * math.sin(math.radians(self.angle))
        pygame.draw.line(surface, BLACK, (int(self.x), int(self.y)), (int(end_x), int(end_y)), 2)

class Hexagon:
    def __init__(self, center_x, center_y, size, rotation_speed, missing_wall=None):
        self.center_x = center_x
        self.center_y = center_y
        self.size = size
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.missing_wall = missing_wall  # Index of the missing wall (0-5), None if no missing wall
    
    def get_vertices(self):
        vertices = []
        for i in range(6):
            angle_deg = 60 * i + self.angle
            angle_rad = math.radians(angle_deg)
            x = self.center_x + self.size * math.cos(angle_rad)
            y = self.center_y + self.size * math.sin(angle_rad)
            vertices.append((x, y))
        return vertices
    
    def update(self):
        self.angle += self.rotation_speed
        if self.angle >= 360:
            self.angle -= 360
        elif self.angle < 0:
            self.angle += 360
    
    def draw(self, surface):
        vertices = self.get_vertices()
        
        # Draw walls (skipping the missing one if any)
        for i in range(6):
            if i != self.missing_wall:
                start_point = vertices[i]
                end_point = vertices[(i + 1) % 6]
                pygame.draw.line(surface, WHITE, start_point, end_point, 2)

def create_hexagons(num_hexagons):
    hexagons = []
    base_size = min(WINDOW_WIDTH, WINDOW_HEIGHT) / 10
    
    for i in range(num_hexagons):
        size = base_size * (HEX_SIZE_MULTIPLIER ** i)
        # Different speeds and directions for more interesting patterns
        rotation_speed = BASE_ROTATION_SPEED * ((-1) ** i) * (1.0 - i * 0.15)
        
        # All hexagons except outermost have a missing wall
        missing_wall = None if i == num_hexagons - 1 else random.randint(0, 5)
        
        hexagon = Hexagon(
            WINDOW_WIDTH // 2,
            WINDOW_HEIGHT // 2,
            size,
            rotation_speed,
            missing_wall
        )
        hexagons.append(hexagon)
    
    return hexagons

def create_balls(num_balls, innermost_hex):
    balls = []
    center_x, center_y = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2
    
    for i in range(num_balls):
        # Place balls randomly within the innermost hexagon
        angle = random.uniform(0, 2 * math.pi)
        distance = random.uniform(0, innermost_hex.size * 0.6)  # Staying away from edges
        x = center_x + distance * math.cos(angle)
        y = center_y + distance * math.sin(angle)
        
        ball = Ball(x, y, BALL_COLORS[i % len(BALL_COLORS)])
        balls.append(ball)
    
    return balls

def distance_point_to_line_segment(point, line_start, line_end):
    """Calculate the distance from a point to a line segment"""
    px, py = point
    x1, y1 = line_start
    x2, y2 = line_end
    
    # Vector from line_start to line_end
    line_length_squared = (x2 - x1)**2 + (y2 - y1)**2
    
    # If line segment has zero length, return distance to line_start
    if line_length_squared == 0:
        return math.sqrt((px - x1)**2 + (py - y1)**2), (x1, y1)
    
    # Calculate projection of point onto line
    t = max(0, min(1, ((px - x1) * (x2 - x1) + (py - y1) * (y2 - y1)) / line_length_squared))
    
    # Calculate closest point on line segment
    closest_x = x1 + t * (x2 - x1)
    closest_y = y1 + t * (y2 - y1)
    
    # Return distance and closest point
    return math.sqrt((px - closest_x)**2 + (py - closest_y)**2), (closest_x, closest_y)

def detect_ball_wall_collision(ball, hexagons):
    for hexagon in hexagons:
        vertices = hexagon.get_vertices()
        
        for i in range(6):
            # Skip the missing wall
            if i == hexagon.missing_wall:
                continue
                
            start_point = vertices[i]
            end_point = vertices[(i + 1) % 6]
            
            # Check if ball is colliding with this wall
            distance, closest_point = distance_point_to_line_segment((ball.x, ball.y), start_point, end_point)
            
            if distance < ball.radius:
                # Calculate wall normal (perpendicular to the wall)
                wall_vx = end_point[0] - start_point[0]
                wall_vy = end_point[1] - start_point[1]
                wall_length = math.sqrt(wall_vx**2 + wall_vy**2)
                
                if wall_length > 0:
                    # Normalize the wall vector
                    wall_vx /= wall_length
                    wall_vy /= wall_length
                    
                    # Calculate normal vector (perpendicular to wall)
                    normal_x = -wall_vy
                    normal_y = wall_vx
                    
                    # Make sure normal points towards the ball
                    dot_product = (ball.x - closest_point[0]) * normal_x + (ball.y - closest_point[1]) * normal_y
                    if dot_product < 0:
                        normal_x = -normal_x
                        normal_y = -normal_y
                    
                    # Calculate wall's velocity at collision point due to rotation
                    angular_velocity_rad = math.radians(hexagon.rotation_speed)
                    
                    # Vector from hexagon center to collision point
                    dx_collision = closest_point[0] - hexagon.center_x
                    dy_collision = closest_point[1] - hexagon.center_y
                    
                    # Calculate tangential velocity components of wall at collision point
                    wall_velocity_x = -angular_velocity_rad * dy_collision
                    wall_velocity_y = angular_velocity_rad * dx_collision
                    
                    # Calculate relative velocity
                    relative_vx = ball.velocity_x - wall_velocity_x
                    relative_vy = ball.velocity_y - wall_velocity_y
                    
                    # Calculate velocity along normal direction
                    velocity_along_normal = relative_vx * normal_x + relative_vy * normal_y
                    
                    # Only respond to collision if objects are moving toward each other
                    if velocity_along_normal > 0:
                        continue
                    
                    # Calculate bounce response
                    restitution = 0.8  # Bounciness factor
                    impulse = -(1 + restitution) * velocity_along_normal
                    
                    # Apply impulse to ball's velocity
                    ball.velocity_x += impulse * normal_x
                    ball.velocity_y += impulse * normal_y
                    
                    # Add angular velocity based on tangential component of impact
                    tangential_impulse = (relative_vx * (-normal_y) + relative_vy * normal_x)
                    ball.angular_velocity += tangential_impulse * 0.02
                    
                    # Move ball outside wall to prevent getting stuck
                    overlap = ball.radius - distance
                    ball.x += normal_x * overlap * 1.01
                    ball.y += normal_y * overlap * 1.01
                    
                    return True
    
    return False

def detect_ball_ball_collisions(balls):
    num_balls = len(balls)
    for i in range(num_balls):
        ball1 = balls[i]
        
        for j in range(i + 1, num_balls):
            ball2 = balls[j]
            
            # Check distance between balls
            dx = ball2.x - ball1.x
            dy = ball2.y - ball1.y
            distance = math.sqrt(dx*dx + dy*dy)
            
            # Collision occurs when distance is less than sum of radii
            if distance < ball1.radius + ball2.radius:
                # Normal vector from ball1 to ball2
                if distance == 0:  # Avoid division by zero
                    nx, ny = 1, 0
                else:
                    nx = dx / distance
                    ny = dy / distance
                
                # Relative velocity
                dvx = ball2.velocity_x - ball1.velocity_x
                dvy = ball2.velocity_y - ball1.velocity_y
                
                # Velocity along the normal
                velocity_along_normal = dvx * nx + dvy * ny
                
                # Don't resolve if balls are moving apart
                if velocity_along_normal > 0:
                    continue
                
                # Momentum transfer
                restitution = 0.9  # Bounciness
                
                # Calculate impulse
                j = -(1 + restitution) * velocity_along_normal
                j /= 1/ball1.mass + 1/ball2.mass
                
                # Apply impulse
                impulse1_x = j * nx / ball1.mass
                impulse1_y = j * ny / ball1.mass
                impulse2_x = -j * nx / ball2.mass
                impulse2_y = -j * ny / ball2.mass
                
                ball1.velocity_x -= impulse1_x
                ball1.velocity_y -= impulse1_y
                ball2.velocity_x -= impulse2_x
                ball2.velocity_y -= impulse2_y
                
                # Add angular velocity based on impact
                tangential1 = -nx * ball1.velocity_y + ny * ball1.velocity_x
                tangential2 = -nx * ball2.velocity_y + ny * ball2.velocity_x
                
                ball1.angular_velocity += tangential2 * 0.05
                ball2.angular_velocity += tangential1 * 0.05
                
                # Separate balls to prevent sticking
                overlap = (ball1.radius + ball2.radius - distance) * 0.5
                ball1.x -= nx * overlap
                ball1.y -= ny * overlap
                ball2.x += nx * overlap
                ball2.y += ny * overlap

def keep_ball_in_bounds(ball):
    # Keep the ball within the window boundaries
    if ball.x - ball.radius < 0:
        ball.x = ball.radius
        ball.velocity_x = -ball.velocity_x * 0.8
    elif ball.x + ball.radius > WINDOW_WIDTH:
        ball.x = WINDOW_WIDTH - ball.radius
        ball.velocity_x = -ball.velocity_x * 0.8
        
    if ball.y - ball.radius < 0:
        ball.y = ball.radius
        ball.velocity_y = -ball.velocity_y * 0.8
    elif ball.y + ball.radius > WINDOW_HEIGHT:
        ball.y = WINDOW_HEIGHT - ball.radius
        ball.velocity_y = -ball.velocity_y * 0.8

def draw_help_text(surface):
    font = pygame.font.SysFont(None, 24)
    help_texts = [
        "Controls:",
        "Space: Pause/Resume",
        "Up/Down: Adjust Gravity",
        "Left/Right: Adjust Rotation Speed",
        "F: Adjust Friction",
        "R: Reset Simulation",
        "A: Add Ball",
        "D: Remove Ball",
        "H: Toggle Help Text"
    ]
    
    y_offset = 10
    for text in help_texts:
        rendered_text = font.render(text, True, WHITE)
        surface.blit(rendered_text, (10, y_offset))
        y_offset += 25

def main():
    # Create hexagons from outer to inner
    hexagons = create_hexagons(NUM_HEXAGONS)
    
    # Create balls inside the innermost hexagon
    balls = create_balls(5, hexagons[0])
    
    # For displaying parameters on screen
    font = pygame.font.SysFont(None, 24)
    
    running = True
    paused = False
    show_help = True
    
    gravity = GRAVITY
    friction = FRICTION
    
    while running:
        # Process events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_UP:
                    gravity -= 0.05
                    if gravity < 0:
                        gravity = 0
                elif event.key == pygame.K_DOWN:
                    gravity += 0.05
                elif event.key == pygame.K_LEFT:
                    for hexagon in hexagons:
                        hexagon.rotation_speed *= 0.9
                elif event.key == pygame.K_RIGHT:
                    for hexagon in hexagons:
                        hexagon.rotation_speed *= 1.1
                elif event.key == pygame.K_f:
                    friction = 0.99 if friction < 0.99 else 0.995
                elif event.key == pygame.K_r:  # Reset
                    hexagons = create_hexagons(NUM_HEXAGONS)
                    balls = create_balls(5, hexagons[0])
                    gravity = GRAVITY
                    friction = FRICTION
                elif event.key == pygame.K_a:  # Add ball
                    if len(balls) < 20:  # Limit the number of balls
                        new_ball = create_ball(hexagons[0])
                        balls.append(new_ball)
                elif event.key == pygame.K_d:  # Remove ball
                    if len(balls) > 1:
                        balls.pop()
                elif event.key == pygame.K_h:  # Toggle help text
                    show_help = not show_help
        
        # Clear the screen
        screen.fill(BLACK)
        
        # Update and draw hexagons (from outer to inner)
        for hexagon in reversed(hexagons):
            if not paused:
                hexagon.update()
            hexagon.draw(screen)
        
        # Update and draw balls
        for ball in balls:
            if not paused:
                ball.update(gravity, friction)
                keep_ball_in_bounds(ball)
            ball.draw(screen)
            
        # Check for collisions
        if not paused:
            detect_ball_ball_collisions(balls)
            for ball in balls:
                detect_ball_wall_collision(ball, hexagons)
        
        # Display parameters
        params_text = [
            f"Balls: {len(balls)} (A/D to add/remove)",
            f"Gravity: {gravity:.2f} (Up/Down keys)",
            f"Friction: {friction:.3f} (F to toggle)",
            f"Rotation: {abs(hexagons[0].rotation_speed):.2f} (Left/Right keys)"
        ]
        
        y_offset = 10
        for text in params_text:
            rendered_text = font.render(text, True, WHITE)
            screen.blit(rendered_text, (WINDOW_WIDTH - rendered_text.get_width() - 10, y_offset))
            y_offset += 25
        
        # Show help text if enabled
        if show_help:
            draw_help_text(screen)
        else:
            hint_text = font.render("Press H for help", True, WHITE)
            screen.blit(hint_text, (10, 10))
        
        # Update the display
        pygame.display.flip()
        
        # Cap the frame rate
        clock.tick(FPS)

    pygame.quit()
    sys.exit()

# Helper function to create a single ball
def create_ball(hexagon):
    center_x, center_y = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2
    angle = random.uniform(0, 2 * math.pi)
    distance = random.uniform(0, hexagon.size * 0.6)
    x = center_x + distance * math.cos(angle)
    y = center_y + distance * math.sin(angle)
    color = random.choice(BALL_COLORS)
    return Ball(x, y, color)

if __name__ == "__main__":
    main()
