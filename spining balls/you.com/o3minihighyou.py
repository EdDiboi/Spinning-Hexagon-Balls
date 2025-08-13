import pygame
import math
import random
from pygame.math import Vector2

# ========================
# Adjustable Simulation Parameters
# ========================
SCREEN_WIDTH, SCREEN_HEIGHT = 800, 800
CENTER = Vector2(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)

# Physics parameters (adjust these to experiment)
GRAVITY = 200                # Downward acceleration (pixels/s^2)
AIR_FRICTION = 0.001         # Global friction damping applied each update
COLLISION_FRICTION = 0.2     # Friction applied on collision tangential component
RESTITUTION = 0.9            # Bounciness in collisions

# Hexagon parameters
NUM_HEXAGONS = 4             # Total nested hexagons (outermost is fully closed)
INNER_RADIUS = 50            # Radius for the innermost hexagon (circumscribed circle)
RADIUS_INCREMENT = 50        # Increase in hexagon size for each level

# Rotation speeds (radians per second) for each hexagon
ROTATION_SPEEDS = [0.2, -0.3, 0.4, -0.5]

# Ball parameters
NUM_BALLS = 5
BALL_RADIUS = 10
BALL_COLORS = [(255, 0, 0), (0, 200, 0), (0, 100, 255), (255, 255, 0), (160, 32, 240)]

# ========================
# Helper Functions
# ========================
def closest_point_on_segment(a, b, p):
    """Return the closest point on segment ab to point p."""
    ab = b - a
    if ab.length_squared() == 0:
        return a
    t = (p - a).dot(ab) / ab.length_squared()
    t = max(0, min(1, t))
    return a + t * ab

# ========================
# Hexagon Class
# ========================
class Hexagon:
    def __init__(self, radius, rot_speed, missing=None):
        self.radius = radius
        self.rot_speed = rot_speed
        self.angle = 0  # initial rotation angle (in radians)
        self.missing = missing  # missing wall index (0 to 5) or None if no wall missing
        
    def update(self, dt):
        self.angle += self.rot_speed * dt

    def get_vertices(self):
        """Calculate hexagon vertices based on current rotation angle."""
        vertices = []
        for i in range(6):
            theta = math.radians(60 * i) + self.angle
            x = CENTER.x + self.radius * math.cos(theta)
            y = CENTER.y + self.radius * math.sin(theta)
            vertices.append(Vector2(x, y))
        return vertices

# ========================
# Ball Class
# ========================
class Ball:
    def __init__(self, pos, vel, radius, color):
        self.pos = Vector2(pos)
        self.vel = Vector2(vel)
        self.radius = radius
        self.color = color

    def update(self, dt):
        # Apply gravity
        self.vel.y += GRAVITY * dt
        
        # Update position
        self.pos += self.vel * dt

        # Apply global air friction (simulate damping)
        self.vel *= (1 - AIR_FRICTION * dt)

# ========================
# Collision Detection with a Rotating Wall
# ========================
def handle_wall_collision(ball, a, b, hexagon, dt):
    """
    Check and handle collision of a ball with a wall segment (a to b) from a given hexagon.
    The hexagon rotates about the CENTER.
    """
    contact = closest_point_on_segment(a, b, ball.pos)
    distance = (ball.pos - contact).length()
    
    # Collision if ball overlaps the wall segment
    if distance < ball.radius:
        # Normal from wall contact point to ball
        if distance != 0:
            normal = (ball.pos - contact).normalize()
        else:
            # Fallback if ball center exactly equals the contact point
            normal = Vector2(0, -1)
        
        # Calculate the wall’s velocity at the contact point due to rotation.
        # Since the hexagon rotates about CENTER, the velocity is:
        # v = ω × r, where r = (contact - CENTER)
        r = contact - CENTER
        # In 2D, the perpendicular (tangent) vector is given by (-r.y, r.x)
        wall_velocity = Vector2(-hexagon.rot_speed * r.y, hexagon.rot_speed * r.x)
        
        # Compute relative velocity of the ball with respect to the wall
        rel_velocity = ball.vel - wall_velocity
        
        # Only handle if ball is moving toward the wall.
        if rel_velocity.dot(normal) < 0:
            # Decompose relative velocity into normal and tangential components.
            v_rel_normal = normal * rel_velocity.dot(normal)
            v_rel_tangent = rel_velocity - v_rel_normal
            
            # Reflect the normal component (with restitution) and reduce the tangential component by friction.
            new_rel_velocity = -RESTITUTION * v_rel_normal + (1 - COLLISION_FRICTION) * v_rel_tangent
            
            # The new ball velocity in world coordinates:
            ball.vel = wall_velocity + new_rel_velocity
            
            # Correct ball position so it no longer overlaps
            ball.pos = contact + normal * ball.radius

