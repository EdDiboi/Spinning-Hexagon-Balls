import pygame
import math
import random
import numpy as np
from dataclasses import dataclass
from typing import List, Tuple, Optional

# Initialize Pygame
pygame.init()

@dataclass
class SimulationParams:
    """Adjustable parameters for the simulation"""
    gravity: float = 500.0  # pixels/s²
    friction: float = 0.98  # velocity multiplier per frame
    ball_radius: float = 8.0
    num_hexagons: int = 4
    min_hexagon_radius: float = 80.0
    max_hexagon_radius: float = 300.0
    rotation_speed_base: float = 30.0  # degrees/s
    rotation_speed_variation: float = 20.0  # degrees/s
    wall_thickness: float = 4.0
    restitution: float = 0.8  # bounce energy retention

class Vector2D:
    """2D vector operations"""
    def __init__(self, x: float, y: float):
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
        return math.sqrt(self.x * self.x + self.y * self.y)
    
    def normalize(self):
        mag = self.magnitude()
        if mag == 0:
            return Vector2D(0, 0)
        return Vector2D(self.x / mag, self.y / mag)
    
    def rotate(self, angle_rad):
        cos_a = math.cos(angle_rad)
        sin_a = math.sin(angle_rad)
        return Vector2D(
            self.x * cos_a - self.y * sin_a,
            self.x * sin_a + self.y * cos_a
        )

class Ball:
    """Ball with physics properties"""
    def __init__(self, x: float, y: float, color: Tuple[int, int, int], 
                 params: SimulationParams):
        self.position = Vector2D(x, y)
        self.velocity = Vector2D(
            random.uniform(-100, 100), 
            random.uniform(-100, 100)
        )
        self.color = color
        self.radius = params.ball_radius
        self.mass = 1.0
        self.params = params
    
    def update(self, dt: float):
        """Update ball physics"""
        # Apply gravity
        gravity_force = Vector2D(0, self.params.gravity * self.mass)
        acceleration = gravity_force * (1.0 / self.mass)
        
        # Update velocity and position
        self.velocity = self.velocity + acceleration * dt
        self.velocity = self.velocity * self.params.friction
        self.position = self.position + self.velocity * dt
    
    def draw(self, surface):
        """Draw the ball"""
        pygame.draw.circle(
            surface, 
            self.color, 
            (int(self.position.x), int(self.position.y)), 
            int(self.radius)
        )
        # Add a highlight for visual appeal
        highlight_pos = (
            int(self.position.x - self.radius * 0.3),
            int(self.position.y - self.radius * 0.3)
        )
        pygame.draw.circle(
            surface, 
            (255, 255, 255), 
            highlight_pos, 
            int(self.radius * 0.3)
        )

class Wall:
    """Wall segment with collision detection"""
    def __init__(self, start: Vector2D, end: Vector2D):
        self.start = start
        self.end = end
        self.normal = self._calculate_normal()
    
    def _calculate_normal(self):
        """Calculate wall normal vector"""
        direction = self.end - self.start
        normal = Vector2D(-direction.y, direction.x).normalize()
        return normal
    
    def get_rotated_wall(self, center: Vector2D, angle_rad: float):
        """Get wall position after rotation around center"""
        start_relative = self.start - center
        end_relative = self.end - center
        
        rotated_start = start_relative.rotate(angle_rad) + center
        rotated_end = end_relative.rotate(angle_rad) + center
        
        return Wall(rotated_start, rotated_end)
    
    def distance_to_point(self, point: Vector2D):
        """Calculate distance from point to wall"""
        wall_vec = self.end - self.start
        point_vec = point - self.start
        
        wall_length_sq = wall_vec.dot(wall_vec)
        if wall_length_sq == 0:
            return (point - self.start).magnitude()
        
        t = max(0, min(1, point_vec.dot(wall_vec) / wall_length_sq))
        projection = self.start + wall_vec * t
        return (point - projection).magnitude()
    
    def get_closest_point(self, point: Vector2D):
        """Get closest point on wall to given point"""
        wall_vec = self.end - self.start
        point_vec = point - self.start
        
        wall_length_sq = wall_vec.dot(wall_vec)
        if wall_length_sq == 0:
            return self.start
        
        t = max(0, min(1, point_vec.dot(wall_vec) / wall_length_sq))
        return self.start + wall_vec * t

