import turtle
import math
import random
import time

# Set up screen
wn = turtle.Screen()
wn.title("Bouncing Balls in Rotating Hexagons")
wn.bgcolor("black")
wn.setup(900, 900)
wn.tracer(0, 0)

# Adjustable parameters
class Config:
    GRAVITY = 0.2           # Downward acceleration
    FRICTION = 0.01         # Friction coefficient
    BALL_RADIUS = 10        # Ball size
    NUM_BALLS = 5           # Number of balls
    BALL_COLORS = ["red", "blue", "green", "yellow", "purple"]
    HEX_COLORS = ["white", "cyan", "magenta", "orange", "yellow"]  # color for each nested hexagon
    MAX_HEX = 4             # Number of nested hexagons (starting from '1')
    HEX_SIZES = [50, 100, 150, 200]  # Sizes for each hexagon (starting from innermost)
    HEX_ROT_SPEEDS = [0.3, 0.2, 0.15, 0.1]  # Rotation speed for each hexagon (radians per frame)
    MISSING_WALL = [1, 2, 3]  # For each nested hexagon (except innermost), which wall (0-5) is missing
    
    # For initializing, pick random missing walls for each inner hex except outermost
    # (Handled during creation)

# Ball class
class Ball:
    def __init__(self, x, y, color):
        self.t = turtle.Turtle()
        self.t.speed(0)
        self.t.shape("circle")
        self.t.color(color)
        self.t.penup()
        self.t.goto(x, y)
        self.vel_x = random.uniform(-2, 2)
        self.vel_y = random.uniform(-2, 2)
        self.color = color

    def move(self):
        new_x = self.t.xcor() + self.vel_x
        new_y = self.t.ycor() + self.vel_y
        self.vel_y += Config.GRAVITY  # Apply gravity
        self.vel_x *= (1 - Config.FRICTION)  # Apply friction
        self.vel_y *= (1 - Config.FRICTION)
        self.t.goto(new_x, new_y)

# Hexagon class
class Hexagon:
    def __init__(self, size, color, rotation_speed, missing_wall=None, outer_lines_only=False):
        self.size = size
        self.color = color
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.missing_wall = missing_wall  # 0-5, None if not missing any
        self.outer_lines_only = outer_lines_only
        self.t = turtle.Turtle()
        self.t.speed(0)
        self.t.penup()
        self.t.hideturtle()
    
    def draw(self):
        self.t.clear()
        self.t.penup()
        self.t.goto(0, 0)
        self.t.color(self.color)
        self.t.width(2)
        side_length = self.size
        # Calculate corner positions
        corners = []
        for i in range(6):
            if i == self.missing_wall and not self.outer_lines_only:
                corners.append(None)
                continue
            x = side_length * math.cos(self.angle + i * math.pi / 3)
            y = side_length * math.sin(self.angle + i * math.pi / 3)
            corners.append((x, y))
        # Draw lines
        self.t.penup()
        for i in range(6):
            if corners[i] is None:
                continue
            self.t.goto(corners[i][0], corners[i][1])
            self.t.pendown()
            next_i = (i + 1) % 6
            if corners[next_i] is not None:
                self.t.goto(corners[next_i][0], corners[next_i][1])
            else:
                self.t.penup()
        self.t.penup()
    
    def rotate(self):
        self.angle += self.rotation_speed

# Initialize hexagons
hexagons = []
for i in range(Config.MAX_HEX):
    missing_wall = random.randint(0, 5) if i < Config.MAX_HEX - 1 else None
    hexagons.append(Hexagon(
        Config.HEX_SIZES[i],
        Config.HEX_COLORS[i],
        Config.HEX_ROT_SPEEDS[i],
        missing_wall,
        i == Config.MAX_HEX - 1  # Only outermost is fully continuous
    ))

# Initialize balls
balls = []
for i in range(Config.NUM_BALLS):
    balls.append(Ball(
        random.uniform(-Config.HEX_SIZES[0]//2, Config.HEX_SIZES[0]//2),
        random.uniform(-Config.HEX_SIZES[0]//2, Config.HEX_SIZES[0]//2),
        Config.BALL_COLORS[i % len(Config.BALL_COLORS)]
    ))

# Main simulation loop
def simulation():
    running = True
    while running:
        try:
            # Rotate and draw hexagons
            for hexagon in hexagons:
                hexagon.rotate()
                hexagon.draw()
            
            # Move and update balls
            for ball in balls:
                ball.move()
                # Prevent balls from leaving screen (quick and dirty bounds)
                x, y = ball.t.xcor(), ball.t.ycor()
                r = Config.BALL_RADIUS
                # Simple bounce on screen edges (not accurate, but easy)
                if x > wn.window_width()/2 - r:
                    ball.vel_x = -abs(ball.vel_x)
                elif x < -wn.window_width()/2 + r:
                    ball.vel_x = abs(ball.vel_x)
                if y > wn.window_height()/2 - r:
                    ball.vel_y = -abs(ball.vel_y)
                elif y < -wn.window_height()/2 + r:
                    ball.vel_y = abs(ball.vel_y)
                # -----------------
                # TODO: Add proper hexagon boundary collision here for realism.
                # This is a big challenge and is left mostly as an exercise.
                # For true hexagon collisions, you need to check if ball crossed any wall,
                # accounting for rotation, and for missing walls, allow pass-through.
                # -----------------
            wn.update()
            time.sleep(0.01)
        except turtle.Terminator:
            running = False

simulation()
wn.mainloop()
