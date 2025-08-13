import pygame
import math
import random
import colorsys

# Initialize Pygame
pygame.init()

# Constants and adjustable parameters
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 800
FPS = 60
BACKGROUND_COLOR = (20, 20, 30)

# Physics parameters (adjustable)
GRAVITY = 0.3
FRICTION = 0.998
AIR_RESISTANCE = 0.999
BOUNCE_DAMPING = 0.85
MIN_VELOCITY = 0.1

# Hexagon parameters (adjustable)
NUM_HEXAGONS = 4
HEXAGON_SIZES = [80, 140, 200, 260]  # Radii from innermost to outermost
ROTATION_SPEEDS = [0.02, -0.015, 0.01, -0.008]  # Radians per frame
HEXAGON_COLORS = [(100, 150, 255), (150, 100, 255), (255, 150, 100), (100, 255, 150)]

# Ball parameters
NUM_BALLS = 5
BALL_RADIUS = 8
BALL_MASS = 1.0

class Vector2D:
    """Simple 2D vector class for physics calculations"""
    def __init__(self, x=0, y=0):
        self.x = x
        self.y = y
    
    def __add__(self, other):
        return Vector2D(self.x + other.x, self.y + other.y)
    
    def __sub__(self, other):
        return Vector2D(self.x - other.x, self.y - other.y)
    
    def __mul__(self, scalar):
        return Vector2D(self.x * scalar, self.y * scalar)
    
    def __truediv__(self, scalar):
        return Vector2D(self.x / scalar, self.y / scalar)
    
    def dot(self, other):
        return self.x * other.x + self.y * other.y
    
    def magnitude(self):
        return math.sqrt(self.x * self.x + self.y * self.y)
    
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
    """Ball class with realistic physics"""
    def __init__(self, x, y, color):
        self.position = Vector2D(x, y)
        self.velocity = Vector2D(
            random.uniform(-3, 3),
            random.uniform(-3, 3)
        )
        self.color = color
        self.radius = BALL_RADIUS
        self.mass = BALL_MASS
        self.angular_velocity = 0
        self.rotation = 0
    
    def update(self, dt):
        # Apply gravity
        self.velocity.y += GRAVITY * dt
        
        # Apply air resistance
        self.velocity = self.velocity * AIR_RESISTANCE
        
        # Apply friction to angular velocity
        self.angular_velocity *= FRICTION
        
        # Update rotation
        self.rotation += self.angular_velocity * dt
        
        # Update position
        self.position = self.position + self.velocity * dt
        
        # Remove very small velocities to prevent jitter
        if abs(self.velocity.x) < MIN_VELOCITY:
            self.velocity.x = 0
        if abs(self.velocity.y) < MIN_VELOCITY:
            self.velocity.y = 0
    
    def draw(self, screen):
        # Draw ball with rotation indicator
        center = (int(self.position.x), int(self.position.y))
        pygame.draw.circle(screen, self.color, center, self.radius)
        
        # Draw rotation indicator
        indicator_end = Vector2D(self.radius * 0.7, 0).rotate(self.rotation)
        indicator_pos = (
            int(self.position.x + indicator_end.x),
            int(self.position.y + indicator_end.y)
        )
        pygame.draw.line(screen, (255, 255, 255), center, indicator_pos, 2)

