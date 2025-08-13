import pygame
import math
import random
import numpy as np

# Initialize Pygame
pygame.init()

# Adjustable Parameters
class Config:
    # Display settings
    SCREEN_WIDTH = 1000
    SCREEN_HEIGHT = 800
    FPS = 60
    
    # Physics parameters
    GRAVITY = 0.3  # Gravity strength
    FRICTION = 0.98  # Air resistance (1 = no friction)
    WALL_FRICTION = 0.85  # Friction when hitting walls
    RESTITUTION = 0.8  # Bounciness (1 = perfect elastic)
    
    # Hexagon parameters
    NUM_HEXAGONS = 4
    HEXAGON_SIZES = [80, 140, 200, 280]  # Radius of each hexagon
    ROTATION_SPEEDS = [0.02, -0.015, 0.01, -0.005]  # Radians per frame
    WALL_THICKNESS = 3
    
    # Ball parameters
    NUM_BALLS = 5
    BALL_RADIUS = 8
    BALL_COLORS = [(255, 100, 100), (100, 255, 100), (100, 100, 255), 
                   (255, 255, 100), (255, 100, 255)]

class Hexagon:
    def __init__(self, center_x, center_y, radius, rotation_speed, missing_wall=None):
        self.center_x = center_x
        self.center_y = center_y
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.missing_wall = missing_wall  # Index of missing wall (0-5)
        
    def get_vertices(self):
        """Get the current vertices of the hexagon after rotation."""
        vertices = []
        for i in range(6):
            angle = self.angle + (i * math.pi / 3)
            x = self.center_x + self.radius * math.cos(angle)
            y = self.center_y + self.radius * math.sin(angle)
            vertices.append((x, y))
        return vertices
    
    def get_walls(self):
        """Get the walls of the hexagon, excluding the missing wall."""
        vertices = self.get_vertices()
        walls = []
        for i in range(6):
            if self.missing_wall is None or i != self.missing_wall:
                wall_start = vertices[i]
                wall_end = vertices[(i + 1) % 6]
                walls.append((wall_start, wall_end))
        return walls
    
    def update(self):
        """Update the rotation angle."""
        self.angle += self.rotation_speed

class Ball:
    def __init__(self, x, y, radius, color):
        self.x = x
        self.y = y
        self.vx = random.uniform(-3, 3)
        self.vy = random.uniform(-3, 3)
        self.radius = radius
        self.color = color
        self.angular_velocity = 0
        
    def update(self, config):
        """Update ball position with physics."""
        # Apply gravity
        self.vy += config.GRAVITY
        
        # Apply air friction
        self.vx *= config.FRICTION
        self.vy *= config.FRICTION
        self.angular_velocity *= config.FRICTION
        
        # Update position
        self.x += self.vx
        self.y += self.vy
        
    def check_wall_collision(self, wall_start, wall_end, wall_velocity_normal=0):
        """Check and resolve collision with a wall segment."""
        # Vector from wall start to end
        wall_vec = np.array([wall_end[0] - wall_start[0], wall_end[1] - wall_start[1]])
        wall_length = np.linalg.norm(wall_vec)
        if wall_length == 0:
            return False
            
        wall_unit = wall_vec / wall_length
        
        # Vector from wall start to ball center
        to_ball = np.array([self.x - wall_start[0], self.y - wall_start[1]])
        
        # Project ball position onto wall
        projection_length = np.dot(to_ball, wall_unit)
        
        # Check if projection is within wall segment
        if projection_length < 0 or projection_length > wall_length:
            return False
            
        # Find closest point on wall
        closest_point = np.array(wall_start) + wall_unit * projection_length
        
        # Distance from ball center to wall
        to_closest = np.array([self.x, self.y]) - closest_point
        distance = np.linalg.norm(to_closest)
        
        if distance < self.radius:
            # Collision detected - calculate normal
            if distance > 0:
                normal = to_closest / distance
            else:
                # Ball center is exactly on the wall
                normal = np.array([-wall_unit[1], wall_unit[0]])
            
            # Separate ball from wall
            overlap = self.radius - distance
            self.x += normal[0] * overlap
            self.y += normal[1] * overlap
            
            # Calculate relative velocity
            ball_velocity = np.array([self.vx, self.vy])
            relative_velocity = ball_velocity
            
            # Add wall velocity component if provided
            if wall_velocity_normal != 0:
                relative_velocity -= normal * wall_velocity_normal
            
            # Calculate velocity component along normal
            velocity_along_normal = np.dot(relative_velocity, normal)
            
            if velocity_along_normal < 0:
                # Apply impulse
                impulse = -velocity_along_normal * (1 + Config.RESTITUTION)
                self.vx += normal[0] * impulse
                self.vy += normal[1] * impulse
                
                # Apply wall friction
                tangent = np.array([-normal[1], normal[0]])
                velocity_along_tangent = np.dot(relative_velocity, tangent)
                self.vx -= tangent[0] * velocity_along_tangent * (1 - Config.WALL_FRICTION)
                self.vy -= tangent[1] * velocity_along_tangent * (1 - Config.WALL_FRICTION)
                
                # Add angular velocity based on friction
                self.angular_velocity += velocity_along_tangent * 0.1
                
            return True
        return False

