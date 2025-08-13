import pygame
import math
import random
import colorsys

# Initialize Pygame
pygame.init()

class Ball:
    def __init__(self, x, y, radius, color, mass=1.0):
        self.x = x
        self.y = y
        self.vx = random.uniform(-50, 50)
        self.vy = random.uniform(-50, 50)
        self.radius = radius
        self.color = color
        self.mass = mass
        self.angular_velocity = 0
        self.rotation = 0
        
    def update(self, dt, gravity, friction):
        # Apply gravity
        self.vy += gravity * dt
        
        # Apply friction
        friction_force = 1 - friction * dt
        self.vx *= friction_force
        self.vy *= friction_force
        
        # Update position
        self.x += self.vx * dt
        self.y += self.vy * dt
        
        # Update rotation based on movement
        speed = math.sqrt(self.vx**2 + self.vy**2)
        if speed > 0:
            self.angular_velocity = speed / self.radius
            self.rotation += self.angular_velocity * dt
    
    def draw(self, screen):
        # Draw ball with rotation indicator
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)
        
        # Draw rotation indicator line
        end_x = self.x + self.radius * 0.8 * math.cos(self.rotation)
        end_y = self.y + self.radius * 0.8 * math.sin(self.rotation)
        pygame.draw.line(screen, (255, 255, 255), (self.x, self.y), (end_x, end_y), 2)

class Wall:
    def __init__(self, x1, y1, x2, y2):
        self.x1 = x1
        self.y1 = y1
        self.x2 = x2
        self.y2 = y2
        
    def rotate(self, center_x, center_y, angle):
        # Rotate wall around center point
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        
        # Translate to origin
        x1_temp = self.x1 - center_x
        y1_temp = self.y1 - center_y
        x2_temp = self.x2 - center_x
        y2_temp = self.y2 - center_y
        
        # Rotate
        new_x1 = x1_temp * cos_a - y1_temp * sin_a
        new_y1 = x1_temp * sin_a + y1_temp * cos_a
        new_x2 = x2_temp * cos_a - y2_temp * sin_a
        new_y2 = x2_temp * sin_a + y2_temp * cos_a
        
        # Translate back
        return Wall(new_x1 + center_x, new_y1 + center_y, 
                   new_x2 + center_x, new_y2 + center_y)
    
    def draw(self, screen, color=(255, 255, 255), thickness=3):
        pygame.draw.line(screen, color, (self.x1, self.y1), (self.x2, self.y2), thickness)

class Hexagon:
    def __init__(self, center_x, center_y, radius, rotation_speed, missing_wall_index=-1):
        self.center_x = center_x
        self.center_y = center_y
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.rotation = 0
        self.missing_wall_index = missing_wall_index
        self.walls = []
        self.create_walls()
        
    def create_walls(self):
        self.walls = []
        for i in range(6):
            if i == self.missing_wall_index:
                continue  # Skip the missing wall
                
            angle1 = i * math.pi / 3
            angle2 = (i + 1) * math.pi / 3
            
            x1 = self.center_x + self.radius * math.cos(angle1)
            y1 = self.center_y + self.radius * math.sin(angle1)
            x2 = self.center_x + self.radius * math.cos(angle2)
            y2 = self.center_y + self.radius * math.sin(angle2)
            
            self.walls.append(Wall(x1, y1, x2, y2))
    
    def update(self, dt):
        self.rotation += self.rotation_speed * dt
        
    def get_rotated_walls(self):
        rotated_walls = []
        for wall in self.walls:
            rotated_walls.append(wall.rotate(self.center_x, self.center_y, self.rotation))
        return rotated_walls
    
    def draw(self, screen, color=(100, 100, 255)):
        rotated_walls = self.get_rotated_walls()
        for wall in rotated_walls:
            wall.draw(screen, color)

def line_circle_collision(ball, wall):
    # Calculate distance from ball center to line segment
    x1, y1 = wall.x1, wall.y1
    x2, y2 = wall.x2, wall.y2
    cx, cy = ball.x, ball.y
    
    # Vector from point1 to point2
    dx = x2 - x1
    dy = y2 - y1
    
    # Vector from point1 to circle center
    fx = cx - x1
    fy = cy - y1
    
    # Project circle center onto line segment
    t = max(0, min(1, (fx * dx + fy * dy) / (dx * dx + dy * dy)))
    
    # Find closest point on line segment
    closest_x = x1 + t * dx
    closest_y = y1 + t * dy
    
    # Distance to closest point
    distance = math.sqrt((cx - closest_x)**2 + (cy - closest_y)**2)
    
    if distance < ball.radius:
        # Calculate collision normal
        if distance > 0:
            normal_x = (cx - closest_x) / distance
            normal_y = (cy - closest_y) / distance
        else:
            # Ball is exactly on the line, use perpendicular to line
            length = math.sqrt(dx * dx + dy * dy)
            normal_x = -dy / length
            normal_y = dx / length
        
        # Move ball out of wall
        penetration = ball.radius - distance
        ball.x += normal_x * penetration
        ball.y += normal_y * penetration
        
        # Calculate relative velocity
        rel_vx = ball.vx
        rel_vy = ball.vy
        
        # Calculate relative velocity in collision normal direction
        vel_along_normal = rel_vx * normal_x + rel_vy * normal_y
        
        # Don't resolve if velocities are separating
        if vel_along_normal > 0:
            return False
        
        # Calculate restitution (bounciness)
        restitution = 0.8
        
        # Calculate impulse scalar
        impulse = -(1 + restitution) * vel_along_normal
        
        # Apply impulse
        ball.vx += impulse * normal_x
        ball.vy += impulse * normal_y
        
        return True
    
    return False

