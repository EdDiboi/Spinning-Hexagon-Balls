import pygame
import math
import random
import numpy as np
from typing import List, Tuple, Optional

# Initialize Pygame
pygame.init()

class SimulationConfig:
    """Configuration class for adjustable parameters"""
    def __init__(self):
        # Display settings
        self.WIDTH = 1200
        self.HEIGHT = 800
        self.FPS = 60
        self.BACKGROUND_COLOR = (10, 10, 20)
        
        # Physics parameters
        self.GRAVITY = 0.3
        self.FRICTION = 0.99
        self.BOUNCE_DAMPING = 0.8
        self.AIR_RESISTANCE = 0.999
        
        # Hexagon settings
        self.NUM_HEXAGONS = 4
        self.HEXAGON_SIZES = [80, 140, 200, 260]
        self.ROTATION_SPEEDS = [0.02, -0.015, 0.01, -0.008]  # rad/frame
        self.HEXAGON_COLORS = [(255, 100, 100), (100, 255, 100), 
                              (100, 100, 255), (255, 255, 100)]
        self.WALL_THICKNESS = 3
        
        # Ball settings
        self.NUM_BALLS = 5
        self.BALL_RADIUS = 8
        self.BALL_COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), 
                           (255, 255, 0), (255, 0, 255)]
        self.INITIAL_SPEED_RANGE = (2, 5)

class Vector2D:
    """2D Vector class for physics calculations"""
    def __init__(self, x: float = 0, y: float = 0):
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
        return math.sqrt(self.x**2 + self.y**2)
    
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
        return Vector2D(
            self.x * cos_a - self.y * sin_a,
            self.x * sin_a + self.y * cos_a
        )
    
    def to_tuple(self):
        return (self.x, self.y)

class Ball:
    """Ball class with physics properties"""
    def __init__(self, x: float, y: float, color: Tuple[int, int, int], 
                 radius: float, config: SimulationConfig):
        self.position = Vector2D(x, y)
        self.velocity = Vector2D(
            random.uniform(-config.INITIAL_SPEED_RANGE[1], config.INITIAL_SPEED_RANGE[1]),
            random.uniform(-config.INITIAL_SPEED_RANGE[1], config.INITIAL_SPEED_RANGE[1])
        )
        self.color = color
        self.radius = radius
        self.config = config
        self.angular_velocity = 0
        self.angle = 0
        
    def update(self):
        """Update ball physics"""
        # Apply gravity
        self.velocity.y += self.config.GRAVITY
        
        # Apply air resistance
        self.velocity = self.velocity * self.config.AIR_RESISTANCE
        
        # Update position
        self.position = self.position + self.velocity
        
        # Update rotation
        self.angle += self.angular_velocity
        self.angular_velocity *= self.config.FRICTION
    
    def draw(self, screen: pygame.Surface):
        """Draw the ball"""
        pygame.draw.circle(screen, self.color, 
                         (int(self.position.x), int(self.position.y)), 
                         int(self.radius))
        
        # Draw rotation indicator
        end_x = self.position.x + self.radius * 0.7 * math.cos(self.angle)
        end_y = self.position.y + self.radius * 0.7 * math.sin(self.angle)
        pygame.draw.line(screen, (255, 255, 255), 
                        (self.position.x, self.position.y), 
                        (end_x, end_y), 2)

