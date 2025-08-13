import pygame
import math
import random
import sys

# Initialize Pygame
pygame.init()

class Vector2D:
    """Simple 2D vector class to replace numpy"""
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
    
    def magnitude(self):
        return math.sqrt(self.x * self.x + self.y * self.y)
    
    def normalize(self):
        mag = self.magnitude()
        if mag > 0:
            return Vector2D(self.x / mag, self.y / mag)
        return Vector2D(0, 0)
    
    def dot(self, other):
        return self.x * other.x + self.y * other.y
    
    def rotate(self, angle):
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        return Vector2D(self.x * cos_a - self.y * sin_a, self.x * sin_a + self.y * cos_a)

class Ball:
    def __init__(self, x, y, radius, color, mass=1.0):
        self.position = Vector2D(x, y)
        self.velocity = Vector2D(random.uniform(-50, 50), random.uniform(-50, 50))
        self.radius = radius
        self.color = color
        self.mass = mass
        self.restitution = 0.8  # Bounciness factor
    
    def update(self, dt, gravity, friction):
        # Apply gravity
        self.velocity.y += gravity * dt
        
        # Apply friction (air resistance)
        friction_force = self.velocity * (-friction)
        self.velocity = self.velocity + friction_force * dt
        
        # Update position
        self.position = self.position + self.velocity * dt
    
    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.position.x), int(self.position.y)), self.radius)
        # Add a highlight for 3D effect
        highlight_pos = (int(self.position.x - self.radius//3), int(self.position.y - self.radius//3))
        pygame.draw.circle(screen, (255, 255, 255), highlight_pos, self.radius//4)

class Hexagon:
    def __init__(self, center_x, center_y, radius, rotation_speed, has_missing_wall=False):
        self.center = Vector2D(center_x, center_y)
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.has_missing_wall = has_missing_wall
        self.missing_wall_index = random.randint(0, 5) if has_missing_wall else -1
        
    def get_vertices(self):
        """Get current vertices of the hexagon after rotation"""
        vertices = []
        for i in range(6):
            angle = self.angle + i * math.pi / 3
            x = self.center.x + self.radius * math.cos(angle)
            y = self.center.y + self.radius * math.sin(angle)
            vertices.append(Vector2D(x, y))
        return vertices
    
    def get_walls(self):
        """Get walls as line segments, excluding missing wall"""
        vertices = self.get_vertices()
        walls = []
        for i in range(6):
            if i != self.missing_wall_index:
                start = vertices[i]
                end = vertices[(i + 1) % 6]
                walls.append((start, end))
        return walls
    
    def update(self, dt):
        self.angle += self.rotation_speed * dt
    
    def draw(self, screen, color=(100, 100, 100), thickness=2):
        walls = self.get_walls()
        for start, end in walls:
            pygame.draw.line(screen, color, (int(start.x), int(start.y)), 
                           (int(end.x), int(end.y)), thickness)

def line_circle_collision(circle_pos, circle_radius, line_start, line_end):
    """Check collision between circle and line segment, return collision info"""
    # Vector from line start to circle center
    line_vec = line_end - line_start
    circle_vec = circle_pos - line_start
    
    # Project circle center onto line
    line_length = line_vec.magnitude()
    if line_length == 0:
        return None
    
    line_unit = line_vec / line_length
    projection = circle_vec.dot(line_unit)
    
    # Clamp projection to line segment
    projection = max(0, min(line_length, projection))
    
    # Closest point on line to circle
    closest_point = line_start + line_unit * projection
    
    # Distance from circle to closest point
    distance_vec = circle_pos - closest_point
    distance = distance_vec.magnitude()
    
    if distance < circle_radius:
        # Collision detected
        if distance > 0:
            normal = distance_vec / distance
        else:
            # Circle center is exactly on line, use perpendicular
            normal = Vector2D(-line_unit.y, line_unit.x)
        
        penetration = circle_radius - distance
        return {
            'normal': normal,
            'penetration': penetration,
            'contact_point': closest_point
        }
    
    return None

def resolve_collision(ball, collision_info):
    """Resolve collision between ball and wall"""
    normal = collision_info['normal']
    penetration = collision_info['penetration']
    
    # Move ball out of wall
    ball.position = ball.position + normal * penetration
    
    # Reflect velocity
    dot_product = ball.velocity.dot(normal)
    ball.velocity = ball.velocity - normal * (2 * dot_product * ball.restitution)

class HexagonBallSimulation:
    def __init__(self):
        # Display settings
        self.width = 1200
        self.height = 800
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")
        self.clock = pygame.time.Clock()
        
        # Simulation parameters (adjustable)
        self.gravity = 150  # Gravity strength
        self.friction = 0.5  # Friction coefficient
        self.hexagon_count = 5
        
        # Initialize hexagons (nested)
        center_x, center_y = self.width // 2, self.height // 2
        self.hexagons = []
        
        for i in range(self.hexagon_count):
            radius = 80 + i * 60
            rotation_speed = 0.5 + i * 0.3  # Different speeds
            has_missing_wall = i < self.hexagon_count - 1  # All except outermost
            
            hexagon = Hexagon(center_x, center_y, radius, rotation_speed, has_missing_wall)
            self.hexagons.append(hexagon)
        
        # Initialize balls in innermost hexagon
        self.balls = []
        colors = [(255, 100, 100), (100, 255, 100), (100, 100, 255), 
                 (255, 255, 100), (255, 100, 255)]
        
        for i, color in enumerate(colors):
            angle = i * 2 * math.pi / len(colors)
            x = center_x + 30 * math.cos(angle)
            y = center_y + 30 * math.sin(angle)
            ball = Ball(x, y, 8, color)
            self.balls.append(ball)
        
        # UI for parameter adjustment
        self.font = pygame.font.Font(None, 24)
        
    def handle_input(self):
        """Handle keyboard input for parameter adjustment"""
        keys = pygame.key.get_pressed()
        
        if keys[pygame.K_UP]:
            self.gravity += 5
        if keys[pygame.K_DOWN]:
            self.gravity = max(0, self.gravity - 5)
        if keys[pygame.K_RIGHT]:
            self.friction += 0.01
        if keys[pygame.K_LEFT]:
            self.friction = max(0, self.friction - 0.01)
        if keys[pygame.K_PLUS] or keys[pygame.K_EQUALS]:
            for hexagon in self.hexagons:
                hexagon.rotation_speed *= 1.01
        if keys[pygame.K_MINUS]:
            for hexagon in self.hexagons:
                hexagon.rotation_speed *= 0.99
    
    def check_ball_collisions(self, dt):
        """Check and resolve collisions between balls and hexagon walls"""
        for ball in self.balls:
            for hexagon in self.hexagons:
                walls = hexagon.get_walls()
                for wall_start, wall_end in walls:
                    collision = line_circle_collision(ball.position, ball.radius, 
                                                    wall_start, wall_end)
                    if collision:
                        resolve_collision(ball, collision)
    
    def check_ball_ball_collisions(self):
        """Check and resolve collisions between balls"""
        for i in range(len(self.balls)):
            for j in range(i + 1, len(self.balls)):
                ball1, ball2 = self.balls[i], self.balls[j]
                
                # Calculate distance between balls
                distance_vec = ball2.position - ball1.position
                distance = distance_vec.magnitude()
                min_distance = ball1.radius + ball2.radius
                
                if distance < min_distance and distance > 0:
                    # Collision detected
                    normal = distance_vec / distance
                    overlap = min_distance - distance
                    
                    # Separate balls
                    separation = normal * (overlap / 2)
                    ball1.position = ball1.position - separation
                    ball2.position = ball2.position + separation
                    
                    # Exchange velocities (simplified elastic collision)
                    relative_velocity = ball1.velocity - ball2.velocity
                    impulse = relative_velocity.dot(normal)
                    
                    if impulse > 0:
                        impulse_vector = normal * impulse * 0.8  # Some energy loss
                        ball1.velocity = ball1.velocity - impulse_vector
                        ball2.velocity = ball2.velocity + impulse_vector
    
    def draw_ui(self):
        """Draw parameter controls and information"""
        y_offset = 10
        texts = [
            f"Gravity: {self.gravity:.1f} (↑↓ to adjust)",
            f"Friction: {self.friction:.2f} (←→ to adjust)",
            f"Rotation Speed: ±/- to adjust",
            "Space: Reset balls",
            "R: Randomize missing walls"
        ]
        
        for text in texts:
            surface = self.font.render(text, True, (255, 255, 255))
            self.screen.blit(surface, (10, y_offset))
            y_offset += 25
    
    def reset_balls(self):
        """Reset balls to center with random velocities"""
        center_x, center_y = self.width // 2, self.height // 2
        for i, ball in enumerate(self.balls):
            angle = i * 2 * math.pi / len(self.balls)
            ball.position.x = center_x + 30 * math.cos(angle)
            ball.position.y = center_y + 30 * math.sin(angle)
            ball.velocity = Vector2D(random.uniform(-50, 50), random.uniform(-50, 50))
    
    def randomize_missing_walls(self):
        """Randomize which walls are missing in each hexagon"""
        for hexagon in self.hexagons[:-1]:  # All except outermost
            hexagon.missing_wall_index = random.randint(0, 5)
    
    def run(self):
        """Main simulation loop"""
        running = True
        dt = 0.016  # Target 60 FPS
        
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        self.reset_balls()
                    elif event.key == pygame.K_r:
                        self.randomize_missing_walls()
            
            # Handle continuous input
            self.handle_input()
            
            # Update simulation
            for hexagon in self.hexagons:
                hexagon.update(dt)
            
            for ball in self.balls:
                ball.update(dt, self.gravity, self.friction)
            
            # Check collisions
            self.check_ball_collisions(dt)
            self.check_ball_ball_collisions()
            
            # Draw everything
            self.screen.fill((20, 20, 30))  # Dark background
            
            # Draw hexagons (outermost first, then inner ones)
            colors = [(80, 80, 80), (100, 100, 100), (120, 120, 120), 
                     (140, 140, 140), (160, 160, 160)]
            
            for i, hexagon in enumerate(reversed(self.hexagons)):
                color = colors[min(i, len(colors) - 1)]
                hexagon.draw(self.screen, color, 3)
            
            # Draw balls
            for ball in self.balls:
                ball.draw(self.screen)
            
            # Draw UI
            self.draw_ui()
            
            pygame.display.flip()
            self.clock.tick(60)
        
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    simulation = HexagonBallSimulation()
    simulation.run()