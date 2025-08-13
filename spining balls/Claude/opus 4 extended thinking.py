import pygame
import math
import random
from dataclasses import dataclass
from typing import List, Tuple, Optional

# Initialize Pygame
pygame.init()

# Constants
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 800
FPS = 60

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 50, 50)
GREEN = (50, 255, 50)
BLUE = (50, 50, 255)
YELLOW = (255, 255, 50)
PURPLE = (255, 50, 255)
CYAN = (50, 255, 255)

# Adjustable parameters
GRAVITY = 300  # pixels/second^2
FRICTION = 0.99  # velocity multiplier per frame
WALL_DAMPING = 0.8  # energy retained after collision
BALL_RADIUS = 8
NUM_HEXAGONS = 4
BASE_HEXAGON_SIZE = 80  # radius of innermost hexagon
HEXAGON_SIZE_INCREMENT = 60  # how much bigger each outer hexagon is

# Rotation speeds (radians per second) for each hexagon
ROTATION_SPEEDS = [1.0, -0.7, 0.5, -0.3]  # Positive = clockwise

@dataclass
class Ball:
    x: float
    y: float
    vx: float
    vy: float
    color: Tuple[int, int, int]
    radius: float = BALL_RADIUS
    
    def update(self, dt: float):
        """Update ball position and apply physics"""
        # Apply gravity
        self.vy += GRAVITY * dt
        
        # Apply friction
        self.vx *= FRICTION
        self.vy *= FRICTION
        
        # Update position
        self.x += self.vx * dt
        self.y += self.vy * dt
    
    def draw(self, screen):
        """Draw the ball on the screen"""
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(screen, WHITE, (int(self.x), int(self.y)), self.radius, 1)

class Hexagon:
    def __init__(self, center_x: float, center_y: float, radius: float, 
                 rotation_speed: float, is_outermost: bool = False):
        self.center_x = center_x
        self.center_y = center_y
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.angle = 0.0
        self.is_outermost = is_outermost
        
        # Randomly select a wall to remove (0-5) if not outermost
        self.missing_wall = None if is_outermost else random.randint(0, 5)
    
    def update(self, dt: float):
        """Update hexagon rotation"""
        self.angle += self.rotation_speed * dt
    
    def get_vertices(self) -> List[Tuple[float, float]]:
        """Get the current positions of all hexagon vertices"""
        vertices = []
        for i in range(6):
            angle = self.angle + (i * math.pi / 3)
            x = self.center_x + self.radius * math.cos(angle)
            y = self.center_y + self.radius * math.sin(angle)
            vertices.append((x, y))
        return vertices
    
    def get_walls(self) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
        """Get all wall segments (excluding the missing wall if applicable)"""
        vertices = self.get_vertices()
        walls = []
        
        for i in range(6):
            # Skip the missing wall
            if self.missing_wall is not None and i == self.missing_wall:
                continue
            
            start = vertices[i]
            end = vertices[(i + 1) % 6]
            walls.append((start, end))
        
        return walls
    
    def draw(self, screen):
        """Draw the hexagon"""
        walls = self.get_walls()
        for start, end in walls:
            pygame.draw.line(screen, WHITE, start, end, 2)
        
        # Draw a faint outline for the missing wall
        if self.missing_wall is not None:
            vertices = self.get_vertices()
            start = vertices[self.missing_wall]
            end = vertices[(self.missing_wall + 1) % 6]
            pygame.draw.line(screen, (50, 50, 50), start, end, 1)

def point_to_line_distance(px: float, py: float, x1: float, y1: float, 
                          x2: float, y2: float) -> Tuple[float, float, float]:
    """Calculate distance from point to line segment and closest point"""
    # Vector from start to end of line
    dx = x2 - x1
    dy = y2 - y1
    
    # Vector from start of line to point
    px1 = px - x1
    py1 = py - y1
    
    # Calculate parameter t for closest point on line
    line_length_sq = dx * dx + dy * dy
    if line_length_sq == 0:
        return math.sqrt(px1 * px1 + py1 * py1), x1, y1
    
    t = max(0, min(1, (px1 * dx + py1 * dy) / line_length_sq))
    
    # Closest point on line segment
    closest_x = x1 + t * dx
    closest_y = y1 + t * dy
    
    # Distance to closest point
    dist_x = px - closest_x
    dist_y = py - closest_y
    distance = math.sqrt(dist_x * dist_x + dist_y * dist_y)
    
    return distance, closest_x, closest_y

