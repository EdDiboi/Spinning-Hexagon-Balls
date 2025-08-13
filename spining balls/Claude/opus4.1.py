import pygame
import math
import random
from dataclasses import dataclass
from typing import List, Tuple, Optional

# Initialize Pygame
pygame.init()

# Adjustable Parameters
class SimParams:
    # Display
    SCREEN_WIDTH = 1000
    SCREEN_HEIGHT = 800
    FPS = 60
    
    # Physics
    GRAVITY = 300.0  # pixels/second^2
    FRICTION = 0.98  # velocity damping factor
    WALL_FRICTION = 0.85  # friction when sliding along walls
    RESTITUTION = 0.7  # bounciness (0=no bounce, 1=perfect bounce)
    
    # Hexagons
    NUM_HEXAGONS = 4
    HEXAGON_SIZES = [100, 160, 230, 310]  # radius of each hexagon
    ROTATION_SPEEDS = [0.5, -0.3, 0.4, -0.2]  # radians per second
    
    # Balls
    BALL_RADIUS = 8
    NUM_BALLS = 5
    BALL_COLORS = [
        (255, 100, 100),  # Red
        (100, 255, 100),  # Green
        (100, 100, 255),  # Blue
        (255, 255, 100),  # Yellow
        (255, 100, 255),  # Magenta
    ]

# 2D Vector class (since we can't use numpy)
class Vec2:
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
    
    def __add__(self, other):
        return Vec2(self.x + other.x, self.y + other.y)
    
    def __sub__(self, other):
        return Vec2(self.x - other.x, self.y - other.y)
    
    def __mul__(self, scalar):
        return Vec2(self.x * scalar, self.y * scalar)
    
    def __rmul__(self, scalar):
        return self.__mul__(scalar)
    
    def __truediv__(self, scalar):
        return Vec2(self.x / scalar, self.y / scalar)
    
    def dot(self, other):
        return self.x * other.x + self.y * other.y
    
    def length(self):
        return math.sqrt(self.x * self.x + self.y * self.y)
    
    def normalized(self):
        l = self.length()
        if l > 0:
            return Vec2(self.x / l, self.y / l)
        return Vec2(0, 0)
    
    def rotate(self, angle):
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        return Vec2(
            self.x * cos_a - self.y * sin_a,
            self.x * sin_a + self.y * cos_a
        )
    
    def perpendicular(self):
        return Vec2(-self.y, self.x)

@dataclass
class Ball:
    pos: Vec2
    vel: Vec2
    color: Tuple[int, int, int]
    radius: float
    mass: float = 1.0
    
    def update(self, dt: float, params: SimParams):
        # Apply gravity
        self.vel.y += params.GRAVITY * dt
        
        # Apply friction (air resistance)
        self.vel = self.vel * params.FRICTION
        
        # Update position
        self.pos = self.pos + self.vel * dt

class Wall:
    def __init__(self, start: Vec2, end: Vec2):
        self.start = start
        self.end = end
        self.normal = (end - start).perpendicular().normalized()
    
    def distance_to_point(self, point: Vec2) -> Tuple[float, Vec2]:
        """Return distance and closest point on wall segment"""
        wall_vec = self.end - self.start
        wall_len = wall_vec.length()
        if wall_len == 0:
            return (point - self.start).length(), self.start
        
        wall_dir = wall_vec / wall_len
        t = max(0, min(wall_len, (point - self.start).dot(wall_dir)))
        closest = self.start + wall_dir * t
        return (point - closest).length(), closest

class Hexagon:
    def __init__(self, radius: float, rotation_speed: float, missing_wall: Optional[int] = None):
        self.radius = radius
        self.rotation = 0.0
        self.rotation_speed = rotation_speed
        self.missing_wall = missing_wall
        self.walls: List[Wall] = []
        self.update_walls()
    
    def update_walls(self):
        """Generate hexagon walls based on current rotation"""
        self.walls = []
        vertices = []
        
        # Generate hexagon vertices
        for i in range(6):
            angle = self.rotation + (i * math.pi * 2 / 6)
            x = self.radius * math.cos(angle)
            y = self.radius * math.sin(angle)
            vertices.append(Vec2(x, y))
        
        # Create walls (skip missing wall if specified)
        for i in range(6):
            if self.missing_wall is None or i != self.missing_wall:
                self.walls.append(Wall(vertices[i], vertices[(i + 1) % 6]))
    
    def update(self, dt: float):
        self.rotation += self.rotation_speed * dt
        self.update_walls()
    
    def check_collision(self, ball: Ball, center: Vec2) -> Optional[Tuple[Vec2, Vec2, Vec2]]:
        """Check if ball collides with any wall, return (wall_normal, collision_point, wall_velocity)"""
        ball_world_pos = center + ball.pos
        
        for wall in self.walls:
            wall_start = center + wall.start
            wall_end = center + wall.end
            
            # Create temporary wall in world space
            temp_wall = Wall(wall_start, wall_end)
            dist, closest = temp_wall.distance_to_point(ball_world_pos)
            
            if dist < ball.radius:
                # Calculate wall velocity at collision point
                local_point = closest - center
                tangential_vel = Vec2(-local_point.y, local_point.x) * self.rotation_speed
                
                return temp_wall.normal, closest, tangential_vel
        
        return None