class Hexagon:
    """Hexagon class with rotation and missing wall functionality"""
    def __init__(self, center_x, center_y, radius, rotation_speed, color, missing_wall=None):
        self.center = Vector2D(center_x, center_y)
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.rotation = 0
        self.color = color
        self.missing_wall = missing_wall  # Index of missing wall (0-5, None for complete hexagon)
        self.vertices = []
        self.walls = []
        self.update_geometry()
    
    def update_geometry(self):
        """Update hexagon vertices and walls based on current rotation"""
        self.vertices = []
        for i in range(6):
            angle = (i * math.pi / 3) + self.rotation
            x = self.center.x + self.radius * math.cos(angle)
            y = self.center.y + self.radius * math.sin(angle)
            self.vertices.append(Vector2D(x, y))
        
        # Create walls (excluding missing wall if specified)
        self.walls = []
        for i in range(6):
            if self.missing_wall is None or i != self.missing_wall:
                start = self.vertices[i]
                end = self.vertices[(i + 1) % 6]
                self.walls.append((start, end))
    
    def update(self, dt):
        """Update hexagon rotation"""
        self.rotation += self.rotation_speed * dt
        self.update_geometry()
    
    def draw(self, screen):
        """Draw hexagon walls"""
        for wall in self.walls:
            start_pos = (int(wall[0].x), int(wall[0].y))
            end_pos = (int(wall[1].x), int(wall[1].y))
            pygame.draw.line(screen, self.color, start_pos, end_pos, 3)
        
        # Draw missing wall indicator (dashed line)
        if self.missing_wall is not None:
            start = self.vertices[self.missing_wall]
            end = self.vertices[(self.missing_wall + 1) % 6]
            
            # Draw dashed line
            steps = 10
            for i in range(0, steps, 2):
                t1 = i / steps
                t2 = min((i + 1) / steps, 1)
                
                x1 = start.x + t1 * (end.x - start.x)
                y1 = start.y + t1 * (end.y - start.y)
                x2 = start.x + t2 * (end.x - start.x)
                y2 = start.y + t2 * (end.y - start.y)
                
                pygame.draw.line(screen, (100, 100, 100), 
                               (int(x1), int(y1)), (int(x2), int(y2)), 1)

def line_circle_collision(ball, wall_start, wall_end):
    """Check collision between ball and line segment with realistic physics"""
    # Vector from wall start to ball center
    to_ball = ball.position - wall_start
    # Wall direction vector
    wall_dir = wall_end - wall_start
    wall_length = wall_dir.magnitude()
    
    if wall_length == 0:
        return False
    
    wall_unit = wall_dir.normalize()
    
    # Project ball position onto wall line
    projection_length = to_ball.dot(wall_unit)
    
    # Clamp projection to wall segment
    projection_length = max(0, min(wall_length, projection_length))
    
    # Find closest point on wall to ball
    closest_point = wall_start + wall_unit * projection_length
    
    # Distance from ball to closest point
    distance_vec = ball.position - closest_point
    distance = distance_vec.magnitude()
    
    # Check if collision occurred
    if distance <= ball.radius:
        # Calculate collision response
        if distance > 0:
            normal = distance_vec.normalize()
        else:
            # Ball is exactly on the line, use perpendicular to wall
            normal = Vector2D(-wall_unit.y, wall_unit.x)
        
        # Separate ball from wall
        overlap = ball.radius - distance
        ball.position = ball.position + normal * overlap
        
        # Calculate relative velocity
        relative_velocity = ball.velocity
        
        # Calculate collision impulse
        velocity_along_normal = relative_velocity.dot(normal)
        
        if velocity_along_normal > 0:
            return False  # Objects separating
        
        # Apply restitution (bounce damping)
        restitution = BOUNCE_DAMPING
        impulse_scalar = -(1 + restitution) * velocity_along_normal
        impulse = normal * impulse_scalar
        
        # Apply impulse to velocity
        ball.velocity = ball.velocity + impulse
        
        # Add angular momentum based on collision point
        collision_arm = closest_point - ball.position
        torque = collision_arm.x * impulse.y - collision_arm.y * impulse.x
        ball.angular_velocity += torque / (ball.mass * ball.radius * ball.radius)
        
        return True
    
    return False

def ball_ball_collision(ball1, ball2):
    """Handle collision between two balls"""
    # Vector between ball centers
    collision_vec = ball2.position - ball1.position
    distance = collision_vec.magnitude()
    
    # Check if collision occurred
    if distance < ball1.radius + ball2.radius and distance > 0:
        # Normalize collision vector
        normal = collision_vec.normalize()
        
        # Separate balls
        overlap = (ball1.radius + ball2.radius) - distance
        separation = normal * (overlap / 2)
        ball1.position = ball1.position - separation
        ball2.position = ball2.position + separation
        
        # Calculate relative velocity
        relative_velocity = ball2.velocity - ball1.velocity
        velocity_along_normal = relative_velocity.dot(normal)
        
        if velocity_along_normal > 0:
            return  # Objects separating
        
        # Calculate collision impulse
        restitution = BOUNCE_DAMPING
        impulse_scalar = -(1 + restitution) * velocity_along_normal
        impulse_scalar /= (1/ball1.mass + 1/ball2.mass)
        
        impulse = normal * impulse_scalar
        
        # Apply impulse to velocities
        ball1.velocity = ball1.velocity - impulse / ball1.mass
        ball2.velocity = ball2.velocity + impulse / ball2.mass
        
        # Add angular momentum
        ball1.angular_velocity += impulse.magnitude() / (ball1.mass * ball1.radius)
        ball2.angular_velocity -= impulse.magnitude() / (ball2.mass * ball2.radius)

