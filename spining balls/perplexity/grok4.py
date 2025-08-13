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
        self.angular_momentum = 0.0
        
    def update(self, dt, gravity, friction):
        # Apply gravity
        self.vy += gravity * dt
        
        # Apply friction
        friction_factor = 1.0 - friction * dt
        self.vx *= friction_factor
        self.vy *= friction_factor
        
        # Update position
        self.x += self.vx * dt
        self.y += self.vy * dt
        
    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)
        # Draw a small dot to show rotation
        angle = math.atan2(self.vy, self.vx)
        dot_x = self.x + math.cos(angle) * self.radius * 0.7
        dot_y = self.y + math.sin(angle) * self.radius * 0.7
        pygame.draw.circle(screen, (255, 255, 255), (int(dot_x), int(dot_y)), 2)

class Hexagon:
    def __init__(self, center_x, center_y, radius, rotation_speed, missing_wall=None):
        self.center_x = center_x
        self.center_y = center_y
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.angle = 0.0
        self.missing_wall = missing_wall
        self.walls = []
        self.wall_normals = []
        self.create_walls()
        
    def create_walls(self):
        self.walls = []
        self.wall_normals = []
        
        for i in range(6):
            if i == self.missing_wall:
                continue
                
            # Create wall vertices
            angle1 = (i * math.pi / 3) + self.angle
            angle2 = ((i + 1) * math.pi / 3) + self.angle
            
            x1 = self.center_x + self.radius * math.cos(angle1)
            y1 = self.center_y + self.radius * math.sin(angle1)
            x2 = self.center_x + self.radius * math.cos(angle2)
            y2 = self.center_y + self.radius * math.sin(angle2)
            
            self.walls.append(((x1, y1), (x2, y2)))
            
            # Calculate wall normal (pointing inward)
            wall_dx = x2 - x1
            wall_dy = y2 - y1
            wall_length = math.sqrt(wall_dx**2 + wall_dy**2)
            
            if wall_length > 0:
                # Normal pointing inward
                normal_x = -wall_dy / wall_length
                normal_y = wall_dx / wall_length
                
                # Ensure normal points toward center
                to_center_x = self.center_x - (x1 + x2) / 2
                to_center_y = self.center_y - (y1 + y2) / 2
                
                if normal_x * to_center_x + normal_y * to_center_y < 0:
                    normal_x = -normal_x
                    normal_y = -normal_y
                
                self.wall_normals.append((normal_x, normal_y))
            else:
                self.wall_normals.append((0, 0))
    
    def update(self, dt):
        self.angle += self.rotation_speed * dt
        self.create_walls()
    
    def get_wall_velocity_at_point(self, x, y):
        # Calculate velocity of wall at given point due to rotation
        dx = x - self.center_x
        dy = y - self.center_y
        
        # Velocity due to rotation: v = ω × r
        vx = -self.rotation_speed * dy
        vy = self.rotation_speed * dx
        
        return vx, vy
    
    def check_collision(self, ball):
        collisions = []
        
        for i, (wall, normal) in enumerate(zip(self.walls, self.wall_normals)):
            (x1, y1), (x2, y2) = wall
            
            # Find closest point on wall to ball
            wall_dx = x2 - x1
            wall_dy = y2 - y1
            wall_length_sq = wall_dx**2 + wall_dy**2
            
            if wall_length_sq == 0:
                continue
                
            t = max(0, min(1, ((ball.x - x1) * wall_dx + (ball.y - y1) * wall_dy) / wall_length_sq))
            closest_x = x1 + t * wall_dx
            closest_y = y1 + t * wall_dy
            
            # Check distance to closest point
            dist_x = ball.x - closest_x
            dist_y = ball.y - closest_y
            distance = math.sqrt(dist_x**2 + dist_y**2)
            
            if distance < ball.radius:
                # Collision detected
                if distance > 0:
                    # Normal from wall to ball
                    collision_normal_x = dist_x / distance
                    collision_normal_y = dist_y / distance
                else:
                    # Use wall normal if ball is exactly on the wall
                    collision_normal_x, collision_normal_y = normal
                
                # Calculate penetration depth
                penetration = ball.radius - distance
                
                collisions.append({
                    'normal': (collision_normal_x, collision_normal_y),
                    'penetration': penetration,
                    'point': (closest_x, closest_y)
                })
        
        return collisions
    
    def draw(self, screen, color=(255, 255, 255), thickness=2):
        for wall in self.walls:
            pygame.draw.line(screen, color, wall[0], wall[1], thickness)
        
        # Draw missing wall indicator
        if self.missing_wall is not None:
            angle1 = (self.missing_wall * math.pi / 3) + self.angle
            angle2 = ((self.missing_wall + 1) * math.pi / 3) + self.angle
            
            x1 = self.center_x + self.radius * math.cos(angle1)
            y1 = self.center_y + self.radius * math.sin(angle1)
            x2 = self.center_x + self.radius * math.cos(angle2)
            y2 = self.center_y + self.radius * math.sin(angle2)
            
            # Draw dashed line for missing wall
            segments = 10
            for i in range(segments):
                if i % 2 == 0:
                    t1 = i / segments
                    t2 = (i + 1) / segments
                    sx = x1 + t1 * (x2 - x1)
                    sy = y1 + t1 * (y2 - y1)
                    ex = x1 + t2 * (x2 - x1)
                    ey = y1 + t2 * (y2 - y1)
                    pygame.draw.line(screen, (100, 100, 100), (sx, sy), (ex, ey), 1)

