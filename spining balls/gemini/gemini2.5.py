import pygame
import numpy as np
import random
import math

# --- Adjustable Parameters ---
# You can change these values to alter the simulation's behavior.
INITIAL_GRAVITY = 0.15
INITIAL_FRICTION = 0.998  # A value slightly less than 1 to simulate energy loss
BALL_COUNT = 5
HEXAGON_COUNT = 4
BALL_RADIUS = 8
BALL_RESTITUTION = 0.8  # How bouncy the balls are (0 = no bounce, 1 = perfectly elastic)
HEXAGON_BASE_SIZE = 60
HEXAGON_SPACING = 60

# --- Colors ---
BLACK = (0, 0, 0)
WHITE = (230, 230, 230)
GRAY = (100, 100, 100)
BALL_COLORS = [
    (227, 88, 88),   # Red
    (93, 173, 226),  # Blue
    (88, 214, 141),  # Green
    (245, 176, 65),  # Orange
    (175, 122, 197)  # Purple
]

class Ball:
    """Represents a single ball in the simulation."""
    def __init__(self, x, y, radius, color):
        self.pos = np.array([x, y], dtype=float)
        self.vel = np.array([random.uniform(-1, 1), random.uniform(-1, 1)], dtype=float)
        self.radius = radius
        self.color = color
        self.mass = radius ** 2 # Mass proportional to area

    def update(self, gravity, friction):
        """Updates the ball's position and velocity."""
        # Apply gravity
        self.vel[1] += gravity
        # Apply friction
        self.vel *= friction
        # Update position
        self.pos += self.vel

    def draw(self, screen):
        """Draws the ball on the screen."""
        pygame.draw.circle(screen, self.color, self.pos.astype(int), self.radius)

class Hexagon:
    """Represents a single rotating hexagonal container."""
    def __init__(self, center, size, rotation_speed, is_outermost=False):
        self.center = np.array(center, dtype=float)
        self.size = size
        self.rotation_speed = rotation_speed # in degrees per frame
        self.angle = 0
        # The outermost hexagon has all walls, inner ones have one missing.
        self.missing_wall_index = None if is_outermost else random.randint(0, 5)

    def update(self):
        """Updates the hexagon's rotation angle."""
        self.angle = (self.angle + self.rotation_speed) % 360

    def get_vertices(self):
        """Calculates the 6 vertices of the hexagon based on its current rotation."""
        vertices = []
        for i in range(6):
            angle_rad = math.radians(self.angle + 60 * i)
            x = self.center[0] + self.size * math.cos(angle_rad)
            y = self.center[1] + self.size * math.sin(angle_rad)
            vertices.append(np.array([x, y]))
        return vertices

    def get_walls(self):
        """Returns a list of line segments representing the hexagon's walls."""
        vertices = self.get_vertices()
        walls = []
        for i in range(6):
            if i != self.missing_wall_index:
                p1 = vertices[i]
                p2 = vertices[(i + 1) % 6]
                walls.append((p1, p2))
        return walls

    def draw(self, screen):
        """Draws the hexagon's walls."""
        for i, wall in enumerate(self.get_walls()):
            pygame.draw.line(screen, WHITE, wall[0].astype(int), wall[1].astype(int), 3)

def handle_collisions(ball, hexagons):
    """Detects and resolves collisions between a ball and hexagon walls."""
    for hexagon in hexagons:
        angular_velocity_rad = math.radians(hexagon.rotation_speed)
        for p1, p2 in hexagon.get_walls():
            # Find the closest point on the wall segment to the ball's center
            line_vec = p2 - p1
            line_len_sq = np.dot(line_vec, line_vec)
            if line_len_sq == 0: continue

            t = max(0, min(1, np.dot(ball.pos - p1, line_vec) / line_len_sq))
            closest_point = p1 + t * line_vec

            # Check for collision
            dist_vec = ball.pos - closest_point
            dist_sq = np.dot(dist_vec, dist_vec)

            if dist_sq < ball.radius**2:
                # Collision detected
                distance = math.sqrt(dist_sq)
                overlap = ball.radius - distance
                
                # Resolve overlap by moving the ball
                if distance > 0:
                    ball.pos += (overlap * dist_vec) / distance

                # Calculate collision normal
                normal = dist_vec / distance if distance > 0 else np.array([0, -1])

                # Calculate wall velocity at the point of collision
                r_vec = closest_point - hexagon.center
                wall_velocity = np.array([-r_vec[1], r_vec[0]]) * angular_velocity_rad

                # Calculate relative velocity
                relative_velocity = ball.vel - wall_velocity

                # If the ball is moving towards the wall, apply impulse
                if np.dot(relative_velocity, normal) < 0:
                    # Calculate impulse magnitude
                    j = -(1 + BALL_RESTITUTION) * np.dot(relative_velocity, normal)
                    impulse = j * normal
                    
                    # Apply impulse to ball's velocity
                    ball.vel += impulse


def main():
    """Main function to run the simulation."""
    pygame.init()
    screen_width, screen_height = 800, 800
    screen = pygame.display.set_mode((screen_width, screen_height))
    pygame.display.set_caption("Hexagon Bouncer")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 28)

    # --- Simulation State ---
    gravity = INITIAL_GRAVITY
    friction = INITIAL_FRICTION
    center = (screen_width // 2, screen_height // 2)

    # Create nested hexagons
    hexagons = []
    for i in range(HEXAGON_COUNT):
        size = HEXAGON_BASE_SIZE + i * HEXAGON_SPACING
        # Inner hexagons spin faster
        speed = (HEXAGON_COUNT - i) * 0.2
        is_outermost = (i == HEXAGON_COUNT - 1)
        hexagons.append(Hexagon(center, size, speed, is_outermost))
    
    # Create balls near the center
    balls = [Ball(center[0] + random.uniform(-10, 10), 
                  center[1] + random.uniform(-10, 10), 
                  BALL_RADIUS, 
                  random.choice(BALL_COLORS)) for _ in range(BALL_COUNT)]

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    gravity += 0.05
                elif event.key == pygame.K_DOWN:
                    gravity = max(0, gravity - 0.05)
                elif event.key == pygame.K_RIGHT:
                    friction = min(1.0, friction + 0.001)
                elif event.key == pygame.K_LEFT:
                    friction = max(0.9, friction - 0.001)
                elif event.key == pygame.K_r: # Reset
                    main()
                    return


        # --- Update simulation state ---
        for hexa in hexagons:
            hexa.update()

        for ball in balls:
            ball.update(gravity, friction)
            handle_collisions(ball, hexagons)

        # --- Drawing ---
        screen.fill(BLACK)

        for hexa in hexagons:
            hexa.draw(screen)
        
        for ball in balls:
            ball.draw(screen)

        # Display parameters on screen
        gravity_text = font.render(f"Gravity: {gravity:.2f} (Up/Down Arrows)", True, GRAY)
        friction_text = font.render(f"Friction: {friction:.3f} (Left/Right Arrows)", True, GRAY)
        reset_text = font.render("Press 'R' to Reset", True, GRAY)
        screen.blit(gravity_text, (10, 10))
        screen.blit(friction_text, (10, 40))
        screen.blit(reset_text, (10, 70))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == '__main__':
    main()
