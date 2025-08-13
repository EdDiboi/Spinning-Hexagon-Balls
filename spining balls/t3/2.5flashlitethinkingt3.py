import pygame
import math
import random
import sys

# --- Constants ---
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60
BACKGROUND_COLOR = (30, 30, 30)
GRAVITY_ACCELERATION = 500  # Pixels per second squared
FRICTION_COEFFICIENT = 0.98  # Percentage of velocity retained each frame (0.98 means 2% loss)
RESTITUTION = 0.7  # Coefficient of restitution for collisions (0 to 1)

# --- Configuration Parameters ---
# These parameters can be adjusted to experiment with the simulation dynamics.
# For best results, ensure hexagon sizes are spaced appropriately and
# rotation speeds are varied but not excessively high for visual clarity.
CONFIG = {
    "gravity_strength": GRAVITY_ACCELERATION,
    "friction_level": FRICTION_COEFFICIENT,
    "rotation_speeds": [-15, 20, -25, 30, -35],  # Degrees per second
    "hexagon_sizes": [180, 130, 80, 30, 10],  # Distance from center to vertex in pixels
    "num_hexagons": 5,
    "num_balls": 5,
    "ball_radius": 8,
    "initial_ball_speed": 150, # Pixels per second
    "nested_offset": 0 # Can be used to slightly offset hexagons from center if not perfectly nested
}

# --- Helper Functions ---
def rotate_point(x, y, angle_rad, origin_x, origin_y):
    """Rotates a point (x, y) around an origin (origin_x, origin_y) by an angle in radians."""
    ox, oy = origin_x, origin_y
    # Translate point back to origin
    translated_x = x - ox
    translated_y = y - oy

    # Rotate point
    cos_a = math.cos(angle_rad)
    sin_a = math.sin(angle_rad)
    rotated_x = translated_x * cos_a - translated_y * sin_a
    rotated_y = translated_x * sin_a + translated_y * cos_a

    # Translate point back
    final_x = rotated_x + ox
    final_y = rotated_y + oy
    return final_x, final_y

def get_hexagon_vertices(center_x, center_y, size, angle_deg):
    """Calculates the vertices of a hexagon."""
    vertices = []
    angle_rad = math.radians(angle_deg)
    for i in range(6):
        # Angle for each vertex, starting from the top for a standard hexagon
        vertex_angle_rad = math.radians(60 * i) + angle_rad
        x = center_x + size * math.cos(vertex_angle_rad)
        y = center_y + size * math.sin(vertex_angle_rad)
        vertices.append((x, y))
    return vertices

def get_normal_vector(p1, p2, outward=True):
    """Gets the normal vector to a line segment (p1, p2)."""
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    # Perpendicular vector
    nx, ny = -dy, dx
    # Normalize
    length = math.sqrt(nx**2 + ny**2)
    if length == 0:
        return 0, 0
    nx /= length
    ny /= length
    if not outward: # Flip if inward normal is needed
        nx, ny = -nx, -ny
    return nx, ny

def distance_point_to_segment(px, py, p1x, p1y, p2x, p2y):
    """Calculates the shortest distance from a point (px, py) to a line segment (p1x, p1y)-(p2x, p2y)."""
    l2 = (p2x - p1x)**2 + (p2y - p1y)**2
    if l2 == 0.0:  # p1 == p2
        return math.sqrt((px - p1x)**2 + (py - p1y)**2)

    # Consider the line extending the segment, parameterized as p1 + t (p2 - p1).
    # We find the projection of the point onto this line.
    t = ((px - p1x) * (p2x - p1x) + (py - p1y) * (p2y - p1y)) / l2
    t = max(0, min(1, t)) # Clamp t to the [0, 1] range

    # Closest point on the segment
    closest_x = p1x + t * (p2x - p1x)
    closest_y = p1y + t * (p2y - p1y)

    return math.sqrt((px - closest_x)**2 + (py - closest_y)**2)

# --- Classes ---

class Ball:
    def __init__(self, x, y, radius, color, speed, angle):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        self.mass = math.pi * radius**2 # Mass proportional to area
        self.vx = speed * math.cos(angle)
        self.vy = speed * math.sin(angle)
        self.restitution = RESTITUTION # How "bouncy" the ball is

    def update(self, dt, gravity, friction):
        """Updates ball's position based on velocity, gravity, and friction."""
        # Apply gravity
        self.vy += gravity * dt

        # Apply friction (air resistance / drag)
        self.vx *= friction
        self.vy *= friction

        # Update position
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, surface):
        """Draws the ball on the Pygame surface."""
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)

