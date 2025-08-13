import pygame
import math
import random
import colorsys

# Initialize Pygame
pygame.init()

# Constants and adjustable parameters
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
FPS = 60
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

# Adjustable simulation parameters
GRAVITY = 0.3           # Gravity strength
FRICTION = 0.998        # Friction coefficient (0-1, closer to 1 = less friction)
BALL_RADIUS = 8
NUM_BALLS = 5
NUM_HEXAGONS = 5

# Hexagon parameters
HEXAGON_SIZES = [100, 150, 200, 250, 300]  # Radii of nested hexagons
ROTATION_SPEEDS = [0.02, -0.015, 0.01, -0.008, 0.005]  # Rotation speeds (rad/frame)

class Vector2D:
    """Simple 2D vector class without numpy"""
    def __init__(self, x=0, y=0):
        self.x = x
        self.y = y
    
    def __add__(self, other):
        return Vector2D(self.x + other.x, self.y + other.y)
    
    def __sub__(self, other):
        return Vector2D(self.x - other.x, self.y - other.y)
    
    def __mul__(self, scalar):
        return Vector2D(self.x * scalar, self.y * scalar)
    
    def dot(self, other):
        return self.x * other.x + self.y * other.y
    
    def magnitude(self):
        return math.sqrt(self.x**2 + self.y**2)
    
    def normalize(self):
        mag = self.magnitude()
        if mag > 0:
            return Vector2D(self.x / mag, self.y / mag)
        return Vector2D(0, 0)
    
    def rotate(self, angle):
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        return Vector2D(
            self.x * cos_a - self.y * sin_a,
            self.x * sin_a + self.y * cos_a
        )

class Ball:
    """Ball class with physics properties"""
    def __init__(self, x, y, color):
        self.position = Vector2D(x, y)
        self.velocity = Vector2D(random.uniform(-2, 2), random.uniform(-2, 2))
        self.color = color
        self.radius = BALL_RADIUS
        self.angular_momentum = 0
    
    def update(self):
        # Apply gravity
        self.velocity.y += GRAVITY
        
        # Apply friction
        self.velocity = self.velocity * FRICTION
        
        # Update position
        self.position = self.position + self.velocity
        
        # Update angular momentum (affects visual spinning)
        self.angular_momentum += self.velocity.magnitude() * 0.01

class HexagonWall:
    """Represents a single wall of a hexagon"""
    def __init__(self, start, end):
        self.start = start  # Vector2D
        self.end = end      # Vector2D
        self.normal = self._calculate_normal()
    
    def _calculate_normal(self):
        """Calculate the inward-facing normal vector of the wall"""
        wall_vector = self.end - self.start
        # Rotate 90 degrees counterclockwise for inward normal
        normal = Vector2D(-wall_vector.y, wall_vector.x).normalize()
        return normal
    
    def get_rotated_wall(self, center, angle):
        """Get the wall rotated around a center point"""
        rotated_start = (self.start - center).rotate(angle) + center
        rotated_end = (self.end - center).rotate(angle) + center
        return HexagonWall(rotated_start, rotated_end)

class Hexagon:
    """Hexagon class with rotation and missing wall functionality"""
    def __init__(self, center, radius, rotation_speed, has_missing_wall=True):
        self.center = center
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.current_angle = 0
        self.walls = []
        self.missing_wall_index = random.randint(0, 5) if has_missing_wall else -1
        self._create_walls()
    
    def _create_walls(self):
        """Create hexagon walls"""
        self.walls = []
        for i in range(6):
            if i == self.missing_wall_index:
                continue  # Skip the missing wall
            
            angle1 = i * math.pi / 3
            angle2 = (i + 1) * math.pi / 3
            
            x1 = self.center.x + self.radius * math.cos(angle1)
            y1 = self.center.y + self.radius * math.sin(angle1)
            x2 = self.center.x + self.radius * math.cos(angle2)
            y2 = self.center.y + self.radius * math.sin(angle2)
            
            wall = HexagonWall(Vector2D(x1, y1), Vector2D(x2, y2))
            self.walls.append(wall)
    
    def update(self):
        """Update hexagon rotation"""
        self.current_angle += self.rotation_speed
    
    def get_rotated_walls(self):
        """Get current rotated walls"""
        rotated_walls = []
        for wall in self.walls:
            rotated_wall = wall.get_rotated_wall(self.center, self.current_angle)
            rotated_walls.append(rotated_wall)
        return rotated_walls
    
    def draw(self, screen):
        """Draw the hexagon"""
        rotated_walls = self.get_rotated_walls()
        for wall in rotated_walls:
            pygame.draw.line(screen, WHITE, 
                           (int(wall.start.x), int(wall.start.y)),
                           (int(wall.end.x), int(wall.end.y)), 2)

