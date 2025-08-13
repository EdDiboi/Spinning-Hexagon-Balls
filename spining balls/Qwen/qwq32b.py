import pygame
import math
import random

def closest_point_on_segment(p1, p2, point):
    x, y = point
    x1, y1 = p1
    x2, y2 = p2

    dx = x2 - x1
    dy = y2 - y1

    t_x = x - x1
    t_y = y - y1

    dot = t_x * dx + t_y * dy
    if dot <= 0:
        return (x1, y1)
    len_sq = dx*dx + dy*dy
    if dot >= len_sq:
        return (x2, y2)
    t = dot / len_sq
    closest_x = x1 + t * dx
    closest_y = y1 + t * dy
    return (closest_x, closest_y)

class Hexagon:
    def __init__(self, cx, cy, radius, omega, missing_wall):
        self.cx = cx
        self.cy = cy
        self.radius = radius
        self.omega = omega
        self.theta = 0.0
        self.missing_wall = missing_wall
        self.edges = []

    def update(self, delta_time):
        self.theta += self.omega * delta_time
        vertices = []
        for i in range(6):
            angle = self.theta + (i * 2 * math.pi / 6)
            x = self.cx + self.radius * math.cos(angle)
            y = self.cy + self.radius * math.sin(angle)
            vertices.append((x, y))
        self.edges = []
        for i in range(6):
            if i == self.missing_wall:
                continue
            p1 = vertices[i]
            p2 = vertices[(i + 1) % 6]
            self.edges.append((p1, p2))

class Ball:
    def __init__(self, x, y, vx, vy, radius, color):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.radius = radius
        self.color = color

    def update(self, gravity, friction, delta_time):
        self.vy += gravity * delta_time
        self.vx *= (1 - friction * delta_time)
        self.vy *= (1 - friction * delta_time)
        self.x += self.vx * delta_time
        self.y += self.vy * delta_time

def main():
    pygame.init()
    screen = pygame.display.set_mode((800, 600))
    clock = pygame.time.Clock()

    gravity = 0.5
    friction = 0.05
    restitution = 0.8

    hexagons = []
    centers = (400, 300)
    radii = [50, 100, 150, 200, 250]
    omegas = [0.1, -0.2, 0.15, -0.05, 0.3]

    for i in range(5):
        missing = random.randint(0, 5) if i < 4 else -1
        hexagons.append(Hexagon(400, 300, radii[i], omegas[i], missing))

    balls = []
    for _ in range(5):
        angle = random.uniform(0, 2 * math.pi)
        r = random.uniform(0, hexagons[0].radius - 5)
        x = 400 + r * math.cos(angle)
        y = 300 + r * math.sin(angle)
        vx = random.uniform(-2, 2)
        vy = random.uniform(-2, 2)
        color = (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
        balls.append(Ball(x, y, vx, vy, 5, color))

    running = True
    while running:
        delta_time = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        for hex in hexagons:
            hex.update(delta_time)

        for ball in balls:
            ball.update(gravity, friction, delta_time)
            current_hex = None
            min_radius = 0
            for hex in reversed(hexagons):
                dist = math.hypot(ball.x - hex.cx, ball.y - hex.cy)
                if dist < hex.radius:
                    current_hex = hex
                    break

            if current_hex is None:
                continue

            closest_edge = None
            closest_distance = float('inf')

            for edge in current_hex.edges:
                p1, p2 = edge
                closest = closest_point_on_segment(p1, p2, (ball.x, ball.y))
                dx = closest[0] - ball.x
                dy = closest[1] - ball.y
                distance = math.hypot(dx, dy)
                if distance < ball.radius and distance < closest_distance:
                    closest_distance = distance
                    closest_edge = edge

            if closest_edge:
                p1, p2 = closest_edge
                closest = closest_point_on_segment(p1, p2, (ball.x, ball.y))
                dx_edge = p2[0] - p1[0]
                dy_edge = p2[1] - p1[1]
                mid_x = (p1[0] + p2[0]) / 2
                mid_y = (p1[1] + p2[1]) / 2
                center_vector_x = mid_x - current_hex.cx
                center_vector_y = mid_y - current_hex.cy

                candidate1 = (-dy_edge, dx_edge)
                candidate2 = (dy_edge, -dx_edge)

                dot1 = candidate1[0] * center_vector_x + candidate1[1] * center_vector_y
                dot2 = candidate2[0] * center_vector_x + candidate2[1] * center_vector_y

                if dot1 > 0:
                    normal = candidate1
                else:
                    normal = candidate2

                length = math.hypot(normal[0], normal[1])
                normal = (normal[0]/length, normal[1]/length)

                vx_wall = -current_hex.omega * (closest[1] - current_hex.cy)
                vy_wall = current_hex.omega * (closest[0] - current_hex.cx)

                rel_vx = ball.vx - vx_wall
                rel_vy = ball.vy - vy_wall

                dot = rel_vx * normal[0] + rel_vy * normal[1]
                reflected_vx = rel_vx - 2 * dot * normal[0]
                reflected_vy = rel_vy - 2 * dot * normal[1]

                reflected_vx *= restitution
                reflected_vy *= restitution

                ball.vx = reflected_vx + vx_wall
                ball.vy = reflected_vy + vy_wall

                adjustment = ball.radius - closest_distance
                ball.x += normal[0] * adjustment
                ball.y += normal[1] * adjustment

        screen.fill((0, 0, 0))
        for hex in hexagons:
            for edge in hex.edges:
                pygame.draw.line(screen, (255, 255, 255), edge[0], edge[1], 2)
        for ball in balls:
            pygame.draw.circle(screen, ball.color, (int(ball.x), int(ball.y)), ball.radius)
        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()