class BouncingBallSimulation:
    def __init__(self, width=1200, height=800):
        self.width = width
        self.height = height
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("Bouncing Balls in Nested Rotating Hexagons")
        self.clock = pygame.time.Clock()
        
        # Adjustable parameters
        self.gravity = 100.0
        self.friction = 0.1
        self.restitution = 0.8
        
        # Create hexagons
        center_x, center_y = width // 2, height // 2
        self.hexagons = []
        
        # Create multiple nested hexagons
        hexagon_configs = [
            {"radius": 80, "rotation_speed": 2.0, "missing_wall": random.randint(0, 5)},
            {"radius": 140, "rotation_speed": -1.5, "missing_wall": random.randint(0, 5)},
            {"radius": 200, "rotation_speed": 1.0, "missing_wall": random.randint(0, 5)},
            {"radius": 280, "rotation_speed": -0.5, "missing_wall": random.randint(0, 5)},
            {"radius": 360, "rotation_speed": 0.3, "missing_wall": None}  # Outermost has no missing wall
        ]
        
        for config in hexagon_configs:
            hexagon = Hexagon(center_x, center_y, config["radius"], 
                            config["rotation_speed"], config["missing_wall"])
            self.hexagons.append(hexagon)
        
        # Create balls
        self.balls = []
        colors = [
            (255, 100, 100),  # Red
            (100, 255, 100),  # Green
            (100, 100, 255),  # Blue
            (255, 255, 100),  # Yellow
            (255, 100, 255),  # Magenta
        ]
        
        for i in range(5):
            # Start balls in innermost hexagon
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(0, self.hexagons[0].radius - 20)
            x = center_x + distance * math.cos(angle)
            y = center_y + distance * math.sin(angle)
            
            ball = Ball(x, y, 8, colors[i], mass=1.0)
            self.balls.append(ball)
        
        self.running = True
        self.paused = False
        
    def handle_collision(self, ball, collision, hexagon):
        normal_x, normal_y = collision['normal']
        penetration = collision['penetration']
        contact_point = collision['point']
        
        # Move ball out of wall
        ball.x += normal_x * penetration
        ball.y += normal_y * penetration
        
        # Get wall velocity at contact point
        wall_vx, wall_vy = hexagon.get_wall_velocity_at_point(contact_point[0], contact_point[1])
        
        # Relative velocity
        rel_vx = ball.vx - wall_vx
        rel_vy = ball.vy - wall_vy
        
        # Velocity component along normal
        vel_along_normal = rel_vx * normal_x + rel_vy * normal_y
        
        # Only resolve if objects are moving towards each other
        if vel_along_normal > 0:
            return
            
        # Apply restitution
        impulse = -(1 + self.restitution) * vel_along_normal
        
        # Apply impulse to ball
        ball.vx += impulse * normal_x
        ball.vy += impulse * normal_y
        
        # Add wall velocity to ball
        ball.vx += wall_vx * 0.1  # Partial momentum transfer
        ball.vy += wall_vy * 0.1
        
        # Add some angular momentum based on collision
        ball.angular_momentum += impulse * 0.1
    
    def update(self, dt):
        if self.paused:
            return
            
        # Update hexagons
        for hexagon in self.hexagons:
            hexagon.update(dt)
        
        # Update balls
        for ball in self.balls:
            ball.update(dt, self.gravity, self.friction)
            
            # Check collisions with all hexagons
            for hexagon in self.hexagons:
                collisions = hexagon.check_collision(ball)
                for collision in collisions:
                    self.handle_collision(ball, collision, hexagon)
        
        # Handle ball-to-ball collisions
        for i in range(len(self.balls)):
            for j in range(i + 1, len(self.balls)):
                ball1 = self.balls[i]
                ball2 = self.balls[j]
                
                dx = ball2.x - ball1.x
                dy = ball2.y - ball1.y
                distance = math.sqrt(dx**2 + dy**2)
                
                if distance < ball1.radius + ball2.radius and distance > 0:
                    # Collision detected
                    overlap = ball1.radius + ball2.radius - distance
                    
                    # Separate balls
                    separation_x = dx / distance * overlap * 0.5
                    separation_y = dy / distance * overlap * 0.5
                    
                    ball1.x -= separation_x
                    ball1.y -= separation_y
                    ball2.x += separation_x
                    ball2.y += separation_y
                    
                    # Exchange velocities (simplified elastic collision)
                    normal_x = dx / distance
                    normal_y = dy / distance
                    
                    # Relative velocity
                    rel_vx = ball2.vx - ball1.vx
                    rel_vy = ball2.vy - ball1.vy
                    
                    # Velocity component along normal
                    vel_along_normal = rel_vx * normal_x + rel_vy * normal_y
                    
                    if vel_along_normal > 0:
                        continue
                        
                    # Apply impulse
                    impulse = 2 * vel_along_normal / (ball1.mass + ball2.mass)
                    
                    ball1.vx += impulse * ball2.mass * normal_x
                    ball1.vy += impulse * ball2.mass * normal_y
                    ball2.vx -= impulse * ball1.mass * normal_x
                    ball2.vy -= impulse * ball1.mass * normal_y
    
    def draw(self):
        self.screen.fill((0, 0, 0))
        
        # Draw hexagons (outermost first)
        colors = [
            (255, 255, 255),
            (200, 200, 255),
            (200, 255, 200),
            (255, 200, 200),
            (255, 255, 200),
        ]
        
        for i, hexagon in enumerate(reversed(self.hexagons)):
            color_index = len(self.hexagons) - 1 - i
            hexagon.draw(self.screen, colors[color_index % len(colors)], 2)
        
        # Draw balls
        for ball in self.balls:
            ball.draw(self.screen)
        
        # Draw UI
        font = pygame.font.Font(None, 24)
        texts = [
            f"Gravity: {self.gravity:.1f} (Q/A to adjust)",
            f"Friction: {self.friction:.2f} (W/S to adjust)",
            f"Restitution: {self.restitution:.2f} (E/D to adjust)",
            "SPACE: Pause/Resume",
            "R: Reset balls",
            "ESC: Exit"
        ]
        
        for i, text in enumerate(texts):
            surface = font.render(text, True, (255, 255, 255))
            self.screen.blit(surface, (10, 10 + i * 25))
        
        pygame.display.flip()
    
    def reset_balls(self):
        center_x, center_y = self.width // 2, self.height // 2
        
        for ball in self.balls:
            # Reset to innermost hexagon
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(0, self.hexagons[0].radius - 20)
            ball.x = center_x + distance * math.cos(angle)
            ball.y = center_y + distance * math.sin(angle)
            ball.vx = random.uniform(-50, 50)
            ball.vy = random.uniform(-50, 50)
            ball.angular_momentum = 0.0
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_SPACE:
                    self.paused = not self.paused
                elif event.key == pygame.K_r:
                    self.reset_balls()
                elif event.key == pygame.K_q:
                    self.gravity = max(0, self.gravity - 10)
                elif event.key == pygame.K_a:
                    self.gravity += 10
                elif event.key == pygame.K_w:
                    self.friction = max(0, self.friction - 0.01)
                elif event.key == pygame.K_s:
                    self.friction = min(1, self.friction + 0.01)
                elif event.key == pygame.K_e:
                    self.restitution = max(0, self.restitution - 0.1)
                elif event.key == pygame.K_d:
                    self.restitution = min(1, self.restitution + 0.1)
    
    def run(self):
        while self.running:
            dt = self.clock.tick(60) / 1000.0  # Convert to seconds
            
            self.handle_events()
            self.update(dt)
            self.draw()
        
        pygame.quit()

# Run the simulation
if __name__ == "__main__":
    simulation = BouncingBallSimulation()
    simulation.run()