class Hexagon:
    """Rotating hexagon with optional missing wall"""
    def __init__(self, center: Vector2D, radius: float, rotation_speed: float, 
                 has_missing_wall: bool, params: SimulationParams):
        self.center = center
        self.radius = radius
        self.rotation_speed = rotation_speed  # degrees per second
        self.current_rotation = 0.0  # current rotation in radians
        self.has_missing_wall = has_missing_wall
        self.missing_wall_index = random.randint(0, 5) if has_missing_wall else -1
        self.params = params
        self.walls = self._create_walls()
    
    def _create_walls(self):
        """Create hexagon walls"""
        walls = []
        for i in range(6):
            if self.has_missing_wall and i == self.missing_wall_index:
                continue  # Skip this wall (missing wall)
            
            angle1 = i * math.pi / 3
            angle2 = (i + 1) * math.pi / 3
            
            start = Vector2D(
                self.center.x + self.radius * math.cos(angle1),
                self.center.y + self.radius * math.sin(angle1)
            )
            end = Vector2D(
                self.center.x + self.radius * math.cos(angle2),
                self.center.y + self.radius * math.sin(angle2)
            )
            
            walls.append(Wall(start, end))
        
        return walls
    
    def update(self, dt: float):
        """Update hexagon rotation"""
        rotation_delta = math.radians(self.rotation_speed) * dt
        self.current_rotation += rotation_delta
    
    def get_rotated_walls(self):
        """Get walls with current rotation applied"""
        return [
            wall.get_rotated_wall(self.center, self.current_rotation) 
            for wall in self.walls
        ]
    
    def draw(self, surface):
        """Draw the hexagon"""
        rotated_walls = self.get_rotated_walls()
        
        for wall in rotated_walls:
            pygame.draw.line(
                surface,
                (100, 100, 255),
                (int(wall.start.x), int(wall.start.y)),
                (int(wall.end.x), int(wall.end.y)),
                int(self.params.wall_thickness)
            )
        
        # Draw missing wall indicator
        if self.has_missing_wall:
            angle = self.missing_wall_index * math.pi / 3 + self.current_rotation
            gap_start_angle = angle - 0.1
            gap_end_angle = angle + math.pi / 3 + 0.1
            
            gap_start = Vector2D(
                self.center.x + self.radius * math.cos(gap_start_angle),
                self.center.y + self.radius * math.sin(gap_start_angle)
            )
            gap_end = Vector2D(
                self.center.x + self.radius * math.cos(gap_end_angle),
                self.center.y + self.radius * math.sin(gap_end_angle)
            )
            
            # Draw gap indicators
            pygame.draw.circle(surface, (255, 100, 100), 
                             (int(gap_start.x), int(gap_start.y)), 3)
            pygame.draw.circle(surface, (255, 100, 100), 
                             (int(gap_end.x), int(gap_end.y)), 3)

class CollisionHandler:
    """Handle ball-wall collisions with physics"""
    @staticmethod
    def handle_ball_wall_collision(ball: Ball, wall: Wall, 
                                   wall_velocity: Vector2D = Vector2D(0, 0)):
        """Handle collision between ball and wall"""
        distance = wall.distance_to_point(ball.position)
        
        if distance <= ball.radius:
            # Get collision point and normal
            closest_point = wall.get_closest_point(ball.position)
            collision_normal = (ball.position - closest_point).normalize()
            
            # Separate ball from wall
            overlap = ball.radius - distance
            ball.position = ball.position + collision_normal * overlap
            
            # Calculate relative velocity
            relative_velocity = ball.velocity - wall_velocity
            
            # Calculate collision response
            velocity_along_normal = relative_velocity.dot(collision_normal)
            
            if velocity_along_normal > 0:
                return  # Objects separating
            
            # Calculate restitution
            restitution = ball.params.restitution
            
            # Calculate impulse scalar
            impulse_scalar = -(1 + restitution) * velocity_along_normal
            impulse_scalar /= (1 / ball.mass)  # Assume wall has infinite mass
            
            # Apply impulse
            impulse = collision_normal * impulse_scalar
            ball.velocity = ball.velocity + impulse * (1 / ball.mass)

