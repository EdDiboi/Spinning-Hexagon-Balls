import pygame
import random
import math

# Initialize pygame
pygame.init()

# Set up the display
screen_width = 800
screen_height = 600
screen = pygame.display.set_mode((screen_width, screen_height))
pygame.display.set_caption("Nested Rotating Hexagons with Bouncing Balls")

# Set up colors
colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]

# Set up hexagons
hexagon_radius = 100
hexagon_rotation_speeds = [0.01, 0.02, 0.03, 0.04]
hexagons = []
for i in range(4):
    hexagons.append({
        "radius": hexagon_radius * (i + 1),
        "angle": 0,
        "rotation_speed": hexagon_rotation_speeds[i],
        "missing_wall": random.randint(0, 5)
    })

# Set up balls
ball_radius = 10
ball_positions = []
ball_velocities = []
for i in range(5):
    ball_positions.append([random.randint(int(hexagon_radius / 2), int(hexagon_radius * 1.5)), random.randint(int(hexagon_radius / 2), int(hexagon_radius * 1.5))])
    ball_velocities.append([random.uniform(-2, 2), random.uniform(-2, 2)])

# Set up physics parameters
gravity = 0.1
friction = 0.01

# Main game loop
running = True
while running:
    # Handle events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Update hexagons
    for hexagon in hexagons:
        hexagon["angle"] += hexagon["rotation_speed"]

    # Update balls
    for i in range(5):
        # Apply gravity
        ball_velocities[i][1] += gravity

        # Apply friction
        ball_velocities[i][0] *= (1 - friction)
        ball_velocities[i][1] *= (1 - friction)

        # Update position
        ball_positions[i][0] += ball_velocities[i][0]
        ball_positions[i][1] += ball_velocities[i][1]

        # Check collision with hexagon walls
        for hexagon in hexagons:
            angle = math.atan2(ball_positions[i][1] - screen_height / 2, ball_positions[i][0] - screen_width / 2)
            distance = math.sqrt((ball_positions[i][0] - screen_width / 2) ** 2 + (ball_positions[i][1] - screen_height / 2) ** 2)
            if distance >= hexagon["radius"] and angle < (hexagon["missing_wall"] * math.pi / 3 + hexagon["angle"]) and angle > ((hexagon["missing_wall"] - 1) * math.pi / 3 + hexagon["angle"]):
                # Collision with hexagon wall
                ball_velocities[i][0] *= -1
                ball_velocities[i][1] *= -1

    # Draw hexagons
    screen.fill((0, 0, 0))
    for hexagon in hexagons:
        points = []
        for j in range(6):
            if j != hexagon["missing_wall"]:
                angle = j * math.pi / 3 + hexagon["angle"]
                x = screen_width / 2 + hexagon["radius"] * math.cos(angle)
                y = screen_height / 2 + hexagon["radius"] * math.sin(angle)
                points.append((x, y))
        pygame.draw.polygon(screen, (255, 255, 255), points)

    # Draw balls
    for i in range(5):
        pygame.draw.circle(screen, colors[i], ball_positions[i], ball_radius)

    # Update the display
    pygame.display.flip()

    # Cap the frame rate
    pygame.time.delay(10)

# Quit pygame
pygame.quit()
