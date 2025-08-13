import pygame
import math
import random

# ----------------------- Adjustable Parameters -----------------------
WIDTH, HEIGHT = 800, 800
CENTER = (WIDTH // 2, HEIGHT // 2)

# Physics parameters
GRAVITY = 0.3           # gravitational acceleration (pixels/frame²)
GLOBAL_FRICTION = 0.999  # air resistance/damping applied every frame
COLLISION_FRICTION = 0.9 # friction applied to tangential velocity on collision

# Ball parameters
BALL_RADIUS = 10
BALL_COLORS = [
    (255, 0, 0),    # Red
    (0, 255, 0),    # Green
    (0, 0, 255),    # Blue
    (255, 255, 0),  # Yellow
    (255, 0, 255)   # Magenta
]
NUM_BALLS = 5

# Hexagon parameters
# We will have several nested hexagons. The outermost (index 0) is complete,
# and each inner hexagon (indices ≥ 1) has one missing wall.
NUM_HEXAGONS = 4
# These radii serve as the circumradii (distance from center to vertices).
HEXAGON_RADII = [300, 225, 150, 75]
# Rotation speeds in radians per frame for each hexagon.
HEXAGON_ROTATION_SPEEDS = [0.005, -0.01, 0.015, -0.02]
# ---------------------------------------------------------------------

class Hexagon:
    def __init__(self, radius, rotation_speed, is_outer=False):
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.angle = 0  # current rotation angle (radians)
        # Only inner hexagons (non-outermost) have a missing wall.
        if not is_outer:
            self.missing_wall = random.randint(0, 5)
        else:
            self.missing_wall = None
    
    def update(self):
        self.angle += self.rotation_speed
    
    def get_vertices(self, center):
        """
        Computes the vertices of the hexagon given the center point
        and the current rotation angle.
        """
        vertices = []
        for i in range(6):
            theta = self.angle + i * (2 * math.pi) / 6
            x = center[0] + self.radius * math.cos(theta)
            y = center[1] + self.radius * math.sin(theta)
            vertices.append(pygame.Vector2(x, y))
        return vertices
    
    def draw(self, surface, center):
        vertices = self.get_vertices(center)
        # Draw each edge unless it is the missing wall.
        for i in range(6):
            if self.missing_wall is not None and i == self.missing_wall:
                continue  # gap for smooth exit/entrance
            start = vertices[i]
            end = vertices[(i + 1) % 6]
            pygame.draw.line(surface, (255, 255, 255), start, end, 2)

class Ball:
    def __init__(self, pos, vel, color, radius=BALL_RADIUS):
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(vel)
        self.color = color
        self.radius = radius
    
    def update(self):
        # Apply gravity.
        self.vel.y += GRAVITY
        # Update position.
        self.pos += self.vel
        # Apply global friction (air resistance/damping).
        self.vel *= GLOBAL_FRICTION
    
    def draw(self, surface):
        pygame.draw.circle(
            surface, self.color, (int(self.pos.x), int(self.pos.y)), self.radius
        )

def collide_ball_with_segment(ball, A, B, hex_center, hex_rotation_speed):
    """
    Check and resolve a collision between the ball and a wall segment defined
    by endpoints A and B. The hexagon rotates about hex_center with a given
    rotation speed; therefore, compute the wall's tangential velocity at
    the collision point.
    
    The collision is handled by:
      - Converting to the relative frame of the moving wall.
      - Reflecting the normal component of the velocity.
      - Damping the tangential component using COLLISION_FRICTION.
      - Recombining with the wall's velocity.
    """
    AB = B - A
    AP = ball.pos - A
    if AB.length_squared() == 0:
        return

    t = AP.dot(AB) / AB.length_squared()
    t = max(0, min(1, t))
    closest = A + AB * t

    # Distance from the ball center to the closest point on the segment.
    dist = (ball.pos - closest).length()
    if dist < ball.radius:
        # Compute collision normal (from the wall to the ball).
        if dist != 0:
            normal = (ball.pos - closest).normalize()
        else:
            # If the ball's center is exactly on the wall, use the vector
            # from the hexagon center to the ball.
            normal = (ball.pos - pygame.Vector2(hex_center)).normalize()
        
        # Calculate the wall’s velocity at the collision point.
        rvec = closest - pygame.Vector2(hex_center)
        # The tangential (perpendicular) velocity due to rotation:
        wall_velocity = pygame.Vector2(-rvec.y, rvec.x) * hex_rotation_speed
        
        # Compute the ball’s relative velocity with respect to the wall.
        rel_vel = ball.vel - wall_velocity
        
        # Only respond if the ball is moving into the wall.
        if rel_vel.dot(normal) < 0:
            # Push the ball out of the wall to resolve penetration.
            penetration_depth = ball.radius - dist
            ball.pos += normal * penetration_depth
            
            # Decompose the relative velocity into normal and tangential parts.
            rel_vel_normal = normal * rel_vel.dot(normal)
            rel_vel_tangent = rel_vel - rel_vel_normal
            
            # Reflect the normal component and dampen the tangential part.
            new_rel_vel = -rel_vel_normal + rel_vel_tangent * COLLISION_FRICTION
            
            # Transform back to absolute velocity (by re-adding the wall's velocity).
            ball.vel = new_rel_vel + wall_velocity

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Bouncing Balls in Nested Rotating Hexagons")
    clock = pygame.time.Clock()

    # Create hexagons.
    hexagons = []
    for i in range(NUM_HEXAGONS):
        is_outer = (i == 0)  # outermost hexagon is complete
        hexagon = Hexagon(HEXAGON_RADII[i], HEXAGON_ROTATION_SPEEDS[i], is_outer)
        hexagons.append(hexagon)

    # Initialize balls inside the innermost hexagon.
    # Use the incircle radius (inner circle fully contained in the hexagon)
    # to ensure the ball spawns completely inside.
    innermost_incircle = HEXAGON_RADII[-1] * math.cos(math.pi / 6)
    balls = []
    for i in range(NUM_BALLS):
        angle = random.uniform(0, 2 * math.pi)
        r = random.uniform(0, innermost_incircle - BALL_RADIUS)
        pos = (
            CENTER[0] + r * math.cos(angle),
            CENTER[1] + r * math.sin(angle)
        )
        # Provide a small random initial velocity.
        vel = (random.uniform(-2, 2), random.uniform(-2, 2))
        ball = Ball(pos, vel, BALL_COLORS[i % len(BALL_COLORS)])
        balls.append(ball)

    # Main simulation loop.
    running = True
    while running:
        clock.tick(60)  # 60 FPS

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # Update hexagon rotations.
        for hexagon in hexagons:
            hexagon.update()

        # Update ball positions and check for collisions.
        for ball in balls:
            ball.update()

            # Check the ball's collision with each hexagon's walls.
            for hexagon in hexagons:
                vertices = hexagon.get_vertices(CENTER)
                for i in range(6):
                    # Skip the wall if it is the designated opening.
                    if hexagon.missing_wall is not None and i == hexagon.missing_wall:
                        continue
                    A = vertices[i]
                    B = vertices[(i + 1) % 6]
                    collide_ball_with_segment(ball, A, B, CENTER,
                                              hexagon.rotation_speed)

        # Render the scene.
        screen.fill((0, 0, 0))
        for hexagon in hexagons:
            hexagon.draw(screen, CENTER)
        for ball in balls:
            ball.draw(screen)
        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()