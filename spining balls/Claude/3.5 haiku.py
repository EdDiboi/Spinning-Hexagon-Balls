import pygame
import math
import random

# Screen and Simulation Configuration
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 900
BACKGROUND_COLOR = (20, 20, 30)

class Ball:
    def __init__(self, x, y, radius, color):
        """
        Initialize a ball with physics properties
        
        Args:
            x (float): Initial x-coordinate
            y (float): Initial y-coordinate
            radius (float): Ball radius
            color (tuple): RGB color of the ball
        """
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        
        # Randomized initial velocity
        self.vx = random.uniform(-5, 5)
        self.vy = random.uniform(-5, 5)
        
        # Physics parameters
        self.mass = math.pi * radius * radius
        self.elasticity = 0.9  # Energy retention on collision

class Hexagon:
    def __init__(self, center, size, rotation_speed, missing_wall=None):
        """
        Create a hexagonal boundary
        
        Args:
            center (tuple): Center coordinates
            size (float): Size of the hexagon
            rotation_speed (float): Angular velocity of rotation
            missing_wall (int, optional): Index of wall to remove (0-5)
        """
        self.center = center
        self.size = size
        self.rotation_speed = rotation_speed
        self.current_angle = 0
        self.missing_wall = missing_wall
        
        # Precompute wall points
        self.compute_wall_points()
    
    def compute_wall_points(self):
        """Calculate hexagon wall vertices based on current rotation"""
        self.wall_points = []
        for i in range(6):
            angle = math.pi/3 * i + self.current_angle
            x = self.center[0] + self.size * math.cos(angle)
            y = self.center[1] + self.size * math.sin(angle)
            self.wall_points.append((x, y))
    
    def update_rotation(self, dt):
        """Update hexagon rotation"""
        self.current_angle += self.rotation_speed * dt
        self.compute_wall_points()
    
    def is_point_inside(self, point):
        """Check if a point is inside the hexagon"""
        x, y = point
        inside = False
        for i in range(6):
            j = (i + 1) % 6
            if self.missing_wall is not None and (i == self.missing_wall or j == self.missing_wall):
                continue
            
            wall_start = self.wall_points[i]
            wall_end = self.wall_points[j]
            
            if ((wall_start[1] > y) != (wall_end[1] > y) and 
                x < (wall_end[0] - wall_start[0]) * (y - wall_start[1]) / 
                (wall_end[1] - wall_start[1]) + wall_start[0]):
                inside = not inside
        return inside