class Hexagon:
    """Hexagon class with rotation and collision detection"""
    def __init__(self, center: Vector2D, radius: float, rotation_speed: float, 
                 color: Tuple[int, int, int], config: SimulationConfig, 
                 missing_wall: Optional[int] = None):
        self.center = center
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.color = color
        self.config = config
        self.angle = 0
        self.missing_wall = missing_wall
        
        # Generate hexagon vertices
        self.vertices = []
        for i in range(6):
            angle = i * math.pi / 3
            vertex = Vector2D(
                radius * math.cos(angle),
                radius * math.sin(angle)
            )
            self.vertices.append(vertex)
    
    def update(self):
        """Update hexagon rotation"""
        self.angle += self.rotation_speed
    
    def get_rotated_vertices(self):
        """Get vertices rotated by current angle"""
        rotated_vertices = []
        for vertex in self.vertices:
            rotated = vertex.rotate(self.angle)
            world_pos = Vector2D(
                self.center.x + rotated.x,
                self.center.y + rotated.y
            )
            rotated_vertices.append(world_pos)
        return rotated_vertices
    
    def get_walls(self):
        """Get wall segments (excluding missing wall)"""
        vertices = self.get_rotated_vertices()
        walls = []
        
        for i in range(6):
            if self.missing_wall is not None and i == self.missing_wall:
                continue
            
            start = vertices[i]
            end = vertices[(i + 1) % 6]
            walls.append((start, end))
        
        return walls
    
    def check_collision(self, ball: Ball):
        """Check collision between ball and hexagon walls"""
        walls = self.get_walls()
        
        for wall_start, wall_end in walls:
            # Vector from wall start to end
            wall_vector = wall_end - wall_start
            wall_length = wall_vector.magnitude()
            
            if wall_length == 0:
                continue
            
            wall_normal = wall_vector.normalize()
            
            # Vector from wall start to ball center
            to_ball = ball.position - wall_start
            
            # Project ball position onto wall
            projection = to_ball.dot(wall_normal)
            projection = max(0, min(projection, wall_length))
            
            # Closest point on wall to ball
            closest_point = wall_start + wall_normal * projection
            
            # Distance from ball to wall
            distance_vector = ball.position - closest_point
            distance = distance_vector.magnitude()
            
            # Check collision
            if distance < ball.radius:
                # Calculate penetration depth
                penetration = ball.radius - distance
                
                if distance > 0:
                    # Normal vector pointing away from wall
                    collision_normal = distance_vector.normalize()
                else:
                    # If ball is exactly on the wall, use perpendicular to wall
                    collision_normal = Vector2D(-wall_normal.y, wall_normal.x)
                
                # Move ball out of wall
                ball.position = ball.position + collision_normal * penetration
                
                # Calculate relative velocity at collision point
                relative_velocity = ball.velocity
                
                # Calculate velocity component along normal
                velocity_along_normal = relative_velocity.dot(collision_normal)
                
                # Only resolve if velocities are separating
                if velocity_along_normal < 0:
                    # Calculate impulse
                    impulse = -(1 + self.config.BOUNCE_DAMPING) * velocity_along_normal
                    
                    # Apply impulse to ball
                    ball.velocity = ball.velocity + collision_normal * impulse
                    
                    # Add some angular momentum based on collision
                    tangent_velocity = relative_velocity - collision_normal * velocity_along_normal
                    ball.angular_velocity += tangent_velocity.magnitude() * 0.1
                    
                    # Apply friction
                    ball.velocity = ball.velocity * self.config.FRICTION
    
    def draw(self, screen: pygame.Surface):
        """Draw the hexagon"""
        vertices = self.get_rotated_vertices()
        walls = self.get_walls()
        
        # Draw walls
        for wall_start, wall_end in walls:
            pygame.draw.line(screen, self.color, 
                           wall_start.to_tuple(), wall_end.to_tuple(), 
                           self.config.WALL_THICKNESS)
        
        # Draw missing wall indicator (dashed line)
        if self.missing_wall is not None:
            vertices_list = self.get_rotated_vertices()
            start = vertices_list[self.missing_wall]
            end = vertices_list[(self.missing_wall + 1) % 6]
            
            # Draw dashed line
            dash_length = 10
            wall_vector = end - start
            wall_length = wall_vector.magnitude()
            num_dashes = int(wall_length / (dash_length * 2))
            
            for i in range(num_dashes):
                dash_start = start + wall_vector * (i * 2 * dash_length / wall_length)
                dash_end = start + wall_vector * ((i * 2 + 1) * dash_length / wall_length)
                pygame.draw.line(screen, 
                               tuple(c // 3 for c in self.color),  # Darker color
                               dash_start.to_tuple(), dash_end.to_tuple(), 1)

class BouncingBallSimulation:
    """Main simulation class"""
    def __init__(self):
        self.config = SimulationConfig()
        self.screen = pygame.display.set_mode((self.config.WIDTH, self.config.HEIGHT))
        pygame.display.set_caption("Bouncing Balls in Nested Rotating Hexagons")
        self.clock = pygame.time.Clock()
        
        # Initialize hexagons
        self.hexagons = []
        center = Vector2D(self.config.WIDTH // 2, self.config.HEIGHT // 2)
        
        for i in range(self.config.NUM_HEXAGONS):
            missing_wall = None
            if i < self.config.NUM_HEXAGONS - 1:  # All except outermost
                missing_wall = random.randint(0, 5)
            
            hexagon = Hexagon(
                center, 
                self.config.HEXAGON_SIZES[i],
                self.config.ROTATION_SPEEDS[i],
                self.config.HEXAGON_COLORS[i],
                self.config,
                missing_wall
            )
            self.hexagons.append(hexagon)
        
        # Initialize balls in innermost hexagon
        self.balls = []
        inner_radius = self.config.HEXAGON_SIZES[0] - 20
        
        for i in range(self.config.NUM_BALLS):
            # Random position within innermost hexagon
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(0, inner_radius * 0.8)
            
            x = center.x + distance * math.cos(angle)
            y = center.y + distance * math.sin(angle)
            
            ball = Ball(x, y, self.config.BALL_COLORS[i], 
                       self.config.BALL_RADIUS, self.config)
            self.balls.append(ball)
    
    def handle_events(self):
        """Handle pygame events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                elif event.key == pygame.K_r:
                    # Reset simulation
                    self.__init__()
                elif event.key == pygame.K_g:
                    # Adjust gravity
                    keys = pygame.key.get_pressed()
                    if keys[pygame.K_LSHIFT]:
                        self.config.GRAVITY = max(0, self.config.GRAVITY - 0.1)
                    else:
                        self.config.GRAVITY += 0.1
                elif event.key == pygame.K_f:
                    # Adjust friction
                    keys = pygame.key.get_pressed()
                    if keys[pygame.K_LSHIFT]:
                        self.config.FRICTION = max(0.9, self.config.FRICTION - 0.01)
                    else:
                        self.config.FRICTION = min(1.0, self.config.FRICTION + 0.01)
        
        return True
    
    def update(self):
        """Update simulation"""
        # Update hexagons
        for hexagon in self.hexagons:
            hexagon.update()
        
        # Update balls
        for ball in self.balls:
            ball.update()
            
            # Check collisions with all hexagons
            for hexagon in self.hexagons:
                hexagon.check_collision(ball)
    
    def draw(self):
        """Draw simulation"""
        self.screen.fill(self.config.BACKGROUND_COLOR)
        
        # Draw hexagons (outermost first)
        for hexagon in reversed(self.hexagons):
            hexagon.draw(self.screen)
        
        # Draw balls
        for ball in self.balls:
            ball.draw(self.screen)
        
        # Draw UI information
        font = pygame.font.Font(None, 36)
        info_text = [
            f"Gravity: {self.config.GRAVITY:.2f} (G/Shift+G to adjust)",
            f"Friction: {self.config.FRICTION:.3f} (F/Shift+F to adjust)",
            "R - Reset simulation",
            "ESC - Exit"
        ]
        
        for i, text in enumerate(info_text):
            surface = font.render(text, True, (255, 255, 255))
            self.screen.blit(surface, (10, 10 + i * 30))
        
        pygame.display.flip()
    
    def run(self):
        """Main simulation loop"""
        running = True
        
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(self.config.FPS)
        
        pygame.quit()

if __name__ == "__main__":
    # Create and run simulation
    simulation = BouncingBallSimulation()
    simulation.run()