class Simulation:
    def __init__(self, params: SimParams):
        self.params = params
        self.screen = pygame.display.set_mode((params.SCREEN_WIDTH, params.SCREEN_HEIGHT))
        pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")
        self.clock = pygame.time.Clock()
        self.center = Vec2(params.SCREEN_WIDTH // 2, params.SCREEN_HEIGHT // 2)
        
        # Create hexagons (all but outermost have missing walls)
        self.hexagons = []
        for i in range(params.NUM_HEXAGONS):
            missing_wall = random.randint(0, 5) if i < params.NUM_HEXAGONS - 1 else None
            hexagon = Hexagon(
                params.HEXAGON_SIZES[i],
                params.ROTATION_SPEEDS[i],
                missing_wall
            )
            self.hexagons.append(hexagon)
        
        # Create balls (start in innermost hexagon)
        self.balls = []
        inner_radius = params.HEXAGON_SIZES[0] - params.BALL_RADIUS * 2
        for i in range(params.NUM_BALLS):
            angle = random.uniform(0, 2 * math.pi)
            dist = random.uniform(0, inner_radius * 0.7)
            pos = Vec2(
                dist * math.cos(angle),
                dist * math.sin(angle)
            )
            vel = Vec2(
                random.uniform(-100, 100),
                random.uniform(-100, 100)
            )
            ball = Ball(
                pos=pos,
                vel=vel,
                color=params.BALL_COLORS[i],
                radius=params.BALL_RADIUS
            )
            self.balls.append(ball)
        
        self.running = True
        self.paused = False
    
    def handle_collision(self, ball: Ball, normal: Vec2, collision_point: Vec2, wall_velocity: Vec2):
        """Handle collision between ball and wall with angular momentum transfer"""
        # Relative velocity (ball velocity relative to wall)
        rel_vel = ball.vel - wall_velocity
        
        # Velocity component along normal
        vel_along_normal = rel_vel.dot(normal)
        
        # Don't resolve if velocities are separating
        if vel_along_normal > 0:
            return
        
        # Apply restitution for bounce
        j = -(1 + self.params.RESTITUTION) * vel_along_normal
        
        # Apply impulse
        impulse = normal * j
        ball.vel = ball.vel + impulse
        
        # Add wall velocity influence (angular momentum transfer)
        ball.vel = ball.vel + wall_velocity * 0.3
        
        # Apply wall friction to tangential component
        tangent = Vec2(-normal.y, normal.x)
        tangential_vel = rel_vel.dot(tangent)
        ball.vel = ball.vel - tangent * (tangential_vel * (1 - self.params.WALL_FRICTION))
        
        # Push ball out of wall
        ball_world_pos = self.center + ball.pos
        penetration = ball.radius - (ball_world_pos - collision_point).length()
        if penetration > 0:
            ball.pos = ball.pos + normal * (penetration + 0.1)
    
    def check_ball_ball_collision(self, ball1: Ball, ball2: Ball):
        """Check and resolve collision between two balls"""
        diff = ball2.pos - ball1.pos
        dist = diff.length()
        min_dist = ball1.radius + ball2.radius
        
        if dist < min_dist and dist > 0:
            # Collision detected
            normal = diff.normalized()
            
            # Relative velocity
            rel_vel = ball2.vel - ball1.vel
            vel_along_normal = rel_vel.dot(normal)
            
            # Don't resolve if velocities are separating
            if vel_along_normal > 0:
                return
            
            # Apply restitution
            j = -(1 + self.params.RESTITUTION) * vel_along_normal
            j /= (1/ball1.mass + 1/ball2.mass)
            
            # Apply impulse
            impulse = normal * j
            ball1.vel = ball1.vel - impulse / ball1.mass
            ball2.vel = ball2.vel + impulse / ball2.mass
            
            # Separate balls
            overlap = min_dist - dist
            separation = normal * (overlap / 2 + 0.1)
            ball1.pos = ball1.pos - separation
            ball2.pos = ball2.pos + separation
    
    def update(self, dt: float):
        if self.paused:
            return
        
        # Update hexagons
        for hexagon in self.hexagons:
            hexagon.update(dt)
        
        # Update balls
        for ball in self.balls:
            ball.update(dt, self.params)
            
            # Check collision with each hexagon
            for hexagon in self.hexagons:
                collision = hexagon.check_collision(ball, self.center)
                if collision:
                    normal, collision_point, wall_velocity = collision
                    self.handle_collision(ball, normal, collision_point, wall_velocity)
        
        # Check ball-ball collisions
        for i in range(len(self.balls)):
            for j in range(i + 1, len(self.balls)):
                self.check_ball_ball_collision(self.balls[i], self.balls[j])
    
    def draw(self):
        self.screen.fill((20, 20, 30))  # Dark background
        
        # Draw hexagons
        for i, hexagon in enumerate(self.hexagons):
            color = (100 - i * 20, 100 - i * 20, 150 - i * 20)
            for wall in hexagon.walls:
                start = (
                    int(self.center.x + wall.start.x),
                    int(self.center.y + wall.start.y)
                )
                end = (
                    int(self.center.x + wall.end.x),
                    int(self.center.y + wall.end.y)
                )
                pygame.draw.line(self.screen, color, start, end, 2)
            
            # Highlight missing wall area with dotted line
            if hexagon.missing_wall is not None:
                vertices = []
                for j in range(6):
                    angle = hexagon.rotation + (j * math.pi * 2 / 6)
                    x = self.center.x + hexagon.radius * math.cos(angle)
                    y = self.center.y + hexagon.radius * math.sin(angle)
                    vertices.append((x, y))
                
                # Draw dotted line for missing wall
                start_idx = hexagon.missing_wall
                end_idx = (hexagon.missing_wall + 1) % 6
                steps = 10
                for step in range(0, steps, 2):
                    t1 = step / steps
                    t2 = min((step + 1) / steps, 1.0)
                    p1 = (
                        vertices[start_idx][0] * (1-t1) + vertices[end_idx][0] * t1,
                        vertices[start_idx][1] * (1-t1) + vertices[end_idx][1] * t1
                    )
                    p2 = (
                        vertices[start_idx][0] * (1-t2) + vertices[end_idx][0] * t2,
                        vertices[start_idx][1] * (1-t2) + vertices[end_idx][1] * t2
                    )
                    pygame.draw.line(self.screen, (50, 50, 70), p1, p2, 1)
        
        # Draw balls
        for ball in self.balls:
            pos = (
                int(self.center.x + ball.pos.x),
                int(self.center.y + ball.pos.y)
            )
            pygame.draw.circle(self.screen, ball.color, pos, int(ball.radius))
            # Add highlight
            highlight_pos = (pos[0] - 3, pos[1] - 3)
            pygame.draw.circle(self.screen, (255, 255, 255), highlight_pos, 3)
        
        # Draw UI text
        font = pygame.font.Font(None, 24)
        texts = [
            "Controls:",
            "SPACE - Pause/Resume",
            "R - Reset",
            "G - Toggle Gravity",
            "ESC - Exit",
            f"Gravity: {self.params.GRAVITY:.0f}",
            f"FPS: {self.clock.get_fps():.0f}"
        ]
        for i, text in enumerate(texts):
            color = (200, 200, 200) if i < 5 else (150, 150, 150)
            text_surface = font.render(text, True, color)
            self.screen.blit(text_surface, (10, 10 + i * 25))
        
        pygame.display.flip()
    
    def reset(self):
        """Reset the simulation"""
        # Recreate balls
        self.balls = []
        inner_radius = self.params.HEXAGON_SIZES[0] - self.params.BALL_RADIUS * 2
        for i in range(self.params.NUM_BALLS):
            angle = random.uniform(0, 2 * math.pi)
            dist = random.uniform(0, inner_radius * 0.7)
            pos = Vec2(
                dist * math.cos(angle),
                dist * math.sin(angle)
            )
            vel = Vec2(
                random.uniform(-100, 100),
                random.uniform(-100, 100)
            )
            ball = Ball(
                pos=pos,
                vel=vel,
                color=self.params.BALL_COLORS[i],
                radius=self.params.BALL_RADIUS
            )
            self.balls.append(ball)
        
        # Reset hexagon rotations
        for hexagon in self.hexagons:
            hexagon.rotation = 0.0
    
    def run(self):
        while self.running:
            dt = self.clock.tick(self.params.FPS) / 1000.0  # Convert to seconds
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.running = False
                    elif event.key == pygame.K_SPACE:
                        self.paused = not self.paused
                    elif event.key == pygame.K_r:
                        self.reset()
                    elif event.key == pygame.K_g:
                        # Toggle gravity
                        self.params.GRAVITY = 0 if self.params.GRAVITY > 0 else 300
            
            self.update(dt)
            self.draw()
        
        pygame.quit()

def main():
    # Create simulation with default parameters
    params = SimParams()
    
    # You can modify parameters here for experimentation:
    # params.GRAVITY = 500
    # params.FRICTION = 0.95
    # params.ROTATION_SPEEDS = [0.8, -0.6, 0.5, -0.3]
    # params.HEXAGON_SIZES = [80, 140, 210, 290]
    
    sim = Simulation(params)
    sim.run()

if __name__ == "__main__":
    main()