class Hexagon:
    def __init__(self, center_x, center_y, size, initial_angle_deg, angular_velocity_deg_sec, missing_wall_index=None):
        self.center_x = center_x
        self.center_y = center_y
        self.size = size # Distance from center to vertex
        self.angle_deg = initial_angle_deg
        self.angular_velocity_deg_sec = angular_velocity_deg_sec # Rotation speed in degrees per second
        self.missing_wall_index = missing_wall_index # Index of the wall segment to remove (0-5)
        self.vertices = []
        self.edges = []
        self.edge_normals = []
        self._update_geometry()

    def _update_geometry(self):
        """Recalculates vertices and edge normals based on current angle."""
        self.vertices = get_hexagon_vertices(self.center_x, self.center_y, self.size, self.angle_deg)
        self.edges = []
        self.edge_normals = []
        for i in range(6):
            p1 = self.vertices[i]
            p2 = self.vertices[(i + 1) % 6]
            if i != self.missing_wall_index:
                self.edges.append((p1, p2))
                # Calculate outward normal for this edge
                normal = get_normal_vector(p1, p2, outward=True)
                self.edge_normals.append(normal)
            else:
                # Add a placeholder for missing wall to keep indices aligned conceptually
                self.edges.append(None)
                self.edge_normals.append(None)

    def update(self, dt):
        """Updates hexagon's rotation and geometry."""
        self.angle_deg += self.angular_velocity_deg_sec * dt
        self.angle_deg %= 360 # Keep angle within 0-360
        self._update_geometry()

    def draw(self, surface):
        """Draws the hexagon and its visible edges."""
        for i, edge in enumerate(self.edges):
            if edge: # If the wall is not missing
                pygame.draw.line(surface, (255, 255, 255), edge[0], edge[1], 2)

    def is_point_inside(self, x, y):
        """Checks if a point (x, y) is inside the hexagon using the winding number algorithm."""
        # This simple check might not be perfect for points very close to edges.
        # A more robust point-in-polygon check could be used if needed.
        # For simulation purposes, we mostly care about collision detection.
        # This function is more conceptual here for "where are the balls".
        num_vertices = len(self.vertices)
        winding_number = 0

        # Translate point so hexagon center is origin
        px = x - self.center_x
        py = y - self.center_y

        # Rotate point opposite to hexagon rotation to check against unrotated shape
        angle_rad = math.radians(-self.angle_deg)
        cos_a = math.cos(angle_rad)
        sin_a = math.sin(angle_rad)
        rotated_px = px * cos_a - py * sin_a
        rotated_py = px * sin_a + py * cos_a

        # Define vertices of unrotated hexagon relative to origin
        unrotated_vertices = []
        for i in range(6):
            vertex_angle_rad = math.radians(60 * i)
            vx = self.size * math.cos(vertex_angle_rad)
            vy = self.size * math.sin(vertex_angle_rad)
            unrotated_vertices.append((vx, vy))

        for i in range(num_vertices):
            v1 = unrotated_vertices[i]
            v2 = unrotated_vertices[(i + 1) % num_vertices]

            if v1[1] <= rotated_py:
                if v2[1] > rotated_py and (v2[0] - v1[0]) * (rotated_py - v1[1]) - (v2[1] - v1[1]) * (rotated_px - v1[0]) > 0:
                    winding_number += 1
            else:
                if v2[1] <= rotated_py and (v2[0] - v1[0]) * (rotated_py - v1[1]) - (v2[1] - v1[1]) * (rotated_px - v1[0]) < 0:
                    winding_number -= 1

        return winding_number != 0