# ========================
# Main Simulation Function
# ========================
def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Nested Rotating Hexagons with Bouncing Balls")
    clock = pygame.time.Clock()

    # Create nested hexagons.
    hexagons = []
    for i in range(NUM_HEXAGONS):
        radius = INNER_RADIUS + i * RADIUS_INCREMENT
        rot_speed = ROTATION_SPEEDS[i % len(ROTATION_SPEEDS)]
        # For all hexagons except outermost, select one missing wall at random (an index from 0 to 5).
        missing = random.randint(0, 5) if i < NUM_HEXAGONS - 1 else None
        hexagons.append(Hexagon(radius, rot_speed, missing))
    
    # Create balls; each ball is placed within the innermost hexagon.
    balls = []
    # The maximum safe radius inside the inner hexagon (using the inscribed circle of a regular hexagon)
    inner_inscribed = INNER_RADIUS * math.cos(math.radians(30))
    for i in range(NUM_BALLS):
        angle = random.uniform(0, 2 * math.pi)
        r = random.uniform(0, inner_inscribed - BALL_RADIUS)
        pos = CENTER + Vector2(math.cos(angle) * r, math.sin(angle) * r)
        # Give the ball a random initial velocity.
        vel = Vector2(random.uniform(-100, 100), random.uniform(-50, 50))
        balls.append(Ball(pos, vel, BALL_RADIUS, BALL_COLORS[i % len(BALL_COLORS)]))

    running = True
    while running:
        dt = clock.tick(60) / 1000.0  # delta time in seconds

        # Handle events.
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # Update hexagons (rotate each)
        for hexagon in hexagons:
            hexagon.update(dt)

        # Update ball positions (apply gravity and friction)
        for ball in balls:
            ball.update(dt)

        # Check collisions for each ball with the hexagon walls.
        for hexagon in hexagons:
            vertices = hexagon.get_vertices()
            # There are six wall segments. For each segment, skip if it's the one missing.
            for i in range(6):
                if hexagon.missing is not None and i == hexagon.missing:
                    continue  # skip this wall segment, it is missing
                a = vertices[i]
                b = vertices[(i + 1) % 6]
                for ball in balls:
                    handle_wall_collision(ball, a, b, hexagon, dt)
                    
        # Clear the screen.
        screen.fill((10, 10, 30))
        
        # Draw each hexagon.
        for hexagon in hexagons:
            vertices = hexagon.get_vertices()
            # Draw each wall segment (except the missing one, if defined).
            for i in range(6):
                if hexagon.missing is not None and i == hexagon.missing:
                    # Draw a gap: you could optionally draw a small indicator of the door.
                    continue
                start = vertices[i]
                end = vertices[(i + 1) % 6]
                pygame.draw.line(screen, (200, 200, 200), start, end, 3)
        
        # Draw the balls.
        for ball in balls:
            pygame.draw.circle(screen, ball.color, (int(ball.pos.x), int(ball.pos.y)), ball.radius)

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