class PhysicsSimulation:
    """Main simulation class"""
    def __init__(self, width: int, height: int, params: SimulationParams):
        self.width = width
        self.height = height
        self.params = params
        self.center = Vector2D(width / 2, height / 2)
        
        # Create balls
        self.balls = self._create_balls()
        
        # Create hexagons
        self.hexagons = self._create_hexagons()
        
        # Collision handler
        self.collision_handler = CollisionHandler()
    
    def _create_balls(self):
        """Create balls starting in innermost hexagon"""
        colors = [
            (255, 100, 100),  # Red
            (100, 255, 100),  # Green
            (100, 100, 255),  # Blue
            (255, 255, 100),  # Yellow
            (255, 100, 255),  # Magenta
        ]
        
        balls = []
        inner_radius = self.params.min_hexagon_radius * 0.6
        
        for i in range(5):
            angle = i * 2 * math.pi / 5
            x = self.center.x + inner_radius * math.cos(angle) * 0.5
            y = self.center.y + inner_radius * math.sin(angle) * 0.5
            
            balls.append(Ball(x, y, colors[i], self.params))
        
        return balls
    
    def _create_hexagons(self):
        """Create nested hexagons"""
        hexagons = []
        
        for i in range(self.params.num_hexagons):
            # Calculate radius
            t = i / (self.params.num_hexagons - 1) if self.params.num_hexagons > 1 else 0
            radius = (
                self.params.min_hexagon_radius + 
                t * (self.params.max_hexagon_radius - self.params.min_hexagon_radius)
            )
            
            # Calculate rotation speed
            base_speed = self.params.rotation_speed_base
            variation = self.params.rotation_speed_variation
            rotation_speed = base_speed + random.uniform(-variation, variation)
            
            # Outermost hexagon has no missing wall
            has_missing_wall = i < self.params.num_hexagons - 1
            
            hexagons.append(Hexagon(
                self.center, radius, rotation_speed, has_missing_wall, self.params
            ))
        
        return hexagons
    
    def update(self, dt: float):
        """Update simulation"""
        # Update hexagons
        for hexagon in self.hexagons:
            hexagon.update(dt)
        
        # Update balls
        for ball in self.balls:
            ball.update(dt)
        
        # Handle collisions
        self._handle_collisions()
    
    def _handle_collisions(self):
        """Handle all collisions"""
        # Ball-wall collisions
        for ball in self.balls:
            for hexagon in self.hexagons:
                rotated_walls = hexagon.get_rotated_walls()
                
                for wall in rotated_walls:
                    # Calculate wall velocity due to rotation
                    wall_center = (wall.start + wall.end) * 0.5
                    radius_to_wall = (wall_center - hexagon.center).magnitude()
                    angular_velocity = math.radians(hexagon.rotation_speed)
                    wall_speed = radius_to_wall * angular_velocity
                    
                    # Wall velocity direction (perpendicular to radius)
                    radius_direction = (wall_center - hexagon.center).normalize()
                    wall_velocity_direction = Vector2D(-radius_direction.y, radius_direction.x)
                    wall_velocity = wall_velocity_direction * wall_speed
                    
                    self.collision_handler.handle_ball_wall_collision(
                        ball, wall, wall_velocity
                    )
        
        # Ball-ball collisions
        for i in range(len(self.balls)):
            for j in range(i + 1, len(self.balls)):
                self._handle_ball_ball_collision(self.balls[i], self.balls[j])
    
    def _handle_ball_ball_collision(self, ball1: Ball, ball2: Ball):
        """Handle collision between two balls"""
        distance_vec = ball2.position - ball1.position
        distance = distance_vec.magnitude()
        
        if distance < ball1.radius + ball2.radius and distance > 0:
            # Normalize collision vector
            collision_normal = distance_vec.normalize()
            
            # Separate balls
            overlap = ball1.radius + ball2.radius - distance
            separation = collision_normal * (overlap / 2)
            ball1.position = ball1.position - separation
            ball2.position = ball2.position + separation
            
            # Calculate relative velocity
            relative_velocity = ball2.velocity - ball1.velocity
            velocity_along_normal = relative_velocity.dot(collision_normal)
            
            if velocity_along_normal > 0:
                return  # Balls separating
            
            # Calculate collision response
            restitution = self.params.restitution
            impulse_scalar = -(1 + restitution) * velocity_along_normal
            impulse_scalar /= (1 / ball1.mass + 1 / ball2.mass)
            
            impulse = collision_normal * impulse_scalar
            
            ball1.velocity = ball1.velocity - impulse * (1 / ball1.mass)
            ball2.velocity = ball2.velocity + impulse * (1 / ball2.mass)
    
    def draw(self, surface):
        """Draw the simulation"""
        # Clear screen
        surface.fill((20, 20, 40))
        
        # Draw hexagons (from outer to inner for proper layering)
        for hexagon in reversed(self.hexagons):
            hexagon.draw(surface)
        
        # Draw balls
        for ball in self.balls:
            ball.draw(surface)

def main():
    """Main function"""
    # Simulation parameters (easily adjustable)
    params = SimulationParams(
        gravity=300.0,
        friction=0.995,
        ball_radius=10.0,
        num_hexagons=5,
        min_hexagon_radius=60.0,
        max_hexagon_radius=280.0,
        rotation_speed_base=25.0,
        rotation_speed_variation=15.0,
        wall_thickness=3.0,
        restitution=0.85
    )
    
    # Initialize display
    width, height = 800, 600
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption("Nested Rotating Hexagons Ball Simulation")
    clock = pygame.time.Clock()
    
    # Create simulation
    simulation = PhysicsSimulation(width, height, params)
    
    # Control variables
    running = True
    paused = False
    
    print("Controls:")
    print("SPACE - Pause/Resume")
    print("R - Reset simulation")
    print("ESC - Exit")
    
    while running:
        dt = clock.tick(60) / 1000.0  # Delta time in seconds
        
        # Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_r:
                    simulation = PhysicsSimulation(width, height, params)
                elif event.key == pygame.K_ESCAPE:
                    running = False
        
        # Update simulation
        if not paused:
            simulation.update(dt)
        
        # Draw
        simulation.draw(screen)
        
        # Show pause indicator
        if paused:
            font = pygame.font.Font(None, 36)
            pause_text = font.render("PAUSED", True, (255, 255, 255))
            screen.blit(pause_text, (width // 2 - 50, 50))
        
        pygame.display.flip()
    
    pygame.quit()

if __name__ == "__main__":
    main()