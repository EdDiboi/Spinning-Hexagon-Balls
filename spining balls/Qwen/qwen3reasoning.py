import pygame
import math
import random
import sys

# Initialize Pygame
pygame.init()
screen_width, screen_height = 800, 600
screen = pygame.display.set_mode((screen_width, screen_height))
pygame.display.set_caption("Rotating Hexagons with Bouncing Balls")

# Adjustable Parameters
gravity_strength = 0.5
friction_level = 0.99
hexagon_radii = [100, 180, 260]  # Inner to outer
hexagon_rotation_speeds = [0.01, 0.015, 0.02]  # Radians per frame
ball_radius = 10
num_balls = 5
ball_colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]

# Center of all hexagons
center_x, center_y = screen_width // 2, screen_height // 2

# Generate Hexagons
hexagons = []
for i, radius in enumerate(hexagon_radii):
    missing_wall = None if i == len(hexagon_radii) - 1 else random.randint(0, 5)
    hexagons.append({
        'radius': radius,
        'rotation_angle': 0.0,
        'rotation_speed': hexagon_rotation_speeds[i],
        'missing_wall': missing_wall
    })

# Generate Balls (start inside the innermost hexagon)
balls = []
for _ in range(num_balls):
    # Generate random point inside the innermost hexagon
    r_inner = hexagon_radii[0] * math.sqrt(3) / 2 * 0.9
    angle = random.uniform(0, 2 * math.pi)
    dist = random.uniform(0, r_inner)
    x = center_x + dist * math.cos(angle)
    y = center_y + dist * math.sin(angle)
    vx = random.uniform(-1, 1)
    vy = random.uniform(-1, 1)
    color = random.choice(ball_colors)
    balls.append({'x': x, 'y': y, 'vx': vx, 'vy': vy, 'color': color})

# Simulation Loop
clock = pygame.time.Clock()
running = True
while running:
    dt = clock.tick(60)  # 60 FPS

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Update hexagon rotation angles
    for h in hexagons:
        h['rotation_angle'] += h['rotation_speed']

    # Update balls' positions
    for ball in balls:
        ball['vy'] += gravity_strength
        ball['vx'] *= friction_level
        ball['vy'] *= friction_level
        ball['x'] += ball['vx']
        ball['y'] += ball['vy']

    # Collision detection with walls
    for ball in balls:
        for h in hexagons:
            radius = h['radius']
            rot_angle = h['rotation_angle']
            missing = h['missing_wall']
            vertices = []
            for k in range(6):
                angle = rot_angle + k * math.pi / 3
                x = center_x + radius * math.cos(angle)
                y = center_y + radius * math.sin(angle)
                vertices.append((x, y))
            for wall_idx in range(6):
                if missing is not None and wall_idx == missing:
                    continue
                A = vertices[wall_idx]
                B = vertices[(wall_idx + 1) % 6]
                Ax, Ay = A
                Bx, By = B
                dx = Bx - Ax
                dy = By - Ay
                px, py = ball['x'], ball['y']
                APx = px - Ax
                APy = py - Ay
                ab_len_sq = dx * dx + dy * dy
                if ab_len_sq == 0:
                    continue
                t = (APx * dx + APy * dy) / ab_len_sq
                t = max(0.0, min(1.0, t))
                Qx = Ax + t * dx
                Qy = Ay + t * dy
                dx_ball = px - Qx
                dy_ball = py - Qy
                dist_sq = dx_ball * dx_ball + dy_ball * dy_ball
                if dist_sq <= ball_radius * ball_radius:
                    # Compute normal vector
                    normal_x = -dy / radius
                    normal_y = dx / radius
                    # Wall velocity at contact point
                    omega = h['rotation_speed']
                    Vw_x = -omega * (Qy - center_y)
                    Vw_y = omega * (Qx - center_x)
                    # Compute dot products
                    dot_vn = ball['vx'] * normal_x + ball['vy'] * normal_y
                    dot_wn = Vw_x * normal_x + Vw_y * normal_y
                    factor = 2 * (dot_vn - dot_wn)
                    # Update velocity
                    ball['vx'] -= factor * normal_x
                    ball['vy'] -= factor * normal_y
                    # Adjust position to prevent sticking
                    dist = math.sqrt(dist_sq)
                    penetration = ball_radius - dist
                    ball['x'] += normal_x * penetration
                    ball['y'] += normal_y * penetration

    # Ball-to-Ball Collisions
    for i in range(len(balls)):
        for j in range(i + 1, len(balls)):
            b1 = balls[i]
            b2 = balls[j]
            dx = b2['x'] - b1['x']
            dy = b2['y'] - b1['y']
            dist_sq = dx * dx + dy * dy
            if dist_sq < (2 * ball_radius) ** 2:
                dist = max(math.sqrt(dist_sq), 1e-5)
                nx = dx / dist
                ny = dy / dist
                rel_vx = b1['vx'] - b2['vx']
                rel_vy = b1['vy'] - b2['vy']
                rel_vn = rel_vx * nx + rel_vy * ny
                if rel_vn > 0:
                    continue
                impulse = 2 * rel_vn
                b1['vx'] -= impulse * nx
                b1['vy'] -= impulse * ny
                b2['vx'] += impulse * nx
                b2['vy'] += impulse * ny
                # Adjust position
                overlap = 2 * ball_radius - dist
                b1['x'] -= overlap * nx / 2
                b1['y'] -= overlap * ny / 2
                b2['x'] += overlap * nx / 2
                b2['y'] += overlap * ny / 2

    # Drawing
    screen.fill((0, 0, 0))  # Black background
    for h in hexagons:
        radius = h['radius']
        rot_angle = h['rotation_angle']
        missing = h['missing_wall']
        vertices = []
        for k in range(6):
            angle = rot_angle + k * math.pi / 3
            x = center_x + radius * math.cos(angle)
            y = center_y + radius * math.sin(angle)
            vertices.append((x, y))
        for wall_idx in range(6):
            if missing is not None and wall_idx == missing:
                continue
            A = vertices[wall_idx]
            B = vertices[(wall_idx + 1) % 6]
            pygame.draw.line(screen, (255, 255, 255), A, B, 2)
    for ball in balls:
        pygame.draw.circle(screen, ball['color'], (int(ball['x']), int(ball['y'])), ball_radius)
    pygame.display.flip()

pygame.quit()
sys.exit()