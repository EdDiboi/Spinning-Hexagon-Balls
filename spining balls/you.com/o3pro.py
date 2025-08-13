import pygame, math, random, sys
# ---------------------------------------------------------------------
PARAMS = {
    "screen_size"      : (900, 900),
    "fps"              : 60,

    # physics ----------------------------------------------------------
    "gravity"          : 500.0,     # pixels / s²
    "air_friction"     : 0.02,      # proportional velocity loss / second
    "wall_elasticity"  : 0.90,      # 1 = perfectly elastic, 0 = dead stop
    "wall_friction"    : 0.20,      # tangential damping during collision

    # balls ------------------------------------------------------------
    "ball_radius"      : 12,
    "ball_colors"      : [(240,60,60), (60,220,60), (60,140,240),
                          (240,220,60), (200,60,200)],

    # nested hexagons --------------------------------------------------
    "hex_apothems"     : [ 70, 140, 210, 280, 350 ],
    "hex_speeds_deg"   : [ 120, -90, 60, -40, 25 ]
}
# ---------------------------------------------------------------------
Vec = pygame.math.Vector2                     # alias : convenient & numpy-free
WIDTH, HEIGHT = PARAMS["screen_size"]
CENTER = Vec(WIDTH/2, HEIGHT/2)
DT = 1.0/PARAMS["fps"]                        # fixed timestep (good enough)

# ==============================   WALL   ===============================
class Wall:
    """One edge of a rotating hexagon"""
    def __init__(self, hexagon, idx):
        self.hexagon = hexagon    # back-link
        self.idx     = idx        # 0 … 5 (which side)
    def endpoints(self):
        """Return current endpoints in world coords (Vector2, Vector2)"""
        a = self.hexagon.angle + self.idx * math.pi/3
        b = a + math.pi/3
        r = self.hexagon.apothem / math.cos(math.pi/6)
        p1 = CENTER + Vec(math.cos(a), math.sin(a)) * r
        p2 = CENTER + Vec(math.cos(b), math.sin(b)) * r
        return p1, p2
    def normal(self):
        p1,p2 = self.endpoints()
        edge = p2 - p1
        n = Vec(-edge.y, edge.x).normalize()  # outward normal (approx)
        # Flip if pointing inwards (quick orientation test)
        if (CENTER - (p1+p2)/2).dot(n) < 0: n = -n
        return n
    def point_velocity(self, point):
        """Velocity of rotating wall at an arbitrary world-space point"""
        r = point - CENTER
        # Perpendicular vector times angular speed (Right-hand rule, 2D)
        w = self.hexagon.omega                        # rad/s (+CCW)
        return w * Vec(-r.y, r.x)                    # v = ω × r

# =============================  HEXAGON  ===============================
class Hexagon:
    def __init__(self, apothem, deg_per_sec, missing_idx=None):
        self.apothem = apothem
        self.omega   = math.radians(deg_per_sec)      # rad/s
        self.angle   = 0.0                            # current rotation
        self.walls   = [Wall(self,i) for i in range(6)]
        # choose wall to remove (except outermost => None)
        self.missing = missing_idx
    def update(self, dt):
        self.angle += self.omega * dt
    def active_walls(self):
        for w in self.walls:
            if w.idx != self.missing:
                yield w
    def draw(self, surf):
        pts = []
        r = self.apothem / math.cos(math.pi/6)
        for i in range(6):
            a = self.angle + i*math.pi/3
            pts.append(CENTER + Vec(math.cos(a), math.sin(a))*r)
        # draw present walls
        for i in range(6):
            if i == self.missing: continue
            pygame.draw.line(surf, (180,180,180),
                             pts[i], pts[(i+1)%6], 2)

# ===============================  BALL  ================================
class Ball:
    def __init__(self, color):
        # start inside innermost hexagon
        self.pos = CENTER + Vec(random.uniform(-20,20), random.uniform(-20,20))
        angle = random.random()*2*math.pi
        speed = random.uniform(30,90)
        self.vel = Vec(math.cos(angle)*speed, math.sin(angle)*speed)
        self.color = color
        self.r     = PARAMS["ball_radius"]
    # -----------------------------------------------------------------
    def update(self, dt, hexagons):
        # ----- integrate forces -----
        self.vel.y += PARAMS["gravity"]*dt
        # air drag
        self.vel *= (1.0 - PARAMS["air_friction"]*dt)
        self.pos += self.vel * dt
        # ----- collisions with every present wall -----
        for hexagon in hexagons:
            for wall in hexagon.active_walls():
                self.handle_wall_collision(wall, dt)
    # -----------------------------------------------------------------
    def handle_wall_collision(self, wall, dt):
        p1, p2 = wall.endpoints()
        edge   = p2 - p1
        # project centre onto infinite line, then clamp to segment
        t = max(0.0, min(1.0, (self.pos - p1).dot(edge) / edge.length_squared()))
        nearest = p1 + edge * t
        dist_vec = self.pos - nearest
        dist = dist_vec.length()
        if dist >= self.r or dist==0:
            return
        n = dist_vec.normalize()          # outward normal at contact
        # Are we moving toward the wall?
        rel_vel = self.vel - wall.point_velocity(nearest)
        if rel_vel.dot(n) >= 0:
            return
        # ----- resolve interpenetration -----
        self.pos += n * (self.r - dist + 0.5)
        # ----- reflect velocity (elastic + friction) -----
        vn = rel_vel.dot(n) * n           # normal component (negative)
        vt = rel_vel - vn                 # tangential component
        vn *= -PARAMS["wall_elasticity"]  # bounce
        vt *= (1.0 - PARAMS["wall_friction"])
        self.vel = vn + vt + wall.point_velocity(nearest)
    # -----------------------------------------------------------------
    def draw(self, surf):
        pygame.draw.circle(surf, self.color,
                           (int(self.pos.x), int(self.pos.y)), self.r)

# ===============================  MAIN  ================================
def build_hexagons():
    hs = []
    apots  = PARAMS["hex_apothems"]
    speeds = PARAMS["hex_speeds_deg"]
    for i,(a,s) in enumerate(zip(apots, speeds)):
        missing = None if i == len(apots)-1 else random.randrange(6)
        hs.append(Hexagon(a, s, missing))
    return hs

def main():
    pygame.init()
    screen = pygame.display.set_mode(PARAMS["screen_size"])
    clock  = pygame.time.Clock()
    # objects ----------------------------------------------------------
    hexagons = build_hexagons()
    balls    = [Ball(col) for col in PARAMS["ball_colors"]]
    # loop -------------------------------------------------------------
    running = True
    while running:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type==pygame.KEYDOWN and e.key==pygame.K_ESCAPE):
                running=False
        # update world
        for hx in hexagons:  hx.update(DT)
        for b  in balls:     b.update(DT, hexagons)
        # draw
        screen.fill((15,15,25))
        for hx in reversed(hexagons): hx.draw(screen)
        for b in balls: b.draw(screen)
        pygame.display.flip()
        clock.tick(PARAMS["fps"])
    pygame.quit(); sys.exit()

if __name__ == "__main__":
    main()
