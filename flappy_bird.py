"""
Flappy Bird Clone - Enhanced Edition
=====================================
A visually rich, highly animated Flappy Bird clone built with Python and Pygame.

Highlights over a "plain" clone:
    * Multi-layer parallax sky (gradient, glowing sun, drifting clouds, rolling hills)
    * A procedurally drawn, fully animated bird (wing flap, rotation, squash & stretch,
      motion trail, blush, blinking eye)
    * Gradient-shaded 3D-look pipes with beveled caps
    * A scrolling, textured ground with grass and dirt detail
    * A full particle system (flap puffs, feather bursts on death, score sparkles)
    * Screen shake + flash-frame impact on collision
    * Animated menu & game-over screens (bouncy title, elastic panel, medal system)
    * Procedurally synthesized sound effects (no external asset files required)
    * Persistent high score + progressive difficulty ramp

Controls:
    SPACE / UP / Left-Click : Jump, start game, or continue past game over
    Close window             : Exit
"""

import pygame
import random
import sys
import math
import os
import array

# ---------------------------------------------------------------------------
# Initialization
# ---------------------------------------------------------------------------
pygame.init()

SOUND_ENABLED = True
try:
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
except pygame.error:
    SOUND_ENABLED = False

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SCREEN_WIDTH = 600
SCREEN_HEIGHT = 800
GROUND_HEIGHT = 100
FPS = 60

GRAVITY = 0.6
JUMP_STRENGTH = -12
PIPE_WIDTH = 80
PIPE_GAP = 150
PIPE_SPEED = 5
PIPE_SPAWN_INTERVAL = 100

# Game States
STATE_MENU = 0
STATE_PLAYING = 1
STATE_GAME_OVER = 2

try:
    _BASE_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _BASE_DIR = os.getcwd()
HIGH_SCORE_FILE = os.path.join(_BASE_DIR, "highscore.txt")


# ---------------------------------------------------------------------------
# Small math / rendering utilities
# ---------------------------------------------------------------------------
def clamp(value, lo, hi):
    return max(lo, min(hi, value))


def lerp(a, b, t):
    return a + (b - a) * t


def ease_out_back(t):
    """Elastic-ish overshoot easing used for the game-over panel entrance."""
    c1 = 1.70158
    c3 = c1 + 1
    t = clamp(t, 0.0, 1.0)
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def make_vertical_gradient(width, height, top_color, bottom_color):
    surf = pygame.Surface((max(1, width), max(1, height)))
    if height <= 1:
        surf.fill(top_color)
        return surf
    for y in range(height):
        t = y / (height - 1)
        color = (
            int(lerp(top_color[0], bottom_color[0], t)),
            int(lerp(top_color[1], bottom_color[1], t)),
            int(lerp(top_color[2], bottom_color[2], t)),
        )
        pygame.draw.line(surf, color, (0, y), (width, y))
    return surf


def make_horizontal_gradient(width, height, left_color, right_color):
    surf = pygame.Surface((max(1, width), max(1, height)))
    if width <= 1:
        surf.fill(left_color)
        return surf
    for x in range(width):
        t = x / (width - 1)
        color = (
            int(lerp(left_color[0], right_color[0], t)),
            int(lerp(left_color[1], right_color[1], t)),
            int(lerp(left_color[2], right_color[2], t)),
        )
        pygame.draw.line(surf, color, (x, 0), (x, height))
    return surf


def make_radial_glow(radius, color, max_alpha=140):
    """Soft glowing disc built by painting shrinking, brighter circles."""
    size = radius * 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    for r in range(radius, 0, -1):
        alpha = int(max_alpha * (1 - r / radius) ** 2)
        pygame.draw.circle(surf, (*color, alpha), (radius, radius), r)
    return surf


def make_vignette(width, height, max_alpha=90):
    """Subtle cinematic darkening toward the screen edges."""
    surf = pygame.Surface((width, height), pygame.SRCALPHA)
    steps = 24
    for i in range(steps, 0, -1):
        t = i / steps
        alpha = int(max_alpha * t)
        inset_x = width * 0.5 * (1 - t)
        inset_y = height * 0.5 * (1 - t)
        rect = pygame.Rect(inset_x, inset_y, width - 2 * inset_x, height - 2 * inset_y)
        pygame.draw.rect(surf, (0, 0, 0, alpha), rect, border_radius=int(min(width, height) * 0.15))
    return surf


def render_outline_text(font, text, color, outline_color, outline_width=3):
    """Render bold outlined text (classic game-title look)."""
    base = font.render(text, True, color)
    w, h = base.get_size()
    surf = pygame.Surface((w + outline_width * 2, h + outline_width * 2), pygame.SRCALPHA)
    outline = font.render(text, True, outline_color)
    for dx in range(-outline_width, outline_width + 1):
        for dy in range(-outline_width, outline_width + 1):
            if dx * dx + dy * dy <= outline_width * outline_width:
                surf.blit(outline, (dx + outline_width, dy + outline_width))
    surf.blit(base, (outline_width, outline_width))
    return surf


