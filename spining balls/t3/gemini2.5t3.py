import pygame
import numpy as np
import random
import math

# --- ADJUSTABLE PARAMETERS ---
# Feel free to experiment with these values to change the simulation's behavior.
PARAMS = {
    # Physics settings
    "gravity": 250.0,  # Strength of gravity pulling balls down
    "friction": 0.999,  # Energy loss factor for ball velocity (1.0 = no friction)
    "ball_restitution": 0.85,  # Bounciness of balls (0.0-1.0)

    # Object settings
    "num_balls": 5,
    "ball_radius": 8,
    "hexagon_sizes": [80, 160, 240, 320],  # Radii of the nested hexagons
    # Speeds in radians/sec. Positive is counter-clockwise.
    "rotation_speeds": [0.6, -0.45, 0.3, -0.15],
    "hexagon_line_width": 4,

    # Display settings
    "screen_width": 800,
    "screen_height": 800,
    "fps": 60,
    "bg_color": (10, 20, 40),  # Dark blue background
}

# --- COLOR PALETTE ---
COLORS = {
    "ball_colors": [
        (255, 87, 34),  # Deep Orange
        (3, 169, 244),  # Light Blue
        (255, 235, 59),  # Yellow
        (156, 39, 176),  # Purple
        (76, 175, 80),  # Green
    ],
    "hexagon_colors": [
        (224, 247, 250),  # Cyan light
        (128, 222, 234),
        (77, 208, 225),
        (38, 198, 218),  # Cyan dark
    ],
}


class Ball:
    """Represents a single bouncing ball in the simulation."""

    def __init__(self, position, radius, color):
        self.pos = np.array(position, dtype=float)
        self.vel = np.array([0.0, 0.0], dtype=float)
        self.radius = radius
        self.color = color
        self.mass = 1.0  # Mass is constant for simplicity

    def update(self, dt, gravity):
        """Updates the ball's position and velocity."""
        # Apply gravity
        self.vel[1] += gravity * dt
        # Apply friction
        self.vel *= PARAMS["friction"]
        # Update position
        self.pos += self.vel * dt

    def draw(self, screen):
        """Draws the ball on the screen."""
        pygame.draw.circle(
            screen,
            self.color,
            self.pos.astype(int),
            self.radius,
        )


class Hexagon:
    """Represents a single rotating hexagon."""

    def __init__(
        self, center, radius, rotation_speed, color, line_width, is_outermost
    ):
        self.center = np.array(center, dtype=float)
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.color = color
        self.line_width = line_width
        self.angle = 0.0
        # The outermost hexagon has no missing walls
        self.missing_wall_index = (
            None if is_outermost else random.randint(0, 5)
        )

    def update(self, dt):
        """Updates the hexagon's rotation angle."""
        self.angle += self.rotation_speed * dt
        self.angle %= 2 * math.pi

    def get_vertices(self):
        """Calculates the current positions of the 6 vertices."""
        vertices = []
        for i in range(6):
            theta = self.angle + (i * math.pi / 3)
            x = self.center[0] + self.radius * math.cos(theta)
            y = self.center[1] + self.radius * math.sin(theta)
            vertices.append(np.array([x, y]))
        return vertices

    def get_walls(self):
        """Returns a list of line segments representing the walls."""
        vertices = self.get_vertices()
        walls = []
        for i in range(6):
            if i != self.missing_wall_index:
                start_point = vertices[i]
                end_point = vertices[(i + 1) % 6]
                walls.append((start_point, end_point))
        return walls

    def draw(self, screen):
        """Draws the hexagon's walls on the screen."""
        for start, end in self.get_walls():
            pygame.draw.line(
                screen,
                self.color,
                start.astype(int),
                end.astype(int),
                self.line_width,
            )


def handle_collisions(ball, hexagons):
    """Detects and resolves collisions between a ball and hexagon walls."""
    for hexagon in hexagons:
        for wall_start, wall_end in hexagon.get_walls():
            # Vector from wall start to ball center
            ac = ball.pos - wall_start
            # Vector representing the wall segment
            ab = wall_end - wall_start
            # Project ball's position onto the wall vector to find the closest point
            t = np.dot(ac, ab) / np.dot(ab, ab)
            # Clamp t to be on the segment [0, 1]
            t = np.clip(t, 0, 1)

            closest_point = wall_start + t * ab
            dist_vec = ball.pos - closest_point
            distance = np.linalg.norm(dist_vec)

            if distance < ball.radius:
                # --- Collision Detected ---
                # 1. Resolve overlap to prevent sinking
                overlap = ball.radius - distance
                normal = dist_vec / distance
                ball.pos += normal * overlap

                # 2. Calculate wall velocity at the point of collision
                # This is due to the hexagon's rotation
                r_collision = closest_point - hexagon.center
                omega = hexagon.rotation_speed
                # 2D cross-product equivalent for v = ω x r
                wall_velocity = np.array(
                    [-omega * r_collision[1], omega * r_collision[0]]
                )

                # 3. Calculate relative velocity
                relative_velocity = ball.vel - wall_velocity

                # 4. Calculate and apply impulse
                # We only apply impulse if objects are moving towards each other
                vel_along_normal = np.dot(relative_velocity, normal)
                if vel_along_normal < 0:
                    e = PARAMS["ball_restitution"]
                    # Impulse formula for collision with an infinitely massive object
                    j = -(1 + e) * vel_along_normal
                    impulse = j * normal
                    ball.vel += impulse


def main():
    """Main function to run the simulation."""
    pygame.init()
    screen = pygame.display.set_mode(
        (PARAMS["screen_width"], PARAMS["screen_height"])
    )
    pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")
    clock = pygame.time.Clock()

    center_point = (
        PARAMS["screen_width"] / 2,
        PARAMS["screen_height"] / 2,
    )

    # --- Create Hexagons ---
    hexagons = []
    num_hexagons = len(PARAMS["hexagon_sizes"])
    for i, size in enumerate(PARAMS["hexagon_sizes"]):
        is_outermost = i == num_hexagons - 1
        hexagons.append(
            Hexagon(
                center=center_point,
                radius=size,
                rotation_speed=PARAMS["rotation_speeds"][i],
                color=COLORS["hexagon_colors"][i],
                line_width=PARAMS["hexagon_line_width"],
                is_outermost=is_outermost,
            )
        )

    # --- Create Balls ---
    balls = []
    innermost_radius = PARAMS["hexagon_sizes"][0]
    for i in range(PARAMS["num_balls"]):
        # Start balls randomly within the innermost hexagon
        angle = random.uniform(0, 2 * math.pi)
        rad = random.uniform(0, innermost_radius * 0.8)
        pos = (
            center_point[0] + rad * math.cos(angle),
            center_point[1] + rad * math.sin(angle),
        )
        balls.append(
            Ball(
                position=pos,
                radius=PARAMS["ball_radius"],
                color=COLORS["ball_colors"][i % len(COLORS["ball_colors"])],
            )
        )

    # --- Main Game Loop ---
    running = True
    while running:
        # Time delta for frame-rate independent physics
        dt = clock.tick(PARAMS["fps"]) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        # --- Update Simulation State ---
        for hexagon in hexagons:
            hexagon.update(dt)

        for ball in balls:
            ball.update(dt, PARAMS["gravity"])
            handle_collisions(ball, hexagons)

        # --- Draw Everything ---
        screen.fill(PARAMS["bg_color"])

        for hexagon in hexagons:
            hexagon.draw(screen)

        for ball in balls:
            ball.draw(screen)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()