import pygame
import math
import random
import sys
from pygame.locals import *

# Initialize pygame
pygame.init()

# Screen dimensions
WIDTH, HEIGHT = 800, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
BALL_COLORS = [
    (255, 0, 0),     # Red
    (0, 255, 0),     # Green
    (0, 0, 255),     # Blue
    (255, 255, 0),   # Yellow
    (255, 0, 255)    # Magenta
]

# Configurable parameters (initial values)
params = {
    "gravity": 0.2,
    "friction": 0.98,
    "num_hexagons": 3,
    "hexagon_sizes": [100, 200, 300],  # Radii of hexagons
    "rotation_speeds": [0.5, -0.3, 0.2],  # Degrees per frame
    "ball_radius": 10,
    "ball_velocity_initial": 2.0
}

class Ball:
    def __init__(self, x, y, radius, color):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        # Random initial velocity
        angle = random.uniform(0, 2 * math.pi)
        speed = params["ball_velocity_initial"]
        self.vx = speed * math.cos(angle)
        self.vy = speed * math.sin(angle)
        self.angular_velocity = 0  # For storing angular momentum during collisions

    def update(self):
        # Apply gravity
        self.vy += params["gravity"]
        
        # Update position
        self.x += self.vx
        self.y += self.vy
        
        # Apply friction
        self.vx *= params["friction"]
        self.vy *= params["friction"]
        
        # Decay angular velocity
        self.angular_velocity *= params["friction"]

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)

    def check_wall_collision(self, hexagon):
        # Get closest point on each hexagon wall (except missing wall)
        for i, (wall_start, wall_end) in enumerate(hexagon.walls):
            if i == hexagon.missing_wall_index and hexagon.has_missing_wall:
                continue
                
            # Vector from wall start to end
            wall_vector = (wall_end[0] - wall_start[0], wall_end[1] - wall_start[1])
            wall_length = math.sqrt(wall_vector[0]**2 + wall_vector[1]**2)
            wall_unit = (wall_vector[0] / wall_length, wall_vector[1] / wall_length)
            
            # Vector from wall start to ball
            to_ball = (self.x - wall_start[0], self.y - wall_start[1])
            
            # Projection of to_ball onto wall_unit
            projection_length = to_ball[0] * wall_unit[0] + to_ball[1] * wall_unit[1]
            projection_length = max(0, min(wall_length, projection_length))
            
            # Closest point on wall to ball
            closest_point = (
                wall_start[0] + wall_unit[0] * projection_length,
                wall_start[1] + wall_unit[1] * projection_length
            )
            
            # Distance from ball to closest point
            dx = self.x - closest_point[0]
            dy = self.y - closest_point[1]
            distance = math.sqrt(dx**2 + dy**2)
            
            # Check for collision
            if distance < self.radius:
                # Calculate normal vector (perpendicular to wall)
                normal = (-wall_unit[1], wall_unit[0])
                
                # Reflect velocity around normal
                dot_product = self.vx * normal[0] + self.vy * normal[1]
                self.vx = self.vx - 2 * dot_product * normal[0]
                self.vy = self.vy - 2 * dot_product * normal[1]
                
                # Add angular momentum from wall rotation
                tangent = (normal[1], -normal[0])
                self.angular_velocity += hexagon.rotation_speed * 0.05
                self.vx += self.angular_velocity * tangent[0]
                self.vy += self.angular_velocity * tangent[1]
                
                # Move ball outside wall to prevent sticking
                penetration = self.radius - distance
                self.x += normal[0] * penetration
                self.y += normal[1] * penetration
                
                return True
        return False

class Hexagon:
    def __init__(self, x, y, radius, rotation_speed, has_missing_wall=True):
        self.x = x
        self.y = y
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.rotation = 0
        self.has_missing_wall = has_missing_wall
        self.missing_wall_index = random.randint(0, 5) if has_missing_wall else -1
        self.walls = []
        self.update_walls()
    
    def update(self):
        # Rotate hexagon
        self.rotation += self.rotation_speed
        self.update_walls()
    
    def update_walls(self):
        self.walls = []
        for i in range(6):
            angle1 = math.radians(self.rotation + i * 60)
            angle2 = math.radians(self.rotation + (i + 1) * 60)
            
            x1 = self.x + self.radius * math.cos(angle1)
            y1 = self.y + self.radius * math.sin(angle1)
            x2 = self.x + self.radius * math.cos(angle2)
            y2 = self.y + self.radius * math.sin(angle2)
            
            self.walls.append(((x1, y1), (x2, y2)))
    
    def draw(self, surface):
        for i, (start, end) in enumerate(self.walls):
            if i != self.missing_wall_index or not self.has_missing_wall:
                pygame.draw.line(surface, WHITE, start, end, 2)