def star_points(cx, cy, outer_r, inner_r, rotation=0.0, points=5):
    pts = []
    for i in range(points * 2):
        angle = (math.pi / points) * i - math.pi / 2 + rotation
        r = outer_r if i % 2 == 0 else inner_r
        pts.append((cx + math.cos(angle) * r, cy + math.sin(angle) * r))
    return pts


def draw_star(surface, center, outer_r, inner_r, color, rotation=0.0):
    pygame.draw.polygon(surface, color, star_points(center[0], center[1], outer_r, inner_r, rotation))


def draw_hill_layer(surface, color, base_y, amplitude, period, scroll):
    """Draw one wavy, seamlessly-scrolling hill silhouette."""
    points = [(0, SCREEN_HEIGHT - GROUND_HEIGHT)]
    step = 20
    x = -step
    while x <= SCREEN_WIDTH + step:
        y = base_y - amplitude * (0.5 + 0.5 * math.sin((x + scroll) / period * 2 * math.pi))
        points.append((x, y))
        x += step
    points.append((SCREEN_WIDTH, SCREEN_HEIGHT - GROUND_HEIGHT))
    pygame.draw.polygon(surface, color, points)


def load_font(size, bold=False):
    try:
        f = pygame.font.SysFont("segoeui,arial,verdana", size, bold=bold)
        if f:
            return f
    except Exception:
        pass
    return pygame.font.Font(None, size)


def load_high_score():
    try:
        with open(HIGH_SCORE_FILE, "r") as f:
            return int(f.read().strip())
    except (FileNotFoundError, ValueError, OSError):
        return 0


def save_high_score(value):
    try:
        with open(HIGH_SCORE_FILE, "w") as f:
            f.write(str(value))
    except OSError:
        pass


def generate_tone(frequency=440.0, duration=0.15, volume=0.5, wave="sine"):
    """Synthesize a short procedural sound effect with no external assets."""
    if not SOUND_ENABLED:
        return None
    try:
        mixer_info = pygame.mixer.get_init()
        if not mixer_info:
            return None
        sample_rate, _size, channels = mixer_info
        n_samples = max(1, int(sample_rate * duration))
        amplitude = int(32767 * volume)
        samples = array.array("h")
        for i in range(n_samples):
            t = i / sample_rate
            envelope = math.exp(-5.0 * i / n_samples)
            if wave == "square":
                s = 1.0 if math.sin(2 * math.pi * frequency * t) >= 0 else -1.0
            elif wave == "saw":
                s = 2.0 * ((frequency * t) % 1.0) - 1.0
            else:
                s = math.sin(2 * math.pi * frequency * t)
            value = int(amplitude * s * envelope)
            samples.append(value)
            if channels == 2:
                samples.append(value)
        return pygame.mixer.Sound(buffer=samples.tobytes())
    except Exception:
        return None


def build_sounds():
    if not SOUND_ENABLED:
        return {}
    return {
        "flap": generate_tone(520, 0.08, 0.22, "sine"),
        "score": generate_tone(950, 0.12, 0.28, "sine"),
        "hit": generate_tone(130, 0.28, 0.4, "square"),
        "swoosh": generate_tone(320, 0.15, 0.18, "saw"),
    }


# ---------------------------------------------------------------------------
# Particle system
# ---------------------------------------------------------------------------
class Particle:
    """A single animated particle (feather, dust puff, spark, etc.)."""

    def __init__(self, x, y, vx, vy, color, size, life, gravity=0.0, shape="circle",
                 spin=0.0, fade_exp=1.0):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.gravity = gravity
        self.life = life
        self.max_life = life
        self.color = color
        self.size = size
        self.shape = shape
        self.rotation = random.uniform(0, 360)
        self.spin = spin
        self.fade_exp = fade_exp

    def update(self):
        self.vy += self.gravity
        self.x += self.vx
        self.y += self.vy
        self.rotation += self.spin
        self.life -= 1
        return self.life > 0

    def draw(self, surface):
        t = max(0.0, self.life / self.max_life)
        alpha = int(255 * (t ** self.fade_exp))
        size = max(1, int(self.size * (0.4 + 0.6 * t)))

        if self.shape == "circle":
            s = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*self.color, alpha), (size, size), size)
            surface.blit(s, (self.x - size, self.y - size))
        elif self.shape == "feather":
            s = pygame.Surface((size * 3, size * 2), pygame.SRCALPHA)
            pygame.draw.ellipse(s, (*self.color, alpha), (0, 0, size * 3, size * 2))
            rotated = pygame.transform.rotate(s, self.rotation)
            rect = rotated.get_rect(center=(self.x, self.y))
            surface.blit(rotated, rect)
        else:  # "square"
            s = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            pygame.draw.rect(s, (*self.color, alpha), (0, 0, size * 2, size * 2), border_radius=2)
            rotated = pygame.transform.rotate(s, self.rotation)
            rect = rotated.get_rect(center=(self.x, self.y))
            surface.blit(rotated, rect)