def check_ball_wall_collision(ball: Ball, wall_start: Tuple[float, float], 
                             wall_end: Tuple[float, float], wall_velocity: Tuple[float, float]) -> bool:
    """Check and handle collision between ball and wall"""
    distance, closest_x, closest_y = point_to_line_distance(
        ball.x, ball.y, wall_start[0], wall_start[1], wall_end[0], wall_end[1]
    )
    
    if distance < ball.radius:
        # Calculate normal vector (pointing away from wall)
        if distance > 0:
            normal_x = (ball.x - closest_x) / distance
            normal_y = (ball.y - closest_y) / distance
        else:
            # Ball center exactly on line, use perpendicular
            dx = wall_end[0] - wall_start[0]
            dy = wall_end[1] - wall_start[1]
            length = math.sqrt(dx * dx + dy * dy)
            normal_x = -dy / length
            normal_y = dx / length
        
        # Push ball out of wall
        overlap = ball.radius - distance
        ball.x += normal_x * overlap
        ball.y += normal_y * overlap
        
        # Calculate relative velocity (ball velocity minus wall velocity at contact point)
        rel_vx = ball.vx - wall_velocity[0]
        rel_vy = ball.vy - wall_velocity[1]
        
        # Calculate velocity component along normal
        vel_along_normal = rel_vx * normal_x + rel_vy * normal_y
        
        # Only resolve if moving towards wall
        if vel_along_normal < 0:
            # Apply impulse to reverse velocity along normal
            impulse = -2 * vel_along_normal * WALL_DAMPING
            ball.vx += impulse * normal_x
            ball.vy += impulse * normal_y
            
            # Add wall velocity to ball (momentum transfer from rotating wall)
            ball.vx += wall_velocity[0] * 0.2
            ball.vy += wall_velocity[1] * 0.2
            
            return True
    
    return False

def get_wall_velocity(hexagon: Hexagon, wall_index: int) -> Tuple[float, float]:
    """Calculate velocity of a wall point due to hexagon rotation"""
    vertices = hexagon.get_vertices()
    wall_start = vertices[wall_index]
    wall_end = vertices[(wall_index + 1) % 6]
    
    # Midpoint of wall
    mid_x = (wall_start[0] + wall_end[0]) / 2
    mid_y = (wall_start[1] + wall_end[1]) / 2
    
    # Distance from center
    dx = mid_x - hexagon.center_x
    dy = mid_y - hexagon.center_y
    
    # Velocity is perpendicular to radius, scaled by angular velocity
    vx = -dy * hexagon.rotation_speed
    vy = dx * hexagon.rotation_speed
    
    return vx, vy

def main():
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Balls in Rotating Hexagons")
    clock = pygame.time.Clock()
    
    # Create hexagons (from innermost to outermost)
    hexagons = []
    for i in range(NUM_HEXAGONS):
        radius = BASE_HEXAGON_SIZE + i * HEXAGON_SIZE_INCREMENT
        rotation_speed = ROTATION_SPEEDS[i] if i < len(ROTATION_SPEEDS) else 0.5
        is_outermost = (i == NUM_HEXAGONS - 1)
        hexagon = Hexagon(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, radius, 
                         rotation_speed, is_outermost)
        hexagons.append(hexagon)
    
    # Create balls starting in innermost hexagon
    balls = []
    colors = [RED, GREEN, BLUE, YELLOW, PURPLE]
    center_x = SCREEN_WIDTH // 2
    center_y = SCREEN_HEIGHT // 2
    
    for i, color in enumerate(colors):
        # Place balls in a small circle within innermost hexagon
        angle = i * 2 * math.pi / len(colors)
        x = center_x + 30 * math.cos(angle)
        y = center_y + 30 * math.sin(angle)
        # Give each ball a small random initial velocity
        vx = random.uniform(-50, 50)
        vy = random.uniform(-50, 50)
        balls.append(Ball(x, y, vx, vy, color))
    
    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0  # Convert to seconds
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    # Reset balls to center
                    for i, ball in enumerate(balls):
                        angle = i * 2 * math.pi / len(balls)
                        ball.x = center_x + 30 * math.cos(angle)
                        ball.y = center_y + 30 * math.sin(angle)
                        ball.vx = random.uniform(-50, 50)
                        ball.vy = random.uniform(-50, 50)
                elif event.key == pygame.K_UP:
                    # Increase gravity
                    globals()['GRAVITY'] += 50
                    print(f"Gravity: {GRAVITY}")
                elif event.key == pygame.K_DOWN:
                    # Decrease gravity
                    globals()['GRAVITY'] = max(0, GRAVITY - 50)
                    print(f"Gravity: {GRAVITY}")
        
        # Update
        for hexagon in hexagons:
            hexagon.update(dt)
        
        for ball in balls:
            ball.update(dt)
            
            # Check collisions with all hexagon walls
            for h_idx, hexagon in enumerate(hexagons):
                walls = hexagon.get_walls()
                vertices = hexagon.get_vertices()
                
                wall_indices = []
                if hexagon.missing_wall is None:
                    wall_indices = list(range(6))
                else:
                    wall_indices = [i for i in range(6) if i != hexagon.missing_wall]
                
                for wall_idx in wall_indices:
                    wall_start = vertices[wall_idx]
                    wall_end = vertices[(wall_idx + 1) % 6]
                    wall_vel = get_wall_velocity(hexagon, wall_idx)
                    
                    check_ball_wall_collision(ball, wall_start, wall_end, wall_vel)
        
        # Draw
        screen.fill(BLACK)
        
        # Draw hexagons
        for hexagon in hexagons:
            hexagon.draw(screen)
        
        # Draw balls
        for ball in balls:
            ball.draw(screen)
        
        # Draw instructions
        font = pygame.font.Font(None, 24)
        instructions = [
            "SPACE: Reset balls",
            "UP/DOWN: Adjust gravity",
            f"Gravity: {GRAVITY}"
        ]
        for i, text in enumerate(instructions):
            surface = font.render(text, True, WHITE)
            screen.blit(surface, (10, 10 + i * 25))
        
        pygame.display.flip()
    
    pygame.quit()

if __name__ == "__main__":
    main()