def ball_ball_collision(ball1, ball2):
    # Calculate distance between balls
    dx = ball2.x - ball1.x
    dy = ball2.y - ball1.y
    distance = math.sqrt(dx * dx + dy * dy)
    
    if distance < ball1.radius + ball2.radius and distance > 0:
        # Calculate collision normal
        normal_x = dx / distance
        normal_y = dy / distance
        
        # Move balls apart
        overlap = ball1.radius + ball2.radius - distance
        ball1.x -= normal_x * overlap * 0.5
        ball1.y -= normal_y * overlap * 0.5
        ball2.x += normal_x * overlap * 0.5
        ball2.y += normal_y * overlap * 0.5
        
        # Calculate relative velocity
        rel_vx = ball2.vx - ball1.vx
        rel_vy = ball2.vy - ball1.vy
        
        # Calculate relative velocity in collision normal direction
        vel_along_normal = rel_vx * normal_x + rel_vy * normal_y
        
        # Don't resolve if velocities are separating
        if vel_along_normal > 0:
            return
        
        # Calculate restitution
        restitution = 0.9
        
        # Calculate impulse scalar
        impulse = -(1 + restitution) * vel_along_normal
        impulse /= 1/ball1.mass + 1/ball2.mass
        
        # Apply impulse
        ball1.vx -= impulse * normal_x / ball1.mass
        ball1.vy -= impulse * normal_y / ball1.mass
        ball2.vx += impulse * normal_x / ball2.mass
        ball2.vy += impulse * normal_y / ball2.mass

class HexagonBallSimulation:
    def __init__(self):
        self.width = 1200
        self.height = 800
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Nested Rotating Hexagon Ball Simulation")
        self.clock = pygame.time.Clock()
        
        # Simulation parameters (adjustable)
        self.gravity = 200  # pixels/second^2
        self.friction = 0.5  # friction coefficient
        self.running = True
        
        # Create hexagons
        center_x = self.width // 2
        center_y = self.height // 2
        
        self.hexagons = []
        radii = [350, 280, 210, 140, 70]  # Outermost to innermost
        rotation_speeds = [0.5, -0.8, 1.2, -1.5, 2.0]  # Different speeds
        colors = [(100, 100, 255), (100, 255, 100), (255, 100, 100), 
                 (255, 255, 100), (255, 100, 255)]
        
        for i, (radius, speed) in enumerate(zip(radii, rotation_speeds)):
            # Only outermost hexagon has no missing wall
            missing_wall = -1 if i == 0 else random.randint(0, 5)
            hexagon = Hexagon(center_x, center_y, radius, speed, missing_wall)
            self.hexagons.append((hexagon, colors[i]))
        
        # Create balls
        self.balls = []
        ball_colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), 
                      (255, 255, 0), (255, 0, 255)]
        
        for i in range(5):
            # Start balls in innermost hexagon
            angle = i * 2 * math.pi / 5
            radius = 30
            x = center_x + radius * math.cos(angle)
            y = center_y + radius * math.sin(angle)
            
            ball = Ball(x, y, 12, ball_colors[i], 1.0)
            self.balls.append(ball)
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_g:
                    # Toggle gravity
                    self.gravity = 200 if self.gravity == 0 else 0
                elif event.key == pygame.K_f:
                    # Adjust friction
                    self.friction = (self.friction + 0.2) % 1.0
                elif event.key == pygame.K_r:
                    # Reset simulation
                    self.__init__()
    
    def update(self, dt):
        # Update hexagons
        for hexagon, _ in self.hexagons:
            hexagon.update(dt)
        
        # Update balls
        for ball in self.balls:
            ball.update(dt, self.gravity, self.friction)
        
        # Check collisions with walls
        for hexagon, _ in self.hexagons:
            rotated_walls = hexagon.get_rotated_walls()
            for ball in self.balls:
                for wall in rotated_walls:
                    line_circle_collision(ball, wall)
        
        # Check ball-ball collisions
        for i in range(len(self.balls)):
            for j in range(i + 1, len(self.balls)):
                ball_ball_collision(self.balls[i], self.balls[j])
    
    def draw(self):
        # Clear screen with dark background
        self.screen.fill((20, 20, 40))
        
        # Draw hexagons (outermost first)
        for hexagon, color in self.hexagons:
            hexagon.draw(self.screen, color)
        
        # Draw balls
        for ball in self.balls:
            ball.draw(self.screen)
        
        # Draw parameter info
        font = pygame.font.Font(None, 36)
        info_text = [
            f"Gravity: {self.gravity} (Press G to toggle)",
            f"Friction: {self.friction:.1f} (Press F to adjust)",
            "Press R to reset, ESC to quit"
        ]
        
        for i, text in enumerate(info_text):
            surface = font.render(text, True, (255, 255, 255))
            self.screen.blit(surface, (10, 10 + i * 30))
        
        pygame.display.flip()
    
    def run(self):
        while self.running:
            dt = self.clock.tick(60) / 1000.0  # Convert to seconds
            
            self.handle_events()
            self.update(dt)
            self.draw()
        
        pygame.quit()

# Run the simulation
if __name__ == "__main__":
    simulation = HexagonBallSimulation()
    simulation.run()