class ParticleSystem:
    def __init__(self, max_particles=180):
        self.particles = []
        self.max_particles = max_particles

    def add(self, particle):
        if len(self.particles) < self.max_particles:
            self.particles.append(particle)

    def burst_flap(self, x, y):
        for _ in range(6):
            angle = math.radians(random.uniform(150, 210))
            speed = random.uniform(1.0, 2.4)
            self.add(Particle(x, y, math.cos(angle) * speed, math.sin(angle) * speed,
                               (255, 255, 255), random.uniform(2, 4), random.randint(14, 22),
                               gravity=0.05, shape="circle", fade_exp=1.5))

    def burst_death(self, x, y):
        colors = [(255, 215, 0), (255, 165, 0), (255, 255, 255), (200, 60, 60)]
        for _ in range(28):
            angle = math.radians(random.uniform(0, 360))
            speed = random.uniform(2, 7)
            self.add(Particle(x, y, math.cos(angle) * speed, math.sin(angle) * speed - 2,
                               random.choice(colors), random.uniform(3, 6), random.randint(30, 55),
                               gravity=0.25, shape=random.choice(["feather", "square"]),
                               spin=random.uniform(-8, 8), fade_exp=1.2))

    def burst_score(self, x, y):
        for _ in range(14):
            angle = math.radians(random.uniform(0, 360))
            speed = random.uniform(1, 4)
            self.add(Particle(x, y, math.cos(angle) * speed, math.sin(angle) * speed,
                               (255, 223, 0), random.uniform(2, 4), random.randint(20, 35),
                               gravity=0.08, shape="circle", fade_exp=1.3))

    def trail(self, x, y):
        self.add(Particle(x, y, random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3),
                           (255, 235, 140), random.uniform(2, 4), 14, gravity=0.0,
                           shape="circle", fade_exp=2.0))

    def update(self):
        self.particles = [p for p in self.particles if p.update()]

    def draw(self, surface):
        for p in self.particles:
            p.draw(surface)


class FloatingText:
    """A small piece of UI text that pops in, floats up, and fades (e.g. "+1")."""

    def __init__(self, x, y, text, color, font, vy=-1.2, life=42):
        self.x = x
        self.y = y
        self.vy = vy
        self.life = life
        self.max_life = life
        self.base_surf = font.render(text, True, color)

    def update(self):
        self.y += self.vy
        self.vy *= 0.98
        self.life -= 1
        return self.life > 0

    def draw(self, surface):
        progress = 1 - (self.life / self.max_life)
        scale = 1.3 - 0.3 * min(1.0, progress * 5)
        alpha = 255
        if progress > 0.6:
            alpha = int(255 * (1 - (progress - 0.6) / 0.4))
        surf = self.base_surf
        if abs(scale - 1.0) > 0.01:
            w, h = surf.get_size()
            surf = pygame.transform.smoothscale(surf, (max(1, int(w * scale)), max(1, int(h * scale))))
        surf = surf.copy()
        surf.set_alpha(max(0, alpha))
        surface.blit(surf, surf.get_rect(center=(self.x, self.y)))


# ---------------------------------------------------------------------------
# Background: sky, sun, clouds, hills
# ---------------------------------------------------------------------------
class Cloud:
    """A soft, puffy background cloud used for parallax scrolling."""

    def __init__(self, x, y, scale, speed, alpha):
        self.x = x
        self.y = y
        self.speed = speed
        self.surf = self._build(scale, alpha)

    def _build(self, scale, alpha):
        w, h = int(140 * scale), int(70 * scale)
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        puffs = [
            (w * 0.25, h * 0.6, h * 0.45),
            (w * 0.50, h * 0.4, h * 0.55),
            (w * 0.72, h * 0.55, h * 0.4),
            (w * 0.40, h * 0.7, h * 0.5),
            (w * 0.60, h * 0.7, h * 0.45),
        ]
        for px, py, pr in puffs:
            pygame.draw.circle(surf, (255, 255, 255, alpha), (int(px), int(py)), int(pr))
        return surf

    def update(self, wrap_width):
        self.x -= self.speed
        if self.x < -wrap_width:
            self.x = SCREEN_WIDTH + random.randint(0, 100)

    def draw(self, surface):
        surface.blit(self.surf, (self.x, self.y))