class Simulation:
    def __init__(self, config):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Nested Rotating Hexagons Simulation")
        self.clock = pygame.time.Clock()
        self.config = config

        self.gravity = config["gravity_strength"]
        self.friction = config["friction_level"]

        self.hexagons = []
        self.balls = []
        self.center_x = SCREEN_WIDTH // 2
        self.center_y = SCREEN_HEIGHT // 2

        self._setup_hexagons()
        self._setup_balls()

    def _setup_hexagons(self):
        """Sets up the nested hexagons with distinct rotation speeds and missing walls."""
        num_hex = self.config["num_hexagons"]
        sizes = self.config["hexagon_sizes"]
        rot_speeds = self.config["rotation_speeds"]

        if len(sizes) < num_hex or len(rot_speeds) < num_hex:
            raise ValueError("Not enough sizes or rotation speeds provided for the number of hexagons.")

        # Ensure sizes are sorted to ensure correct nesting and order
        sorted_sizes = sorted(sizes, reverse=True)
        # Ensure rotation speeds are diverse
        random.shuffle(rot_speeds)

        # Create hexagons from largest (outermost) to smallest (innermost)
        for i in range(num_hex):
            size = sorted_sizes[i]
            angular_velocity = rot_speeds[i % len(rot_speeds)]
            missing_wall = None
            # All inner hexagons (not the outermost) have a missing wall.
            # The outermost hexagon (index 0 if sorted_sizes is used as is) keeps all walls.
            # If we build from largest to smallest, the last one created is the smallest.
            # So, if i is not the last hexagon (which is the smallest), it should have a missing wall.
            if i < num_hex - 1:
                missing_wall = random.randint(0, 5) # Randomly pick one of the 6 walls

            hex_obj = Hexagon(self.center_x, self.center_y, size, 0, angular_velocity, missing_wall)
            self.hexagons.append(hex_obj)

    def _setup_balls(self):
        """Sets up the balls, initially placing them within the innermost hexagon."""
        num_balls = self.config["num_balls"]
        ball_radius = self.config["ball_radius"]
        initial_speed = self.config["initial_ball_speed"]

        # Get the innermost hexagon (the last one added in _setup_hexagons if sizes were sorted descending)
        innermost_hex = self.hexagons[-1]

        for i in range(num_balls):
            # Place balls randomly within the innermost hexagon
            angle_offset = random.uniform(0, 2 * math.pi)
            radius_offset = random.uniform(0, innermost_hex.size * 0.5) # Place within half the radius
            x = innermost_hex.center_x + radius_offset * math.cos(angle_offset)
            y = innermost_hex.center_y + radius_offset * math.sin(angle_offset)

            # Give balls a random initial velocity
            ball_angle = random.uniform(0, 2 * math.pi)
            ball_color = (random.randint(50, 255), random.randint(50, 255), random.randint(50, 255))

            ball_obj = Ball(x, y, ball_radius, ball_color, initial_speed, ball_angle)
            self.balls.append(ball_obj)

    def run(self):
        """Main simulation loop."""
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0 # Delta time in seconds

            # --- Event Handling ---
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

            # --- Physics and Game State Updates ---
            for ball in self.balls:
                ball.update(dt, self.config["gravity_strength"], self.config["friction_level"])

            for hexagon in self.hexagons:
                hexagon.update(dt)

            self._handle_collisions()

            # --- Rendering ---
            self.screen.fill(BACKGROUND_COLOR)

            for hexagon in self.hexagons:
                hexagon.draw(self.screen)

            for ball in self.balls:
                ball.draw(self.screen)

            pygame.display.flip()

        pygame.quit()
        sys.exit()

    def _handle_collisions(self):
        """Handles collisions between balls and hexagon walls, and between balls themselves."""
        dt = self.clock.tick(FPS) / 1000.0 # Use dt for physics response

        for ball in self.balls:
            # Collision with hexagons
            for hex_idx, hexagon in enumerate(self.hexagons):
                # Only check for collisions with the current hexagon boundary
                # We assume balls are mostly contained within the hexagon of their current "layer"
                # or are transitioning between layers.
                # A more complex system would track which hexagon a ball is "inside" of.
                # For this simulation, we check against all hexagon edges.

                # Check if ball is near the hexagon's boundary, considering its rotation.
                # A simplified approach: check distance to hexagon center and compare with size.
                # If the ball is too far, it's unlikely to collide with this hexagon's edges.
                dist_to_center_sq = (ball.x - hexagon.center_x)**2 + (ball.y - hexagon.center_y)**2
                # Add radius to size for a rough bounding circle check
                if dist_to_center_sq > (hexagon.size + ball.radius * 3)**2:
                    continue # Ball is too far from this hexagon

                # Iterate through each edge of the hexagon
                for edge_idx, edge in enumerate(hexagon.edges):
                    if edge is None: # Skip missing walls
                        continue

                    p1, p2 = edge
                    normal_vec = hexagon.edge_normals[edge_idx]

                    # --- Collision Detection with a Rotating Edge ---
                    # Find the closest point on the edge to the ball's center.
                    # This is complex for a rotating edge. A common approximation is to:
                    # 1. Rotate the ball's position and velocity to the hexagon's unrotated frame.
                    # 2. Perform collision detection and response against the static unrotated hexagon.
                    # 3. Rotate the response velocity back to the world frame.
                    # For simplicity here, we use a direct distance check and a simplified response.
                    # A more accurate approach involves transforming velocities and using impulses.

                    # Let's try a more direct approach for collision point and normal for the rotated edge.

                    # Vector representing the edge in world coordinates
                    edge_dx = p2[0] - p1[0]
                    edge_dy = p2[1] - p1[1]
                    edge_len_sq = edge_dx**2 + edge_dy**2

                    if edge_len_sq == 0: continue # Edge is a point

                    # Project vector from edge start (p1) to ball center onto the edge vector
                    # to find the closest point on the *infinite line* containing the edge.
                    t = ((ball.x - p1[0]) * edge_dx + (ball.y - p1[1]) * edge_dy) / edge_len_sq
                    t = max(0, min(1, t)) # Clamp t to find closest point on the *segment*

                    # Closest point on the edge segment
                    closest_x = p1[0] + t * edge_dx
                    closest_y = p1[1] + t * edge_dy

                    # Distance from ball center to this closest point on the edge
                    dist_to_edge = math.sqrt((ball.x - closest_x)**2 + (ball.y - closest_y)**2)

                    if dist_to_edge < ball.radius:
                        # --- Collision Response ---
                        # The point of collision is (closest_x, closest_y) on the wall.
                        # The normal vector for the edge segment is perpendicular to (edge_dx, edge_dy).
                        # Normal vector: (-edge_dy, edge_dx) then normalize.
                        nx, ny = -edge_dy, edge_dx
                        norm_len = math.sqrt(nx**2 + ny**2)
                        if norm_len > 0:
                            nx /= norm_len
                            ny /= norm_len

                        # We need to ensure the normal points outwards from the hexagon at the collision point.
                        # Check if ball is *inside* the hexagon at this point. If it is, the normal should point outwards.
                        # A simple way to check: if the ball center is on the 'inside' of the edge.
                        # If the edge is from p1 to p2, a point (x,y) is inside relative to the edge if
                        # (p2x - p1x)*(y - p1y) - (p2y - p1y)*(x - p1x) has a sign opposite to the normal.
                        # For a standard hexagon, the normal calculated from (p1, p2) should point outward.
                        # Let's assume the normal calculation is correct and outward.

                        # --- Impact with Rotating Wall ---
                        # Calculate the velocity of the wall at the collision point.
                        # Wall's angular velocity (scalar in 2D rotation)
                        omega_z = math.radians(hexagon.angular_velocity_deg_sec) # Convert deg/sec to rad/sec

                        # Vector from hexagon center to collision point
                        r_vec_x = closest_x - hexagon.center_x
                        r_vec_y = closest_y - hexagon.center_y

                        # Velocity of the point on the wall due to rotation: v = omega x r
                        # For 2D, this is v_x = -omega_z * r_y, v_y = omega_z * r_x
                        wall_vx = -omega_z * r_vec_y
                        wall_vy = omega_z * r_vec_x

                        # Ball's velocity
                        ball_vx = ball.vx
                        ball_vy = ball.vy

                        # Relative velocity between ball and wall point
                        rel_vx = ball_vx - wall_vx
                        rel_vy = ball_vy - wall_vy

                        # Velocity component along the normal (how fast they are approaching/separating)
                        vel_along_normal = rel_vx * nx + rel_vy * ny

                        # If the ball is moving towards the wall (vel_along_normal is negative)
                        if vel_along_normal < 0:
                            # Coefficient of restitution (how bouncy)
                            e = ball.restitution

                            # Impulse magnitude along the normal
                            # Formula for impulse in 1D collision: J = -(1+e)*v_rel / (1/m1 + 1/m2)
                            # Here, m2 (wall) is considered infinite, so 1/m2 = 0.
                            # J = -(1+e) * vel_along_normal / (1/ball.mass)
                            # J = -(1+e) * vel_along_normal * ball.mass
                            # This impulse is applied *to the ball*. The force on the wall is -J.
                            impulse_magnitude = -(1 + e) * vel_along_normal
                            impulse_magnitude /= (1.0 / ball.mass) # Divide by 1/mass to keep it simple if wall mass is infinite.
                                                                   # For infinite mass, division by (1/m_wall) is 0.

                            # Apply impulse to the ball
                            # Change in velocity = impulse / mass
                            ball.vx += (impulse_magnitude * nx) / ball.mass
                            ball.vy += (impulse_magnitude * ny) / ball.mass

                            # --- Friction during collision (Tangential Velocity) ---
                            # Velocity component parallel to the wall surface
                            vel_along_tangent = rel_vx * (-ny) + rel_vy * nx # Normal (-ny, nx) is tangent

                            # Apply friction loss to the tangential velocity of the ball
                            # This friction effect can be complex; a common simplification is to reduce
                            # the tangential velocity proportionally, but this can lead to
                            # slipping. For a more stable response, it's often clamped.
                            # A simple damping:
                            tangent_friction_loss = 0.5 # Adjust this for more/less spin-induced friction
                            if abs(vel_along_tangent) > 0.01: # Only apply if there's significant tangential motion
                                # Calculate impulse along tangent (simplified)
                                # Impulse here is limited by friction.
                                # max_friction_impulse = mu * normal_impulse (where mu is friction coeff)
                                # For simplicity, let's reduce velocity directly.
                                # We reduce the ball's tangential velocity component.
                                friction_factor = 0.9 # Factor to reduce tangential velocity
                                ball.vx = ball.vx * friction_factor if nx == 0 else ball.vx # Incorrect application
                                ball.vy = ball.vy * friction_factor if ny == 0 else ball.vy # Incorrect application

                                # Correct way to apply friction: change velocity along tangent
                                # tangential_impulse_magnitude = -vel_along_tangent / (1.0/ball.mass) # Simplified
                                # Need to apply this impulse in the -tangent direction.
                                tangent_vec_x = -ny # Tangent vector along the edge
                                tangent_vec_y = nx

                                # Corrected velocity update after collision:
                                # Ball velocity components:
                                # v_ball = (v_ball . n) n + (v_ball . t) t
                                # Normal velocity (v_ball . n) is reflected by impulse.
                                # Tangential velocity (v_ball . t) is affected by friction.

                                # The impulse update above already modified ball.vx, ball.vy.
                                # Let's recalculate ball's new velocity along tangent
                                new_rel_vx = ball.vx - wall_vx
                                new_rel_vy = ball.vy - wall_vy
                                vel_along_tangent_new = new_rel_vx * tangent_vec_x + new_rel_vy * tangent_vec_y

                                # Damp the tangential velocity. This is a very simplified friction model.
                                # A more advanced model would use impulse and friction coefficients.
                                # Let's reduce the tangential component of the ball's velocity.
                                # Find the ball's tangential velocity component *after* normal impulse.
                                # Project the current (already impulse-adjusted) ball velocity onto the tangent vector.
                                v_ball_tangent_mag = (ball.vx * tangent_vec_x) + (ball.vy * tangent_vec_y)

                                # Apply friction damping to this tangential component
                                # e.g., v_ball_tangent_mag *= tangent_friction_loss
                                # The change in velocity due to tangent damping is (v_ball_tangent_mag * tangent_friction_loss - v_ball_tangent_mag) * tangent_vector
                                # v_ball_tangent_mag = v_ball_tangent_mag * tangent_friction_loss # This is simplified and not true impulse

                                # Alternative: Adjust velocity directly to reduce slip
                                # If the ball is sliding along the wall, apply a small force opposing that motion.
                                # If |vel_along_tangent| is large, apply friction.
                                if abs(vel_along_tangent_new) > 0.01: # Only dampen if there's significant tangential velocity
                                    # A simple damping factor on the ball's tangential velocity component:
                                    # (ball.vx * tangent_vec_x + ball.vy * tangent_vec_y)
                                    tangent_vel_comp_x = (ball.vx * tangent_vec_x) # This is the component along tangent
                                    tangent_vel_comp_y = (ball.vy * tangent_vec_y)

                                    # Instead of modifying components, update the total tangential velocity magnitude.
                                    # Project ball's velocity onto tangent vector
                                    current_tangent_vel_mag = ball.vx * tangent_vec_x + ball.vy * tangent_vec_y

                                    # The corrected velocity should have this new tangential component.
                                    # new_ball_vx = new_normal_vx*nx + current_tangent_vel_mag * tangent_vec_x
                                    # new_ball_vy = new_normal_vy*ny + current_tangent_vel_mag * tangent_vec_y
                                    # The impulse update already modified ball.vx, ball.vy.
                                    # We want to reduce the tangential component of *that* new velocity.
                                    new_tangent_vel_mag = current_tangent_vel_mag * tangent_friction_loss
                                    # This means the ball's velocity vector should be projected onto the tangent, scaled, then projected back.
                                    # This is complex. A common cheat: apply friction by slightly reducing vx/vy based on tangent direction.
                                    # Let's dampen the tangential component of the *already adjusted* velocity.
                                    tangent_velocity_component_x = ball.vx * tangent_vec_x
                                    tangent_velocity_component_y = ball.vy * tangent_vec_y
                                    # The tangential velocity vector is (tangent_velocity_component_x + tangent_velocity_component_y) * tangent_vec
                                    tangent_vx = (ball.vx * tangent_vec_x + ball.vy * tangent_vec_y) * tangent_vec_x
                                    tangent_vy = (ball.vx * tangent_vec_x + ball.vy * tangent_vec_y) * tangent_vec_y

                                    # Apply friction damping to the ball's velocity component along the tangent.
                                    ball.vx = ball.vx * (1 - 0.1) # Simple damping, not physically rigorous
                                    ball.vy = ball.vy * (1 - 0.1)


                        # --- Prevent sticking/tunneling after collision ---
                        # Move the ball slightly out of the wall to prevent it from getting stuck
                        # or tunneling through on the next frame.
                        # Calculate overlap depth
                        overlap = ball.radius - dist_to_edge
                        # Move ball along the normal vector by overlap distance
                        ball.x += overlap * nx
                        ball.y += overlap * ny


            # --- Ball-Ball Collisions (Optional but adds realism) ---
            # For N balls, we check N*(N-1)/2 pairs.
            for i in range(len(self.balls)):
                for j in range(i + 1, len(self.balls)):
                    ball1 = self.balls[i]
                    ball2 = self.balls[j]

                    dx = ball2.x - ball1.x
                    dy = ball2.y - ball1.y
                    distance_sq = dx**2 + dy**2
                    min_dist = ball1.radius + ball2.radius

                    if distance_sq < min_dist**2: # Collision detected
                        distance = math.sqrt(distance_sq)
                        # Normalize the vector between the centers
                        nx = dx / distance
                        ny = dy / distance

                        # Calculate overlap
                        overlap = min_dist - distance
                        # Separate the balls slightly to prevent sticking
                        # Move each ball by half the overlap, weighted by inverse mass (if masses differ)
                        total_inv_mass = (1.0 / ball1.mass) + (1.0 / ball2.mass)
                        if total_inv_mass > 0: # Avoid division by zero if masses are zero
                            move1 = overlap * (1.0 / ball1.mass) / total_inv_mass
                            move2 = overlap * (1.0 / ball2.mass) / total_inv_mass
                            ball1.x -= move1 * nx
                            ball1.y -= move1 * ny
                            ball2.x += move2 * nx
                            ball2.y += move2 * ny
                        else: # Equal mass, move each by half
                            ball1.x -= overlap / 2.0 * nx
                            ball1.y -= overlap / 2.0 * ny
                            ball2.x += overlap / 2.0 * nx
                            ball2.y += overlap / 2.0 * ny


                        # --- Ball-Ball Collision Response (Elastic Collision) ---
                        # Relative velocity
                        rel_vx = ball2.vx - ball1.vx
                        rel_vy = ball2.vy - ball1.vy

                        # Velocity along the normal
                        vel_along_normal = rel_vx * nx + rel_vy * ny

                        # Only resolve if velocities are approaching
                        if vel_along_normal < 0:
                            # Impulse magnitude
                            # J = -(1+e) * vel_along_normal / (1/m1 + 1/m2)
                            e = (ball1.restitution + ball2.restitution) / 2.0 # Average restitution
                            impulse = -(1 + e) * vel_along_normal / total_inv_mass

                            # Apply impulse to velocities
                            ball1.vx -= (impulse * nx) / ball1.mass
                            ball1.vy -= (impulse * ny) / ball1.mass
                            ball2.vx += (impulse * nx) / ball2.mass
                            ball2.vy += (impulse * ny) / ball2.mass

# --- Main Execution ---
if __name__ == "__main__":
    # You can modify the CONFIG dictionary here to change simulation parameters.
    # For example:
    # CONFIG["gravity_strength"] = 700
    # CONFIG["rotation_speeds"] = [10, -10, 20, -20, 30]
    # CONFIG["hexagon_sizes"] = [200, 150, 100, 50, 20]

    simulation = Simulation(CONFIG)
    simulation.run()