def check_ball_wall_collision(ball, wall):
    """Check and resolve collision between ball and wall"""
    # Vector from wall start to ball center
    ball_to_start = ball.position - wall.start
    
    # Wall vector
    wall_vector = wall.end - wall.start
    wall_length = wall_vector.magnitude()
    
    if wall_length == 0:
        return False
    
    # Project ball position onto wall
    wall_unit = wall_vector * (1.0 / wall_length)
    projection_length = ball_to_start.dot(wall_unit)
    
    # Clamp projection to wall bounds
    projection_length = max(0, min(wall_length, projection_length))
    
    # Closest point on wall to ball
    closest_point = wall.start + wall_unit * projection_length
    
    # Distance from ball to closest point
    distance_vector = ball.position - closest_point
    distance = distance_vector.magnitude()
    
    # Check if collision occurred
    if distance < ball.radius:
        if distance > 0:
            # Calculate collision normal
            collision_normal = distance_vector * (1.0 / distance)
            
            # Move ball outside the wall
            overlap = ball.radius - distance
            ball.position = ball.position + collision_normal * overlap
            
            # Reflect velocity with some energy loss and angular momentum
            velocity_along_normal = ball.velocity.dot(collision_normal)
            if velocity_along_normal < 0:  # Ball moving towards wall
                reflection_velocity = collision_normal * velocity_along_normal * 1.8
                ball.velocity = ball.velocity - reflection_velocity
                
                # Add some angular momentum based on collision
                ball.angular_momentum += abs(velocity_along_normal) * 0.1
            
            return True
    
    return False

def generate_ball_colors(num_balls):
    """Generate distinct colors for balls"""
    colors = []
    for i in range(num_balls):
        hue = i / num_balls
        rgb = colorsys.hsv_to_rgb(hue, 0.8, 0.9)
        color = tuple(int(c * 255) for c in rgb)
        colors.append(color)
    return colors

def main():
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Bouncing Balls in Nested Rotating Hexagons")
    clock = pygame.time.Clock()
    
    # Create center point
    center = Vector2D(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
    
    # Create nested hexagons
    hexagons = []
    for i in range(NUM_HEXAGONS):
        has_missing_wall = (i < NUM_HEXAGONS - 1)  # All except outermost
        hexagon = Hexagon(center, HEXAGON_SIZES[i], ROTATION_SPEEDS[i], has_missing_wall)
        hexagons.append(hexagon)
    
    # Create balls with distinct colors
    colors = generate_ball_colors(NUM_BALLS)
    balls = []
    for i in range(NUM_BALLS):
        # Start balls within the innermost hexagon
        angle = random.uniform(0, 2 * math.pi)
        distance = random.uniform(0, HEXAGON_SIZES[0] - BALL_RADIUS - 10)
        x = center.x + distance * math.cos(angle)
        y = center.y + distance * math.sin(angle)
        ball = Ball(x, y, colors[i])
        balls.append(ball)
    
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    # Reset simulation
                    for i, ball in enumerate(balls):
                        angle = random.uniform(0, 2 * math.pi)
                        distance = random.uniform(0, HEXAGON_SIZES[0] - BALL_RADIUS - 10)
                        ball.position.x = center.x + distance * math.cos(angle)
                        ball.position.y = center.y + distance * math.sin(angle)
                        ball.velocity = Vector2D(random.uniform(-2, 2), random.uniform(-2, 2))
        
        # Clear screen
        screen.fill(BLACK)
        
        # Update hexagons
        for hexagon in hexagons:
            hexagon.update()
        
        # Update balls
        for ball in balls:
            ball.update()
            
            # Check collisions with all hexagon walls
            for hexagon in hexagons:
                rotated_walls = hexagon.get_rotated_walls()
                for wall in rotated_walls:
                    check_ball_wall_collision(ball, wall)
        
        # Check ball-to-ball collisions
        for i in range(len(balls)):
            for j in range(i + 1, len(balls)):
                ball1, ball2 = balls[i], balls[j]
                distance_vector = ball2.position - ball1.position
                distance = distance_vector.magnitude()
                
                if distance < (ball1.radius + ball2.radius):
                    # Simple elastic collision
                    if distance > 0:
                        collision_normal = distance_vector * (1.0 / distance)
                        overlap = (ball1.radius + ball2.radius) - distance
                        
                        # Separate balls
                        separation = collision_normal * (overlap * 0.5)
                        ball1.position = ball1.position - separation
                        ball2.position = ball2.position + separation
                        
                        # Exchange velocity components along collision normal
                        v1_normal = ball1.velocity.dot(collision_normal)
                        v2_normal = ball2.velocity.dot(collision_normal)
                        
                        ball1.velocity = ball1.velocity - collision_normal * v1_normal + collision_normal * v2_normal
                        ball2.velocity = ball2.velocity - collision_normal * v2_normal + collision_normal * v1_normal
        
        # Draw hexagons
        for hexagon in hexagons:
            hexagon.draw(screen)
        
        # Draw balls with rotation effect
        for ball in balls:
            # Main ball
            pygame.draw.circle(screen, ball.color, 
                             (int(ball.position.x), int(ball.position.y)), 
                             ball.radius)
            
            # Add a small rotating dot to show angular momentum
            dot_angle = ball.angular_momentum * 0.1
            dot_x = ball.position.x + (ball.radius - 3) * math.cos(dot_angle)
            dot_y = ball.position.y + (ball.radius - 3) * math.sin(dot_angle)
            pygame.draw.circle(screen, WHITE, (int(dot_x), int(dot_y)), 2)
        
        # Display controls
        font = pygame.font.Font(None, 36)
        text1 = font.render("Press R to reset | ESC to exit", True, WHITE)
        text2 = font.render(f"Gravity: {GRAVITY} | Friction: {FRICTION}", True, WHITE)
        screen.blit(text1, (10, 10))
        screen.blit(text2, (10, 40))
        
        pygame.display.flip()
        clock.tick(FPS)
    
    pygame.quit()

if __name__ == "__main__":
    main()