class Background:
    """Manages the parallax sky, sun, hills, and clouds."""

    def __init__(self):
        self.sky = make_vertical_gradient(SCREEN_WIDTH, SCREEN_HEIGHT, (78, 168, 232), (191, 233, 246))
        self.sun_glow = make_radial_glow(95, (255, 250, 200), 150)
        self.sun_pos = (SCREEN_WIDTH - 95, 115)
        self.hill_scroll_far = 0.0
        self.hill_scroll_near = 0.0
        self.clouds_far = [Cloud(random.randint(0, SCREEN_WIDTH), random.randint(40, 220),
                                  random.uniform(0.6, 0.9), random.uniform(0.15, 0.3), 130)
                            for _ in range(4)]
        self.clouds_near = [Cloud(random.randint(0, SCREEN_WIDTH), random.randint(30, 260),
                                   random.uniform(0.9, 1.3), random.uniform(0.4, 0.7), 195)
                             for _ in range(3)]

    def update(self, factor=1.0):
        self.hill_scroll_far -= 0.3 * factor
        self.hill_scroll_near -= 0.7 * factor
        for c in self.clouds_far:
            c.update(140)
        for c in self.clouds_near:
            c.update(180)

    def draw(self, surface):
        surface.blit(self.sky, (0, 0))
        surface.blit(self.sun_glow, self.sun_glow.get_rect(center=self.sun_pos))
        pygame.draw.circle(surface, (255, 250, 214), self.sun_pos, 40)
        for c in self.clouds_far:
            c.draw(surface)
        draw_hill_layer(surface, (124, 181, 152), SCREEN_HEIGHT - GROUND_HEIGHT - 40, 26, 220, self.hill_scroll_far)
        draw_hill_layer(surface, (88, 152, 112), SCREEN_HEIGHT - GROUND_HEIGHT - 15, 34, 160, self.hill_scroll_near)
        for c in self.clouds_near:
            c.draw(surface)