def generate_ball_colors(num_balls):
    """Generate visually distinct colors for balls"""
    colors = []
    for i in range(num_balls):
        hue = i / num_balls
        rgb = colorsys.hsv_to_rgb(hue, 0.8, 0.9)
        colors.append(tuple(int(c * 255) for c in rgb))
    return colors

def main():
    """Main simulation loop"""
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Bouncing Balls in Nested Rotating Hexagons")
    clock = pygame.time.Clock()
    
    # Create hexagons
    center_x, center_y = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
    hexagons = []
    
    for i in range(NUM_HEXAGONS):
        # Outermost hexagon has no missing wall
        missing_wall = None if i == NUM_HEXAGONS - 1 else random.randint(0, 5)
        
        hexagon = Hexagon(
            center_x, center_y,
            HEXAGON_SIZES[i],
            ROTATION_SPEEDS[i],
            HEXAGON_COLORS[i],
            missing_wall
        )
        hexagons.append(hexagon)
    
    # Create balls with distinct colors
    ball_colors = generate_ball_colors(NUM_BALLS)
    balls = []
    
    for i in range(NUM_BALLS):
        # Start balls in innermost hexagon
        angle = random.uniform(0, 2 * math.pi)
        radius = random.uniform(0, HEXAGON_SIZES[0] - BALL_RADIUS - 10)
        x = center_x + radius * math.cos(angle)
        y = center_y + radius * math.sin(angle)
        
        ball = Ball(x, y, ball_colors[i])
        balls.append(ball)
    
    # Main game loop
    running = True
    dt = 1.0
    
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    # Reset simulation
                    for i, ball in enumerate(balls):
                        angle = random.uniform(0, 2 * math.pi)
                        radius = random.uniform(0, HEXAGON_SIZES[0] - BALL_RADIUS - 10)
                        ball.position.x = center_x + radius * math.cos(angle)
                        ball.position.y = center_y + radius * math.sin(angle)
                        ball.velocity = Vector2D(
                            random.uniform(-3, 3),
                            random.uniform(-3, 3)
                        )
                        ball.angular_velocity = 0
                elif event.key == pygame.K_r:
                    # Randomize missing walls
                    for i, hexagon in enumerate(hexagons[:-1]):  # Exclude outermost
                        hexagon.missing_wall = random.randint(0, 5)
        
        # Clear screen
        screen.fill(BACKGROUND_COLOR)
        
        # Update hexagons
        for hexagon in hexagons:
            hexagon.update(dt)
        
        # Update balls
        for ball in balls:
            ball.update(dt)
        
        # Check ball-wall collisions
        for ball in balls:
            for hexagon in hexagons:
                for wall in hexagon.walls:
                    line_circle_collision(ball, wall[0], wall[1])
        
        # Check ball-ball collisions
        for i in range(len(balls)):
            for j in range(i + 1, len(balls)):
                ball_ball_collision(balls[i], balls[j])
        
        # Draw hexagons (back to front)
        for hexagon in reversed(hexagons):
            hexagon.draw(screen)
        
        # Draw balls
        for ball in balls:
            ball.draw(screen)
        
        # Draw instructions
        font = pygame.font.Font(None, 36)
        instructions = [
            "SPACE: Reset simulation",
            "R: Randomize missing walls",
            "ESC: Exit"
        ]
        
        for i, instruction in enumerate(instructions):
            text = font.render(instruction, True, (255, 255, 255))
            screen.blit(text, (10, 10 + i * 30))
        
        # Draw physics info
        info_text = f"Gravity: {GRAVITY:.2f} | Friction: {FRICTION:.3f} | Balls: {NUM_BALLS}"
        info_surface = font.render(info_text, True, (200, 200, 200))
        screen.blit(info_surface, (10, SCREEN_HEIGHT - 40))
        
        pygame.display.flip()
        clock.tick(FPS)
    
    pygame.quit()

if __name__ == "__main__":
    main()