def is_point_in_hexagon(x, y, hexagon):
    # Check if a point is inside a hexagon using point-in-polygon algorithm
    inside = False
    walls = hexagon.walls
    for i in range(len(walls)):
        j = (i - 1) % len(walls)
        xi, yi = walls[i][0]
        xj, yj = walls[j][0]
        
        intersect = ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi)
        if intersect:
            inside = not inside
    
    return inside

def main():
    clock = pygame.time.Clock()
    
    # Create hexagons
    hexagons = []
    center_x, center_y = WIDTH // 2, HEIGHT // 2
    
    for i in range(params["num_hexagons"]):
        has_missing_wall = i < params["num_hexagons"] - 1  # All except outermost
        hexagons.append(
            Hexagon(
                center_x, 
                center_y, 
                params["hexagon_sizes"][i], 
                params["rotation_speeds"][i],
                has_missing_wall
            )
        )
    
    # Create balls (start in innermost hexagon)
    balls = []
    for i in range(len(BALL_COLORS)):
        # Random position within innermost hexagon
        angle = random.uniform(0, 2 * math.pi)
        distance = random.uniform(0, params["hexagon_sizes"][0] * 0.8)
        x = center_x + distance * math.cos(angle)
        y = center_y + distance * math.sin(angle)
        
        balls.append(Ball(x, y, params["ball_radius"], BALL_COLORS[i]))
    
    font = pygame.font.SysFont(None, 24)
    
    # UI variables
    show_help = False
    selected_param = None
    param_keys = list(params.keys())
    
    running = True
    while running:
        # Handle events
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    running = False
                elif event.key == K_h:
                    show_help = not show_help
                elif event.key >= K_1 and event.key <= K_9:
                    idx = event.key - K_1
                    if idx < len(param_keys):
                        selected_param = param_keys[idx]
                elif event.key == K_UP and selected_param:
                    # Increase parameter
                    if isinstance(params[selected_param], list):
                        params[selected_param] = [val * 1.1 for val in params[selected_param]]
                    else:
                        params[selected_param] *= 1.1
                elif event.key == K_DOWN and selected_param:
                    # Decrease parameter
                    if isinstance(params[selected_param], list):
                        params[selected_param] = [val * 0.9 for val in params[selected_param]]
                    else:
                        params[selected_param] *= 0.9
                elif event.key == K_r:
                    # Reset balls to innermost hexagon
                    balls = []
                    for i in range(len(BALL_COLORS)):
                        angle = random.uniform(0, 2 * math.pi)
                        distance = random.uniform(0, params["hexagon_sizes"][0] * 0.8)
                        x = center_x + distance * math.cos(angle)
                        y = center_y + distance * math.sin(angle)
                        balls.append(Ball(x, y, params["ball_radius"], BALL_COLORS[i]))
        
        # Clear screen
        screen.fill(BLACK)
        
        # Update and draw hexagons
        for hexagon in hexagons:
            hexagon.update()
            hexagon.draw(screen)
        
        # Update and draw balls
        for ball in balls:
            # Store previous position
            prev_x, prev_y = ball.x, ball.y
            
            # Update ball physics
            ball.update()
            
            # Check collisions with hexagons (from inside to outside)
            for hexagon in hexagons:
                ball.check_wall_collision(hexagon)
            
            # Draw ball
            ball.draw(screen)
        
        # Draw UI
        if show_help:
            help_text = [
                "Controls:",
                "H: Toggle help",
                "ESC: Exit",
                "1-" + str(len(param_keys)) + ": Select parameter",
                "Up/Down: Adjust selected parameter",
                "R: Reset balls",
                "",
                "Parameters:"
            ]
            
            for i, key in enumerate(param_keys):
                value = params[key]
                if isinstance(value, list):
                    value_str = "List (use Up/Down to scale)"
                else:
                    value_str = f"{value:.2f}"
                help_text.append(f"{i+1}. {key}: {value_str}")
            
            for i, text in enumerate(help_text):
                text_surface = font.render(text, True, WHITE)
                screen.blit(text_surface, (10, 10 + i * 20))
        
        # Show selected parameter
        if selected_param:
            text = f"Selected: {selected_param}"
            text_surface = font.render(text, True, WHITE)
            screen.blit(text_surface, (10, HEIGHT - 30))
        
        # Update display
        pygame.display.flip()
        clock.tick(60)
    
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()