class Ground:
    """Scrolling ground with grass and dirt detail."""

    def __init__(self):
        self.scroll = 0.0

    def update(self, speed):
        self.scroll = (self.scroll + speed) % 40

    def draw(self, surface):
        top = SCREEN_HEIGHT - GROUND_HEIGHT
        pygame.draw.rect(surface, (222, 184, 110), (0, top + 16, SCREEN_WIDTH, GROUND_HEIGHT - 16))
        for i in range(-1, SCREEN_WIDTH // 40 + 2):
            x = i * 40 - self.scroll
            pygame.draw.line(surface, (196, 155, 85), (x, top + 16), (x - 10, SCREEN_HEIGHT), 3)

        points = [(-10, top + 30)]
        i = -1
        while i * 20 - self.scroll <= SCREEN_WIDTH + 10:
            x = i * 20 - self.scroll
            y = top + 12 + 6 * math.sin((i * 20 - self.scroll) * 0.05)
            points.append((x, y))
            i += 1
        points.append((SCREEN_WIDTH + 10, top + 30))
        points.append((SCREEN_WIDTH + 10, top))
        points.append((-10, top))
        pygame.draw.polygon(surface, (86, 180, 60), points)
        pygame.draw.line(surface, (60, 140, 45), (0, top + 12), (SCREEN_WIDTH, top + 12), 2)


# ---------------------------------------------------------------------------
# Bird
# ---------------------------------------------------------------------------
class Bird:
    """The player-controlled bird, procedurally drawn and animated."""

    def __init__(self):
        self.x = 120
        self.y = SCREEN_HEIGHT // 2
        self.radius = 16
        self.velocity = 0.0
        self.alive = True
        self.rotation = 0.0
        self.flap_phase = 0.0
        self.flap_speed = 0.18
        self.scale_x = 1.0
        self.scale_y = 1.0

    def update(self):
        self.velocity += GRAVITY
        self.velocity = min(self.velocity, 16)
        self.y += self.velocity

        target_angle = clamp(-self.velocity * 3.2, -90, 30)
        self.rotation += (target_angle - self.rotation) * 0.18

        self.flap_phase += self.flap_speed
        self.flap_speed = max(0.12, self.flap_speed * 0.985)

        stretch = clamp(abs(self.velocity) / 20, 0, 0.28)
        if self.velocity < 0:
            self.scale_x = lerp(self.scale_x, 1 - stretch * 0.6, 0.3)
            self.scale_y = lerp(self.scale_y, 1 + stretch, 0.3)
        else:
            self.scale_x = lerp(self.scale_x, 1 + stretch * 0.5, 0.3)
            self.scale_y = lerp(self.scale_y, 1 - stretch * 0.4, 0.3)

        if self.y + self.radius > SCREEN_HEIGHT - GROUND_HEIGHT:
            self.y = SCREEN_HEIGHT - GROUND_HEIGHT - self.radius
            self.alive = False
        if self.y - self.radius < 0:
            self.y = self.radius
            self.velocity = 0

    def jump(self):
        self.velocity = JUMP_STRENGTH
        self.flap_speed = 0.55
        self.flap_phase = -math.pi / 2

    def _build_surface(self):
        """Draw the bird at 2x resolution then downsample for smooth (anti-aliased) edges."""
        ss = 2
        r = self.radius * ss
        size = r * 4
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        cx, cy = size // 2, size // 2

        wing_angle = math.sin(self.flap_phase) * 35

        body_rect = pygame.Rect(cx - r, cy - r, r * 2, r * 2)
        pygame.draw.ellipse(surf, (255, 200, 30), body_rect)
        pygame.draw.ellipse(surf, (255, 230, 90), body_rect.inflate(-r * 0.7, -r * 0.9))
        pygame.draw.ellipse(surf, (255, 250, 230), (cx - r * 0.9, cy - r * 0.2, r * 1.6, r * 1.2))

        wing_surf = pygame.Surface((max(1, int(r * 1.8)), max(1, int(r * 1.2))), pygame.SRCALPHA)
        pygame.draw.ellipse(wing_surf, (235, 160, 20), wing_surf.get_rect())
        wing_rot = pygame.transform.rotate(wing_surf, wing_angle)
        surf.blit(wing_rot, wing_rot.get_rect(center=(cx - r * 0.15, cy + r * 0.15)))

        tail_points = [(cx - r * 0.9, cy - r * 0.2), (cx - r * 1.6, cy - r * 0.5), (cx - r * 1.6, cy + r * 0.1)]
        pygame.draw.polygon(surf, (230, 120, 30), tail_points)

        beak_points = [(cx + r * 0.85, cy - r * 0.1), (cx + r * 1.5, cy + r * 0.05), (cx + r * 0.85, cy + r * 0.35)]
        pygame.draw.polygon(surf, (255, 140, 20), beak_points)

        pygame.draw.circle(surf, (255, 255, 255), (int(cx + r * 0.35), int(cy - r * 0.35)), int(r * 0.4))
        pygame.draw.circle(surf, (30, 30, 30), (int(cx + r * 0.45), int(cy - r * 0.35)), int(r * 0.22))
        pygame.draw.circle(surf, (255, 255, 255), (int(cx + r * 0.5), int(cy - r * 0.45)), int(r * 0.08))

        blush = pygame.Surface((max(1, int(r * 0.6)), max(1, int(r * 0.4))), pygame.SRCALPHA)
        pygame.draw.ellipse(blush, (255, 120, 120, 90), blush.get_rect())
        surf.blit(blush, (cx - r * 0.1, cy + r * 0.05))

        target = size // ss
        return pygame.transform.smoothscale(surf, (max(1, target), max(1, target)))

    def get_render_surface(self):
        base = self._build_surface()
        w, h = base.get_size()
        scaled = pygame.transform.smoothscale(base, (max(1, int(w * self.scale_x)), max(1, int(h * self.scale_y))))
        return pygame.transform.rotozoom(scaled, self.rotation, 1.0)

    def draw(self, screen):
        rotated = self.get_render_surface()
        screen.blit(rotated, rotated.get_rect(center=(int(self.x), int(self.y))))

    def get_rect(self):
        """Slightly smaller than the visual bird, for a more forgiving hitbox."""
        hit_r = self.radius * 0.75
        return pygame.Rect(self.x - hit_r, self.y - hit_r, hit_r * 2, hit_r * 2)


# ---------------------------------------------------------------------------
# Pipes
# ---------------------------------------------------------------------------
class Pipe:
    """Obstacle pipes with 3D-style gradient shading and beveled caps."""

    CAP_HEIGHT = 34
    CAP_OVERHANG = 8

    def __init__(self, x, speed, gap):
        self.x = float(x)
        self.width = PIPE_WIDTH
        self.gap = gap
        self.speed = speed
        self.top_height = random.randint(70, SCREEN_HEIGHT - GROUND_HEIGHT - self.gap - 70)
        self.bottom_y = self.top_height + self.gap
        self.passed = False
        self._build_surfaces()

    def _build_surfaces(self):
        body_dark = (46, 140, 58)
        body_light = (92, 208, 90)
        top_h = max(1, self.top_height - self.CAP_HEIGHT)
        bottom_h = max(1, (SCREEN_HEIGHT - GROUND_HEIGHT) - self.bottom_y - self.CAP_HEIGHT)

        self.top_body = make_horizontal_gradient(self.width, top_h, body_dark, body_light)
        self.bottom_body = make_horizontal_gradient(self.width, bottom_h, body_dark, body_light)
        pygame.draw.line(self.top_body, (200, 255, 190), (10, 0), (10, top_h), 3)
        pygame.draw.line(self.bottom_body, (200, 255, 190), (10, 0), (10, bottom_h), 3)

        cap_w = self.width + self.CAP_OVERHANG * 2
        self.cap_surface = make_horizontal_gradient(cap_w, self.CAP_HEIGHT, (40, 130, 50), (110, 220, 100))
        pygame.draw.rect(self.cap_surface, (30, 100, 40), self.cap_surface.get_rect(), 3, border_radius=6)
        pygame.draw.line(self.cap_surface, (200, 255, 190), (6, 5), (cap_w - 6, 5), 3)

    def update(self):
        self.x -= self.speed

    def draw(self, screen):
        screen.blit(self.top_body, (self.x, 0))
        screen.blit(self.cap_surface, (self.x - self.CAP_OVERHANG, self.top_height - self.CAP_HEIGHT))
        screen.blit(self.bottom_body, (self.x, self.bottom_y + self.CAP_HEIGHT))
        screen.blit(self.cap_surface, (self.x - self.CAP_OVERHANG, self.bottom_y))

    def off_screen(self):
        return self.x + self.width + self.CAP_OVERHANG < 0

    def get_rects(self):
        top_rect = pygame.Rect(self.x, 0, self.width, self.top_height)
        bottom_rect = pygame.Rect(self.x, self.bottom_y, self.width,
                                   (SCREEN_HEIGHT - GROUND_HEIGHT) - self.bottom_y)
        return top_rect, bottom_rect


# ---------------------------------------------------------------------------
# Main game
# ---------------------------------------------------------------------------
class Game:
    """Main game class: state machine, physics, rendering, and juice."""

    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Flappy Bird - Enhanced Edition")
        try:
            pygame.display.set_icon(Bird()._build_surface())
        except Exception:
            pass

        self.canvas = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()

        self.font_title = load_font(64, bold=True)
        self.font_large = load_font(48, bold=True)
        self.font_medium = load_font(32, bold=True)
        self.font_small = load_font(24)
        self.font_tiny = load_font(18)

        self.title_surface = render_outline_text(self.font_title, "FLAPPY BIRD", (255, 221, 64), (120, 70, 10), 4)
        self.gameover_surface = render_outline_text(self.font_large, "GAME OVER", (255, 90, 90), (90, 20, 20), 3)

        self.sounds = build_sounds()

        self.background = Background()
        self.ground = Ground()
        self.particles = ParticleSystem()
        self.floating_texts = []
        self.vignette = make_vignette(SCREEN_WIDTH, SCREEN_HEIGHT)

        self.high_score = load_high_score()

        self.shake_timer = 0
        self.shake_mag = 0.0
        self.flash_alpha = 0
        self.time = 0

        self.reset_game()
        self.state = STATE_MENU

    def reset_game(self):
        self.bird = Bird()
        self.pipes = []
        self.score = 0
        self.pipe_spawn_timer = PIPE_SPAWN_INTERVAL - 20
        self.new_best = False
        self.gameover_anim = 0

    # -- difficulty ----------------------------------------------------
    def current_pipe_speed(self):
        return min(PIPE_SPEED + self.score * 0.06, PIPE_SPEED + 5)

    def current_gap(self):
        return int(max(PIPE_GAP - self.score * 1.2, PIPE_GAP - 45))

    # -- helpers ---------------------------------------------------------
    def play_sound(self, name):
        s = self.sounds.get(name)
        if s:
            s.play()

    def trigger_shake(self, magnitude, duration):
        self.shake_mag = magnitude
        self.shake_timer = duration

    # -- events ------------------------------------------------------------
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_UP):
                self.handle_action()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.handle_action()
        return True

    def handle_action(self):
        if self.state == STATE_MENU:
            self.state = STATE_PLAYING
            self.reset_game()
            self.play_sound("swoosh")
        elif self.state == STATE_PLAYING:
            self.bird.jump()
            self.particles.burst_flap(self.bird.x - self.bird.radius * 0.6, self.bird.y + self.bird.radius * 0.3)
            self.play_sound("flap")
        elif self.state == STATE_GAME_OVER:
            if self.gameover_anim > 30:
                self.state = STATE_MENU

    # -- update ------------------------------------------------------------
    def update(self):
        self.time += 1

        if self.state == STATE_PLAYING:
            bg_factor = 1.0
        elif self.state == STATE_MENU:
            bg_factor = 0.4
        else:
            bg_factor = 0.0
        self.background.update(bg_factor)

        self.particles.update()
        self.floating_texts = [t for t in self.floating_texts if t.update()]

        if self.shake_timer > 0:
            self.shake_timer -= 1
            self.shake_mag *= 0.9
        if self.flash_alpha > 0:
            self.flash_alpha = max(0, self.flash_alpha - 18)

        if self.state == STATE_PLAYING:
            self.ground.update(self.current_pipe_speed())
            self.bird.update()

            if self.bird.velocity < -2 and self.time % 4 == 0:
                self.particles.trail(self.bird.x - self.bird.radius, self.bird.y)

            self.pipe_spawn_timer += 1
            if self.pipe_spawn_timer >= PIPE_SPAWN_INTERVAL:
                self.pipes.append(Pipe(SCREEN_WIDTH + 20, self.current_pipe_speed(), self.current_gap()))
                self.pipe_spawn_timer = 0

            for pipe in self.pipes[:]:
                pipe.speed = self.current_pipe_speed()
                pipe.update()

                if not pipe.passed and pipe.x + pipe.width < self.bird.x:
                    pipe.passed = True
                    self.score += 1
                    self.play_sound("score")
                    self.particles.burst_score(self.bird.x + 20, self.bird.y - 10)
                    self.floating_texts.append(
                        FloatingText(self.bird.x + 10, self.bird.y - 30, "+1", (255, 230, 90), self.font_small)
                    )

                if pipe.off_screen():
                    self.pipes.remove(pipe)

            bird_rect = self.bird.get_rect()
            for pipe in self.pipes:
                top_rect, bottom_rect = pipe.get_rects()
                if bird_rect.colliderect(top_rect) or bird_rect.colliderect(bottom_rect):
                    self.bird.alive = False

            if not self.bird.alive:
                self.on_death()

        elif self.state == STATE_GAME_OVER:
            self.gameover_anim = min(self.gameover_anim + 1, 90)

    def on_death(self):
        self.state = STATE_GAME_OVER
        self.gameover_anim = 0
        self.play_sound("hit")
        self.trigger_shake(10, 16)
        self.flash_alpha = 200
        self.particles.burst_death(self.bird.x, self.bird.y)
        if self.score > self.high_score:
            self.high_score = self.score
            self.new_best = True
            save_high_score(self.high_score)

    # -- drawing -------------------------------------------------------------
    def draw(self):
        self.canvas.fill((10, 10, 15))
        self.background.draw(self.canvas)

        if self.state == STATE_MENU:
            self.draw_menu()
        elif self.state == STATE_PLAYING:
            self.draw_game()
        elif self.state == STATE_GAME_OVER:
            self.draw_game()
            self.draw_game_over_panel()

        self.canvas.blit(self.vignette, (0, 0))

        offset = (0, 0)
        if self.shake_timer > 0 and self.shake_mag > 0.1:
            offset = (random.uniform(-self.shake_mag, self.shake_mag),
                      random.uniform(-self.shake_mag, self.shake_mag))

        self.screen.fill((0, 0, 0))
        self.screen.blit(self.canvas, offset)

        if self.flash_alpha > 0:
            flash = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            flash.fill((255, 255, 255, self.flash_alpha))
            self.screen.blit(flash, (0, 0))

    def draw_game(self):
        for pipe in self.pipes:
            pipe.draw(self.canvas)
        self.ground.draw(self.canvas)
        self.bird.draw(self.canvas)
        self.particles.draw(self.canvas)
        for ft in self.floating_texts:
            ft.draw(self.canvas)
        self.draw_hud()

    def draw_hud(self):
        score_str = str(self.score)
        shadow = self.font_medium.render(score_str, True, (0, 0, 0))
        main = self.font_medium.render(score_str, True, (255, 255, 255))
        x = SCREEN_WIDTH // 2
        self.canvas.blit(shadow, shadow.get_rect(center=(x + 2, 46)))
        self.canvas.blit(main, main.get_rect(center=(x, 44)))

    def draw_menu(self):
        self.ground.draw(self.canvas)
        t = self.time / 60.0

        title = self.title_surface
        scale = 1.0 + 0.04 * math.sin(t * 2.2)
        w, h = title.get_size()
        scaled_title = pygame.transform.smoothscale(title, (max(1, int(w * scale)), max(1, int(h * scale))))
        self.canvas.blit(scaled_title, scaled_title.get_rect(center=(SCREEN_WIDTH // 2, 150 + 4 * math.sin(t * 1.6))))

        bob = math.sin(t * 3) * 10
        demo_bird = Bird()
        demo_bird.x = SCREEN_WIDTH // 2
        demo_bird.y = 320 + bob
        demo_bird.rotation = math.sin(t * 3) * 8
        demo_bird.flap_phase = t * 6

        shadow_surf = pygame.Surface((50, 16), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (0, 0, 0, 70), shadow_surf.get_rect())
        self.canvas.blit(shadow_surf, shadow_surf.get_rect(center=(demo_bird.x, 355)))
        demo_bird.draw(self.canvas)

        blink_alpha = 160 + int(95 * math.sin(t * 3))
        prompt_text = "Press SPACE or Click to Start"
        shadow_p = self.font_small.render(prompt_text, True, (0, 0, 0))
        prompt = self.font_small.render(prompt_text, True, (255, 255, 255))
        shadow_p.set_alpha(max(60, blink_alpha))
        prompt.set_alpha(max(60, blink_alpha))
        self.canvas.blit(shadow_p, shadow_p.get_rect(center=(SCREEN_WIDTH // 2 + 2, 432)))
        self.canvas.blit(prompt, prompt.get_rect(center=(SCREEN_WIDTH // 2, 430)))

        hs_text = self.font_small.render(f"Best: {self.high_score}", True, (255, 255, 255))
        hs_shadow = self.font_small.render(f"Best: {self.high_score}", True, (0, 0, 0))
        self.canvas.blit(hs_shadow, hs_shadow.get_rect(center=(SCREEN_WIDTH // 2 + 2, 482)))
        self.canvas.blit(hs_text, hs_text.get_rect(center=(SCREEN_WIDTH // 2, 480)))

        self.particles.draw(self.canvas)

    def medal_for_score(self, score):
        if score >= 50:
            return ("platinum", (170, 210, 230), (90, 140, 170))
        if score >= 30:
            return ("gold", (255, 215, 60), (200, 150, 20))
        if score >= 15:
            return ("silver", (215, 215, 225), (150, 150, 160))
        if score >= 5:
            return ("bronze", (205, 140, 80), (140, 90, 40))
        return None

    def draw_medal(self, surface, cx, cy, medal):
        if not medal:
            return
        _name, light, dark = medal
        pygame.draw.circle(surface, dark, (cx, cy), 42)
        pygame.draw.circle(surface, light, (cx, cy), 36)
        shine_angle = math.radians((self.time * 3) % 360)
        shine_x = cx + math.cos(shine_angle) * 14
        shine_y = cy + math.sin(shine_angle) * 14
        shine = pygame.Surface((16, 16), pygame.SRCALPHA)
        pygame.draw.circle(shine, (255, 255, 255, 160), (8, 8), 8)
        surface.blit(shine, shine.get_rect(center=(shine_x, shine_y)))
        draw_star(surface, (cx, cy), 16, 7, dark)

    def draw_game_over_panel(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 10, 20, 150))
        self.canvas.blit(overlay, (0, 0))

        progress = min(1.0, self.gameover_anim / 20.0)
        scale = max(0.01, ease_out_back(progress))

        panel_w, panel_h = 420, 400
        panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        pygame.draw.rect(panel, (250, 245, 225, 235), panel.get_rect(), border_radius=24)
        pygame.draw.rect(panel, (120, 90, 40, 255), panel.get_rect(), width=5, border_radius=24)

        panel.blit(self.gameover_surface, self.gameover_surface.get_rect(center=(panel_w // 2, 55)))

        medal = self.medal_for_score(self.score)
        self.draw_medal(panel, panel_w // 2 - 110, 150, medal)

        displayed_score = int(lerp(0, self.score, min(1.0, self.gameover_anim / 40.0)))
        score_surf = self.font_large.render(str(displayed_score), True, (60, 40, 10))
        panel.blit(score_surf, score_surf.get_rect(midleft=(panel_w // 2 - 20, 175)))
        label = self.font_tiny.render("SCORE", True, (120, 100, 60))
        panel.blit(label, label.get_rect(midleft=(panel_w // 2 - 20, 210)))

        best_surf = self.font_medium.render(f"Best: {self.high_score}", True, (60, 40, 10))
        panel.blit(best_surf, best_surf.get_rect(center=(panel_w // 2, 260)))

        if self.new_best and self.gameover_anim > 20:
            pulse = 6 + 2 * math.sin(self.time * 0.3)
            new_best = self.font_small.render("NEW BEST!", True, (230, 150, 20))
            nb_rect = new_best.get_rect(center=(panel_w // 2, 295))
            panel.blit(new_best, nb_rect)
            draw_star(panel, (nb_rect.left - 14, nb_rect.centery), pulse + 6, pulse, (230, 150, 20),
                      rotation=self.time * 0.1)
            draw_star(panel, (nb_rect.right + 14, nb_rect.centery), pulse + 6, pulse, (230, 150, 20),
                      rotation=-self.time * 0.1)

        if self.gameover_anim > 30:
            blink = 160 + int(95 * math.sin(self.time * 0.2))
            prompt = self.font_small.render("Press SPACE for Menu", True, (60, 40, 10))
            prompt.set_alpha(max(60, blink))
            panel.blit(prompt, prompt.get_rect(center=(panel_w // 2, 350)))

        scaled_panel = pygame.transform.smoothscale(panel, (max(1, int(panel_w * scale)), max(1, int(panel_h * scale))))
        self.canvas.blit(scaled_panel, scaled_panel.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)))

    # -- main loop ------------------------------------------------------------
    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    game = Game()
    game.run()