def check_ball_ball_collision(ball1, ball2):
    """Check and resolve collision between two balls."""
    dx = ball2.x - ball1.x
    dy = ball2.y - ball1.y
    distance = math.sqrt(dx*dx + dy*dy)
    min_distance = ball1.radius + ball2.radius
    
    if distance < min_distance:
        # Collision detected
        if distance > 0:
            # Normalize collision vector
            dx /= distance
            dy /= distance
        else:
            # Balls at same position, use random direction
            angle = random.uniform(0, 2 * math.pi)
            dx = math.cos(angle)
            dy = math.sin(angle)
            
        # Separate balls
        overlap = min_distance - distance
        separation = overlap / 2
        ball1.x -= dx * separation
        ball1.y -= dy * separation
        ball2.x += dx * separation
        ball2.y += dy * separation
        
        # Calculate relative velocity
        dvx = ball2.vx - ball1.vx
        dvy = ball2.vy - ball1.vy
        velocity_along_normal = dvx * dx + dvy * dy
        
        if velocity_along_normal > 0:
            return  # Balls moving apart
            
        # Apply impulse
        impulse = 2 * velocity_along_normal / 2  # Equal mass assumption
        impulse *= Config.RESTITUTION
        
        ball1.vx += impulse * dx
        ball1.vy += impulse * dy
        ball2.vx -= impulse * dx
        ball2.vy -= impulse * dy

def main():
    # Set up display
    screen = pygame.display.set_mode((Config.SCREEN_WIDTH, Config.SCREEN_HEIGHT))
    pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")
    clock = pygame.time.Clock()
    
    # Create hexagons
    center_x = Config.SCREEN_WIDTH // 2
    center_y = Config.SCREEN_HEIGHT // 2
    hexagons = []
    
    for i in range(Config.NUM_HEXAGONS):
        missing_wall = None
        if i < Config.NUM_HEXAGONS - 1:  # All except outermost
            missing_wall = random.randint(0, 5)
        
        hexagon = Hexagon(center_x, center_y, Config.HEXAGON_SIZES[i], 
                         Config.ROTATION_SPEEDS[i], missing_wall)
        hexagons.append(hexagon)
    
    # Create balls in innermost hexagon
    balls = []
    innermost_radius = Config.HEXAGON_SIZES[0] - Config.BALL_RADIUS - 10
    for i in range(Config.NUM_BALLS):
        angle = i * 2 * math.pi / Config.NUM_BALLS
        x = center_x + innermost_radius * math.cos(angle) * 0.5
        y = center_y + innermost_radius * math.sin(angle) * 0.5
        ball = Ball(x, y, Config.BALL_RADIUS, Config.BALL_COLORS[i])
        balls.append(ball)
    
    # Main game loop
    running = True
    while running:
        dt = clock.tick(Config.FPS) / 1000.0
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    # Reset balls
                    for i, ball in enumerate(balls):
                        angle = i * 2 * math.pi / Config.NUM_BALLS
                        ball.x = center_x + innermost_radius * math.cos(angle) * 0.5
                        ball.y = center_y + innermost_radius * math.sin(angle) * 0.5
                        ball.vx = random.uniform(-3, 3)
                        ball.vy = random.uniform(-3, 3)
        
        # Clear screen
        screen.fill((20, 20, 30))
        
        # Update hexagons
        for hexagon in hexagons:
            hexagon.update()
        
        # Update balls
        for ball in balls:
            ball.update(Config)
            
            # Check collisions with hexagon walls
            for hexagon in hexagons:
                walls = hexagon.get_walls()
                for wall in walls:
                    # Calculate wall velocity for rotating hexagons
                    wall_center = ((wall[0][0] + wall[1][0]) / 2, 
                                 (wall[0][1] + wall[1][1]) / 2)
                    radius_to_wall = math.sqrt((wall_center[0] - hexagon.center_x)**2 + 
                                             (wall_center[1] - hexagon.center_y)**2)
                    wall_velocity = radius_to_wall * hexagon.rotation_speed
                    
                    ball.check_wall_collision(wall[0], wall[1], wall_velocity)
        
        # Check ball-to-ball collisions
        for i in range(len(balls)):
            for j in range(i + 1, len(balls)):
                check_ball_ball_collision(balls[i], balls[j])
        
        # Draw hexagons
        for i, hexagon in enumerate(hexagons):
            walls = hexagon.get_walls()
            for wall in walls:
                pygame.draw.line(screen, (100, 150, 200), wall[0], wall[1], Config.WALL_THICKNESS)
            
            # Draw indicator for missing wall
            if hexagon.missing_wall is not None:
                vertices = hexagon.get_vertices()
                mid_x = (vertices[hexagon.missing_wall][0] + 
                        vertices[(hexagon.missing_wall + 1) % 6][0]) / 2
                mid_y = (vertices[hexagon.missing_wall][1] + 
                        vertices[(hexagon.missing_wall + 1) % 6][1]) / 2
                pygame.draw.circle(screen, (50, 50, 100), (int(mid_x), int(mid_y)), 5)
        
        # Draw balls
        for ball in balls:
            pygame.draw.circle(screen, ball.color, (int(ball.x), int(ball.y)), ball.radius)
            # Draw rotation indicator
            angle = ball.angular_velocity * 10
            end_x = ball.x + ball.radius * 0.8 * math.cos(angle)
            end_y = ball.y + ball.radius * 0.8 * math.sin(angle)
            pygame.draw.line(screen, (255, 255, 255), (ball.x, ball.y), (end_x, end_y), 1)
        
        # Draw instructions
        font = pygame.font.Font(None, 36)
        text = font.render("Press SPACE to reset", True, (150, 150, 150))
        screen.blit(text, (10, 10))
        
        pygame.display.flip()
    
    pygame.quit()

if __name__ == "__main__":
    main()