class HexagonBallSimulation:
    def __init__(self, gravity=0.5, friction=0.99):
        """
        Initialize the complete simulation
        
        Args:
            gravity (float): Gravitational acceleration
            friction (float): Velocity reduction factor
        """
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Nested Rotating Hexagon Ball Simulation")
        self.clock = pygame.time.Clock()
        
        # Physics parameters
        self.gravity = gravity
        self.friction = friction
        
        # Create nested hexagons with missing walls
        center = (SCREEN_WIDTH/2, SCREEN_HEIGHT/2)
        self.hexagons = [
            Hexagon(center, 100, 0.5, missing_wall=random.randint(0, 5)),
            Hexagon(center, 250, -0.3, missing_wall=random.randint(0, 5)),
            Hexagon(center, 400, 0.2, missing_wall=random.randint(0, 5)),
            Hexagon(center, 550, -0.1, missing_wall=random.randint(0, 5)),
            Hexagon(center, 700, 0.05, missing_wall=random.randint(0, 5))
        ]
        
        # Create colorful balls
        ball_colors = [
            (255, 50, 50),   # Vibrant Red
            (50, 255, 50),   # Bright Green
            (50, 50, 255),   # Deep Blue
            (255, 255, 50),  # Bright Yellow
            (255, 50, 255)   # Vibrant Magenta
        ]
        
        self.balls = []
        for color in ball_colors:
            # Start balls in the innermost hexagon
            ball = Ball(center[0], center[1], 15, color)
            self.balls.append(ball)
    
    def handle_ball_wall_collision(self, ball, hexagon):
        """
        Handle realistic ball-wall collision physics
        
        Args:
            ball (Ball): Ball object
            hexagon (Hexagon): Hexagon boundary
        """
        # Rotate point back to align with original hexagon orientation
        rotated_x = (ball.x - hexagon.center[0]) * math.cos(-hexagon.current_angle) - \
                    (ball.y - hexagon.center[1]) * math.sin(-hexagon.current_angle)
        rotated_y = (ball.x - hexagon.center[0]) * math.sin(-hexagon.current_angle) + \
                    (ball.y - hexagon.center[1]) * math.cos(-hexagon.current_angle)
        
        # Basic collision response with walls
        for i in range(6):
            if hexagon.missing_wall is not None and i == hexagon.missing_wall:
                continue
            
            # Simplified wall collision detection and response
            j = (i + 1) % 6
            wall_start = hexagon.wall_points[i]
            wall_end = hexagon.wall_points[j]
            
            # Wall vector and normal
            wall_vector = (wall_end[0] - wall_start[0], wall_end[1] - wall_start[1])
            wall_length = math.sqrt(wall_vector[0]**2 + wall_vector[1]**2)
            wall_normal = (-wall_vector[1]/wall_length, wall_vector[0]/wall_length)
            
            # Check proximity to wall
            dist_to_wall = abs((rotated_x - wall_start[0]) * wall_normal[0] + 
                               (rotated_y - wall_start[1]) * wall_normal[1])
            
            if dist_to_wall <= ball.radius:
                # Compute reflection vector
                dot_product = ball.vx * wall_normal[0] + ball.vy * wall_normal[1]
                ball.vx -= 2 * dot_product * wall_normal[0] * ball.elasticity
                ball.vy -= 2 * dot_product * wall_normal[1] * ball.elasticity
    
    def update(self, dt):
        """
        Update simulation state
        
        Args:
            dt (float): Delta time
        """
        # Update hexagon rotations
        for hexagon in self.hexagons:
            hexagon.update_rotation(dt)
        
        # Update ball physics
        for ball in self.balls:
            # Apply gravity
            ball.vy += self.gravity
            
            # Apply friction
            ball.vx *= self.friction
            ball.vy *= self.friction
            
            # Update position
            ball.x += ball.vx
            ball.y += ball.vy
            
            # Check wall collisions for each hexagon
            for hexagon in self.hexagons:
                if hexagon.is_point_inside((ball.x, ball.y)):
                    self.handle_ball_wall_collision(ball, hexagon)
    
    def render(self):
        """Render simulation graphics"""
        self.screen.fill(BACKGROUND_COLOR)
        
        # Draw hexagons
        for hexagon in self.hexagons:
            # Draw walls, skipping missing wall
            for i in range(6):
                if hexagon.missing_wall is not None and i == hexagon.missing_wall:
                    continue
                
                wall_start = hexagon.wall_points[i]
                wall_end = hexagon.wall_points[(i+1)%6]
                pygame.draw.line(self.screen, (200, 200, 200), wall_start, wall_end, 2)
        
        # Draw balls
        for ball in self.balls:
            pygame.draw.circle(self.screen, ball.color, 
                               (int(ball.x), int(ball.y)), ball.radius)
        
        pygame.display.flip()
    
    def run(self):
        """Main simulation loop"""
        running = True
        while running:
            dt = self.clock.tick(60) / 1000.0  # Convert to seconds
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                
                # Optional: Add interactive controls
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_UP:
                        self.gravity += 0.1
                    elif event.key == pygame.K_DOWN:
                        self.gravity = max(0, self.gravity - 0.1)
            
            self.update(dt)
            self.render()
        
        pygame.quit()

# Run the simulation
if __name__ == "__main__":
    simulation = HexagonBallSimulation(gravity=0.5, friction=0.99)
    simulation.run()