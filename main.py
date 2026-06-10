# =============================================================================
#  __  __    _  _____ _   _            ____  _   _ ___ ____  _____ ____
# |  \/  |  / \|_   _| | | |          / ___|| \ | |_ _|  _ \| ____|  _ \
# | |\/| | / _ \ | | | |_| |   ____   \___ \|  \| || || |_) |  _| | |_) |
# | |  | |/ ___ \| | |  _  |  |____|   ___) | |\  || ||  __/| |___|  _ <
# |_|  |_/_/   \_\_| |_| |_|          |____/|_| \_|___|_|   |_____|_| \_\
#
#  main.py  ─  MATH SNIPER  |  Full Game Engine
#  Author   : DEVSHAALA-SANTHOSH Project
#  Version  : 2.0.0  (POV Edition)
#  Python   : 3.10+
#  Run      : python main.py
# =============================================================================

# ─────────────────────────────────────────────────────────────────────────────
#  STANDARD IMPORTS
# ─────────────────────────────────────────────────────────────────────────────
import os, sys, math, time, random, json, csv, datetime, threading, traceback
from typing import Optional, List, Tuple, Dict, Any

# ─────────────────────────────────────────────────────────────────────────────
#  PYGAME
# ─────────────────────────────────────────────────────────────────────────────
import pygame
import pygame.gfxdraw
from pygame.locals import *

# ─────────────────────────────────────────────────────────────────────────────
#  PROJECT UTILS
# ─────────────────────────────────────────────────────────────────────────────
try:
    from utils import (
        init_filesystem, load_settings, save_settings, get_groq_key,
        register_user, login_user, update_user_stats, get_user_profile,
        save_session, get_user_sessions, compute_session_stats,
        generate_session_id, rebuild_leaderboard, get_leaderboard,
        get_player_rank, get_badge, get_level_from_score, score_to_next_level,
        get_combo_multiplier, calculate_round_score, calculate_accuracy,
        generate_question_groq, load_cached_question, build_answer_set,
        _generate_question_fallback, QuestionPrefetcher,
        TargetMotionEngine, ParticleSystem, ScreenShake,
        CountdownTimer, FloatingText, FloatingTextManager,
        SoundManager, Colors, draw_crosshair, draw_target_bubble,
        ImageCache,
        clamp, lerp, ease_out_quad, ease_in_out_sine,
        point_in_circle, distance, format_score, format_time,
        truncate_text, shuffle_with_index, difficulty_from_level,
        generate_grid_positions, get_timestamp, safe_int, safe_float,
        DIFFICULTY_CONFIG, LEVEL_THRESHOLDS, BADGE_THRESHOLDS,
        COMBO_MULTIPLIERS, BASE_DIR, DATA_DIR, ASSETS_DIR,
        FONTS_DIR, SOUNDS_DIR, IMAGES_DIR,
        USERS_CSV, SESSIONS_CSV, LEADERBOARD_CSV,
        QUESTIONS_CSV, SETTINGS_JSON, LOGGER,
    )
except ImportError as _e:
    print(f"[FATAL] Could not import utils.py: {_e}")
    sys.exit(1)

# ─────────────────────────────────────────────────────────────────────────────
#  SCREEN / WINDOW CONSTANTS
# ─────────────────────────────────────────────────────────────────────────────
SW, SH        = 1280, 720          # base resolution
FPS_TARGET    = 60
TITLE         = "MATH SNIPER"
HUD_H         = 80                 # pixels reserved at top for HUD
ARENA_Y       = HUD_H              # game area starts here
ARENA_H       = SH - HUD_H

# ─────────────────────────────────────────────────────────────────────────────
#  PIXEL-ART COLOUR PALETTE  (8-bit vibrant)
# ─────────────────────────────────────────────────────────────────────────────
# Sky blues
C_SKY1        = (72,  144, 255)
C_SKY2        = (32,  80,  200)
C_SKY3        = (10,  20,  80 )
# Ground / terrain browns
C_GROUND1     = (180, 120, 50 )
C_GROUND2     = (120, 70,  20 )
C_GROUND3     = (80,  40,  10 )
# Pixel-art greens
C_LEAF1       = (50,  200, 80 )
C_LEAF2       = (30,  140, 50 )
C_LEAF3       = (20,  80,  30 )
# Neon game accents
C_NEON_GREEN  = (57,  255, 20 )
C_NEON_YELLOW = (255, 240, 0  )
C_NEON_CYAN   = (0,   240, 255)
C_NEON_PINK   = (255, 30,  180)
C_NEON_ORANGE = (255, 140, 0  )
C_NEON_RED    = (255, 40,  40 )
C_NEON_PURPLE = (180, 30,  255)
# UI neutrals
C_BLACK       = (0,   0,   0  )
C_WHITE       = (255, 255, 255)
C_DARK        = (8,   12,  20 )
C_PANEL       = (15,  22,  38 )
C_PANEL2      = (22,  35,  58 )
C_BORDER      = (40,  80,  140)
C_GRAY        = (90,  100, 120)
C_LGRAY       = (160, 170, 190)
# Target specific
C_TARGET_GOOD = (50,  220, 100)
C_TARGET_BAD  = (220, 50,  50 )
C_TARGET_GOLD = (255, 200, 30 )
C_TARGET_SKULL= (160, 40,  200)
# Scrolling background
C_BG_TILE1    = (18,  28,  50 )
C_BG_TILE2    = (22,  35,  62 )
# HUD bar
C_HUD_BG      = (8,   12,  25 )
C_HUD_SEP     = (40,  80,  160)

# ─────────────────────────────────────────────────────────────────────────────
#  GAME STATES
# ─────────────────────────────────────────────────────────────────────────────
STATE_BOOT        = "BOOT"
STATE_LOGIN       = "LOGIN"
STATE_SIGNUP      = "SIGNUP"
STATE_MENU        = "MENU"
STATE_DIFF_SELECT = "DIFF_SELECT"
STATE_COUNTDOWN   = "COUNTDOWN"
STATE_PLAYING     = "PLAYING"
STATE_PAUSED      = "PAUSED"
STATE_ROUND_END   = "ROUND_END"
STATE_LEVEL_UP    = "LEVEL_UP"
STATE_GAME_OVER   = "GAME_OVER"
STATE_LEADERBOARD = "LEADERBOARD"
STATE_PROFILE     = "PROFILE"
STATE_SETTINGS    = "SETTINGS"
STATE_CREDITS     = "CREDITS"
STATE_QUIT        = "QUIT"

# ─────────────────────────────────────────────────────────────────────────────
#  PIXEL FONT LOADER
# ─────────────────────────────────────────────────────────────────────────────

class FontManager:
    """Load Press Start 2P if available, fallback to system monospace."""
    _cache: Dict[Tuple[str,int,bool], pygame.font.Font] = {}

    @classmethod
    def get(cls, size: int, bold: bool = False) -> pygame.font.Font:
        key = ("pixel", size, bold)
        if key not in cls._cache:
            ttf = os.path.join(FONTS_DIR, "PressStart2P-Regular.ttf")
            if os.path.exists(ttf):
                cls._cache[key] = pygame.font.Font(ttf, size)
            else:
                cls._cache[key] = pygame.font.SysFont("consolas", size, bold=bold)
        return cls._cache[key]

    @classmethod
    def hud(cls, size: int) -> pygame.font.Font:
        key = ("hud", size, True)
        if key not in cls._cache:
            ttf = os.path.join(FONTS_DIR, "Orbitron-Bold.ttf")
            if os.path.exists(ttf):
                cls._cache[key] = pygame.font.Font(ttf, size)
            else:
                cls._cache[key] = pygame.font.SysFont("arial", size, bold=True)
        return cls._cache[key]


def render_text_shadow(surface: pygame.Surface, text: str,
                       font: pygame.font.Font,
                       color: Tuple, x: int, y: int,
                       shadow_color: Tuple = (0,0,0),
                       shadow_offset: int = 2,
                       center: bool = False) -> None:
    """Render text with pixel-art drop shadow."""
    s_surf = font.render(text, False, shadow_color)
    t_surf = font.render(text, False, color)
    if center:
        r = t_surf.get_rect(center=(x, y))
        surface.blit(s_surf, (r.x + shadow_offset, r.y + shadow_offset))
        surface.blit(t_surf, r)
    else:
        surface.blit(s_surf, (x + shadow_offset, y + shadow_offset))
        surface.blit(t_surf, (x, y))


def render_text_outline(surface: pygame.Surface, text: str,
                        font: pygame.font.Font,
                        color: Tuple, outline_color: Tuple,
                        x: int, y: int, center: bool = False) -> None:
    """Render text with full pixel outline (8 directions)."""
    t_surf = font.render(text, False, color)
    o_surf = font.render(text, False, outline_color)
    if center:
        r = t_surf.get_rect(center=(x, y))
        for dx in [-2, 0, 2]:
            for dy in [-2, 0, 2]:
                if dx != 0 or dy != 0:
                    surface.blit(o_surf, (r.x+dx, r.y+dy))
        surface.blit(t_surf, r)
    else:
        for dx in [-2, 0, 2]:
            for dy in [-2, 0, 2]:
                if dx != 0 or dy != 0:
                    surface.blit(o_surf, (x+dx, y+dy))
        surface.blit(t_surf, (x, y))


# ─────────────────────────────────────────────────────────────────────────────
#  PIXEL-ART DRAWING PRIMITIVES
# ─────────────────────────────────────────────────────────────────────────────

def draw_pixel_rect(surf: pygame.Surface, color: Tuple,
                    rect: pygame.Rect, border: int = 0,
                    border_color: Tuple = C_WHITE) -> None:
    """Draw a filled pixel-art rect with optional thick border."""
    pygame.draw.rect(surf, color, rect)
    if border > 0:
        pygame.draw.rect(surf, border_color, rect, border)


def draw_pixel_button(surf: pygame.Surface, rect: pygame.Rect,
                      text: str, font: pygame.font.Font,
                      bg: Tuple, fg: Tuple, border: Tuple,
                      hover: bool = False, active: bool = False) -> None:
    """Full pixel-art styled button with hover/active states."""
    bg_c = tuple(min(255, c+30) for c in bg) if hover else bg
    if active:
        bg_c = tuple(min(255, c+60) for c in bg)
        rect = rect.inflate(-4, -4)

    # Shadow
    shadow_r = rect.move(4, 4)
    pygame.draw.rect(surf, C_BLACK, shadow_r)
    # Body
    pygame.draw.rect(surf, bg_c, rect)
    # Top-left highlight
    pygame.draw.line(surf, tuple(min(255,c+80) for c in bg_c),
                     rect.topleft, rect.topright, 2)
    pygame.draw.line(surf, tuple(min(255,c+80) for c in bg_c),
                     rect.topleft, rect.bottomleft, 2)
    # Border
    pygame.draw.rect(surf, border, rect, 3)
    # Text
    render_text_shadow(surf, text, font, fg, rect.centerx, rect.centery,
                       C_BLACK, 2, center=True)


def draw_panel(surf: pygame.Surface, rect: pygame.Rect,
               bg: Tuple = C_PANEL, border: Tuple = C_NEON_GREEN,
               border_w: int = 3, corner: int = 0) -> None:
    """Draw a glowing panel with pixel-art border."""
    # Outer glow (1 px wider, semi-transparent simulation via dark ring)
    glow_r = rect.inflate(6, 6)
    for i in range(3, 0, -1):
        alpha = 60 - i*15
        glow_surf = pygame.Surface((glow_r.width, glow_r.height), pygame.SRCALPHA)
        pygame.draw.rect(glow_surf, (*border, alpha),
                         glow_surf.get_rect().inflate(-i*2, -i*2), 2)
        surf.blit(glow_surf, glow_r.topleft)
    pygame.draw.rect(surf, bg, rect)
    pygame.draw.rect(surf, border, rect, border_w)


def draw_app_logo(surf: pygame.Surface, x: int = 20, y: int = 20,
                  size: int = 64) -> None:
    """Draw the app icon logo in the top-left corner if available."""
    try:
        import pygame
        icon = ImageCache.get("icon.png")
        if not icon:
            return
        logo = pygame.transform.smoothscale(icon, (size, size))
        badge = pygame.Surface((size+10, size+10), pygame.SRCALPHA)
        pygame.draw.rect(badge, (10, 12, 20, 220), badge.get_rect(), border_radius=10)
        pygame.draw.rect(badge, (80, 160, 220, 180), badge.get_rect(), 2, border_radius=10)
        surf.blit(badge, (x-5, y-5))
        surf.blit(logo, (x, y))
    except ImportError:
        pass


def draw_health_bar(surf: pygame.Surface, x: int, y: int, w: int, h: int,
                    current: int, maximum: int,
                    color_full: Tuple = C_NEON_GREEN,
                    color_low: Tuple  = C_NEON_RED,
                    bg: Tuple = (20,20,20)) -> None:
    """Pixel-art HP/lives bar."""
    pygame.draw.rect(surf, bg,         (x, y, w, h))
    frac = clamp(current / max(maximum, 1), 0.0, 1.0)
    fill_w = int(w * frac)
    col = Colors.lerp(color_low, color_full, frac)
    if fill_w > 0:
        pygame.draw.rect(surf, col,    (x, y, fill_w, h))
    pygame.draw.rect(surf, C_WHITE,    (x, y, w, h), 2)


def draw_ammo_pips(surf: pygame.Surface, x: int, y: int,
                   current: int, maximum: int,
                   pip_w: int = 18, pip_h: int = 28, gap: int = 5) -> None:
    """Draw bullet pip icons for ammo count."""
    for i in range(maximum):
        rx = x + i * (pip_w + gap)
        color = C_NEON_YELLOW if i < current else C_GRAY
        pygame.draw.rect(surf, color,   (rx, y, pip_w, pip_h))
        pygame.draw.rect(surf, C_BLACK, (rx, y, pip_w, pip_h), 1)
        # Bullet tip
        tip_pts = [(rx+2, y), (rx+pip_w-2, y),
                   (rx+pip_w//2, y-6)]
        pygame.draw.polygon(surf, color, tip_pts)


# ─────────────────────────────────────────────────────────────────────────────
#  ANIMATED PARALLAX BACKGROUND
# ─────────────────────────────────────────────────────────────────────────────

class PixelBackground:
    """
    Scrolling pixel-art parallax background.
    Three layers: far sky, mid mountains, near ground.
    """
    def __init__(self, w: int, h: int):
        self.w, self.h = w, h
        self.scroll     = [0.0, 0.0, 0.0]   # per-layer scroll offsets
        self.speed      = [0.3, 0.7, 1.5]   # pixels per frame
        self._stars     = self._gen_stars(80)
        self._mountains = self._gen_mountains()
        self._clouds    = self._gen_clouds(12)
        self._platforms = self._gen_ground_tiles()

    def _gen_stars(self, n: int) -> List[Dict]:
        return [{"x": random.randint(0, self.w*2),
                 "y": random.randint(0, self.h//2),
                 "r": random.choice([1,1,1,2]),
                 "bright": random.randint(140,255)} for _ in range(n)]

    def _gen_mountains(self) -> List[Dict]:
        peaks = []
        x = 0
        while x < self.w * 2 + 400:
            h2 = random.randint(80, 220)
            w2 = random.randint(120, 280)
            col_idx = random.choice([0,1,2])
            cols = [(40,50,80),(55,65,110),(70,85,140)]
            peaks.append({"x": x, "h": h2, "w": w2, "col": cols[col_idx]})
            x += w2 // 2 + random.randint(20, 80)
        return peaks

    def _gen_clouds(self, n: int) -> List[Dict]:
        clouds = []
        for _ in range(n):
            clouds.append({
                "x": random.uniform(0, self.w * 2),
                "y": random.randint(30, 160),
                "w": random.randint(80, 200),
                "h": random.randint(25, 55),
                "speed": random.uniform(0.2, 0.6),
            })
        return clouds

    def _gen_ground_tiles(self) -> List[Dict]:
        tiles = []
        tile_w = 64
        num = (self.w * 2) // tile_w + 4
        for i in range(num):
            tiles.append({"x": i * tile_w, "variant": random.randint(0, 2)})
        return tiles

    def update(self) -> None:
        for i in range(3):
            self.scroll[i] += self.speed[i]
            if self.scroll[i] > self.w:
                self.scroll[i] -= self.w
        for c in self._clouds:
            c["x"] -= c["speed"]
            if c["x"] + c["w"] < 0:
                c["x"] = self.w * 2

    def draw(self, surf: pygame.Surface, t: float) -> None:
        # Try to draw PNG background first
        bg_img = ImageCache.get("bg_menu.png")
        if bg_img:
            # Scale background to fit window
            scaled_bg = pygame.transform.scale(bg_img, (self.w, self.h))
            surf.blit(scaled_bg, (0, 0))
            return
        
        # Fallback: procedural pixel art background
        # ── Sky gradient (pixel blocks) ────────────────────────────────────
        sky_bands = [
            (0,   0.25, (8,  12, 40)),
            (0.25,0.55, (20, 40, 100)),
            (0.55,0.80, (40, 80, 160)),
            (0.80,1.0,  (60, 120, 200)),
        ]
        for y0f, y1f, col in sky_bands:
            r = pygame.Rect(0, int(y0f*self.h), self.w, int((y1f-y0f)*self.h)+2)
            pygame.draw.rect(surf, col, r)

        # ── Stars (layer 0) ──────────────────────────────────────────────
        for s in self._stars:
            sx = int((s["x"] - self.scroll[0]) % (self.w * 2))
            if sx > self.w:
                continue
            pulse = int(s["bright"] * (0.7 + 0.3 * math.sin(t * 2.0 + s["x"])))
            pulse = clamp(pulse, 80, 255)
            col   = (pulse, pulse, pulse)
            if s["r"] == 1:
                surf.set_at((sx, s["y"]), col)
            else:
                pygame.draw.circle(surf, col, (sx, s["y"]), s["r"])

        # ── Clouds (layer 0.5) ───────────────────────────────────────────
        for c in self._clouds:
            cx = int(c["x"]) % (self.w * 2)
            if cx > self.w + c["w"]:
                continue
            pygame.draw.ellipse(surf, (200, 210, 230),
                                (cx, c["y"], c["w"], c["h"]))
            pygame.draw.ellipse(surf, (220, 230, 250),
                                (cx+10, c["y"]-8, c["w"]-20, c["h"]-4))
            pygame.draw.ellipse(surf, (180, 190, 215),
                                (cx, c["y"], c["w"], c["h"]), 2)

        # ── Mountains (layer 1) ──────────────────────────────────────────
        for m in self._mountains:
            mx = int((m["x"] - self.scroll[1]) % (self.w * 2))
            if mx - m["w"] > self.w or mx + m["w"] < 0:
                continue
            pts = [
                (mx,         self.h),
                (mx + m["w"], self.h),
                (mx + m["w"]//2, self.h - m["h"]),
            ]
            pygame.draw.polygon(surf, m["col"], pts)
            # Snow cap
            snow_y = self.h - m["h"]
            snow_h = m["h"] // 5
            snow_pts = [
                (mx + m["w"]//2, snow_y),
                (mx + m["w"]//2 - m["w"]//8, snow_y + snow_h),
                (mx + m["w"]//2 + m["w"]//8, snow_y + snow_h),
            ]
            pygame.draw.polygon(surf, (220, 230, 255), snow_pts)

        # ── Ground (layer 2) ─────────────────────────────────────────────
        ground_y = self.h - 60
        # Ground base
        pygame.draw.rect(surf, C_GROUND2, (0, ground_y, self.w, 60))
        pygame.draw.rect(surf, C_GROUND1, (0, ground_y, self.w, 14))
        pygame.draw.rect(surf, C_LEAF2,   (0, ground_y-6, self.w, 12))

        # Animated ground tiles
        tile_w = 64
        off = int(self.scroll[2]) % tile_w
        for i in range(self.w // tile_w + 2):
            tx = i * tile_w - off
            # Grass tufts
            for gx in [tx + 8, tx + 22, tx + 48]:
                if 0 <= gx < self.w:
                    pygame.draw.rect(surf, C_LEAF1,  (gx, ground_y - 10, 5, 10))
                    pygame.draw.rect(surf, C_LEAF2,  (gx+1, ground_y-14, 3, 6))
            # Ground seams
            pygame.draw.line(surf, C_GROUND3,
                             (tx, ground_y+14), (tx, ground_y+58), 1)

        # ── Near decorations ─────────────────────────────────────────────
        # Small pixel bushes near bottom
        bush_xs = [100, 350, 600, 850, 1100]
        off2 = int(self.scroll[2] * 1.8) % self.w
        for bx in bush_xs:
            rx = (bx - off2) % self.w
            self._draw_bush(surf, rx, ground_y - 2)

    def _draw_bush(self, surf: pygame.Surface, x: int, y: int) -> None:
        pygame.draw.ellipse(surf, C_LEAF2, (x-18, y-14, 36, 18))
        pygame.draw.ellipse(surf, C_LEAF1, (x-14, y-18, 28, 18))
        pygame.draw.ellipse(surf, C_LEAF3, (x-18, y-12, 36, 14), 2)
        pygame.draw.rect(surf,   C_GROUND2, (x-4, y, 8, 10))


# ─────────────────────────────────────────────────────────────────────────────
#  POV SNIPER SCOPE OVERLAY
# ─────────────────────────────────────────────────────────────────────────────

class ScopeOverlay:
    """
    POV sniper scope: darkened vignette with circular clear window,
    crosshair reticle, range markings, and scope sway.
    """
    def __init__(self, sw: int, sh: int):
        self.sw, self.sh  = sw, sh
        self.cx, self.cy  = sw // 2, sh // 2
        self.scope_r      = 280          # clear circle radius
        self.sway_x       = 0.0
        self.sway_y       = 0.0
        self.sway_t       = 0.0
        self.zoom_anim    = 0.0          # 0→1 zoom-in on startup
        self._dark_surf   = None
        self._build_dark_surface()
        # Breath effect
        self._breath_amp  = 3.0
        self._breath_speed = 0.8

    def _build_dark_surface(self) -> None:
        """Pre-render the dark vignette with scope hole."""
        s = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        # Fill dark
        s.fill((0, 0, 0, 210))
        # Cut circular hole (set alpha to 0)
        r = self.scope_r
        for y2 in range(self.sh):
            for x2 in range(self.sw):
                dx, dy = x2 - self.sw//2, y2 - self.sh//2
                if dx*dx + dy*dy <= r*r:
                    s.set_at((x2, y2), (0,0,0,0))
        self._dark_surf = s

    def update(self, dt: float, moving: bool = False) -> None:
        self.sway_t += dt
        # Breathing sway
        amp = self._breath_amp * (2.0 if moving else 1.0)
        self.sway_x = math.sin(self.sway_t * self._breath_speed * 1.3) * amp
        self.sway_y = math.sin(self.sway_t * self._breath_speed)       * amp
        # Zoom-in animation
        self.zoom_anim = min(1.0, self.zoom_anim + dt * 3.0)

    def get_center(self) -> Tuple[int, int]:
        """Return the screen position of the scope center (with sway)."""
        return (int(self.sw//2 + self.sway_x),
                int(self.sh//2 + self.sway_y))

    def draw(self, surf: pygame.Surface, t: float) -> None:
        cx = int(self.sw//2 + self.sway_x)
        cy = int(self.sh//2 + self.sway_y)
        r  = int(self.scope_r * ease_out_quad(self.zoom_anim))

        # ── Dark vignette ──────────────────────────────────────────────────
        # Fast per-frame: draw dark overlay with transparent circle hole
        dark = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        dark.fill((0, 0, 0, 200))
        # Cut hole using gfxdraw filled_circle with alpha 0
        pygame.draw.circle(dark, (0, 0, 0, 0), (cx, cy), r)
        surf.blit(dark, (0, 0))

        # ── Scope rim ─────────────────────────────────────────────────────
        pygame.draw.circle(surf, (20, 25, 40), (cx, cy), r + 18, 20)
        pygame.draw.circle(surf, (0, 0, 0),    (cx, cy), r + 4,  6)
        pygame.draw.circle(surf, C_NEON_GREEN,  (cx, cy), r,      2)
        pygame.draw.circle(surf, (0, 180, 100), (cx, cy), r + 2,  1)

        # ── Inner tint (green-tint on clear area) ─────────────────────────
        tint = pygame.Surface((r*2, r*2), pygame.SRCALPHA)
        tint.fill((0, 40, 0, 0))
        pygame.draw.circle(tint, (0, 30, 10, 25), (r, r), r)
        surf.blit(tint, (cx - r, cy - r))

        # ── Crosshair reticle ─────────────────────────────────────────────
        line_col  = (0, 255, 80)
        line_col2 = (0, 120, 40)
        thick = 1
        gap   = 22

        # Horizontal
        pygame.draw.line(surf, line_col2, (cx-r+5, cy), (cx-gap-5, cy), thick+1)
        pygame.draw.line(surf, line_col,  (cx-r+6, cy), (cx-gap,   cy), thick)
        pygame.draw.line(surf, line_col2, (cx+gap+5, cy), (cx+r-5, cy), thick+1)
        pygame.draw.line(surf, line_col,  (cx+gap,   cy), (cx+r-6, cy), thick)

        # Vertical
        pygame.draw.line(surf, line_col2, (cx, cy-r+5), (cx, cy-gap-5), thick+1)
        pygame.draw.line(surf, line_col,  (cx, cy-r+6), (cx, cy-gap),   thick)
        pygame.draw.line(surf, line_col2, (cx, cy+gap+5), (cx, cy+r-5), thick+1)
        pygame.draw.line(surf, line_col,  (cx, cy+gap),   (cx, cy+r-6), thick)

        # Center dot
        pygame.draw.circle(surf, (255, 80, 80), (cx, cy), 4)
        pygame.draw.circle(surf, C_NEON_GREEN,  (cx, cy), 2)

        # ── Range markings (mil-dot style) ────────────────────────────────
        for i in range(1, 5):
            dot_dist = int(r * 0.15 * i)
            col_d = (0, 200, 60) if i % 2 == 0 else (0, 150, 40)
            # Horizontal dots
            for side in [-1, 1]:
                dx = cx + side * dot_dist
                pygame.draw.circle(surf, col_d, (dx, cy), 3)
            # Vertical dots
            for side in [-1, 1]:
                dy = cy + side * dot_dist
                pygame.draw.circle(surf, col_d, (cx, dy), 3)

        # ── Tick marks on scope rim ────────────────────────────────────────
        for deg in range(0, 360, 15):
            rad   = math.radians(deg)
            tick_len = 12 if deg % 90 == 0 else (7 if deg % 45 == 0 else 4)
            tick_col = line_col if deg % 90 == 0 else line_col2
            ix = cx + int(math.cos(rad) * (r - tick_len))
            iy = cy + int(math.sin(rad) * (r - tick_len))
            ox = cx + int(math.cos(rad) * r)
            oy = cy + int(math.sin(rad) * r)
            pygame.draw.line(surf, tick_col, (ix, iy), (ox, oy), 1)

        # ── Elevation readout ─────────────────────────────────────────────
        elev_font = FontManager.get(8)
        pulse_a   = int(160 + 80 * math.sin(t * 2))
        for i, lbl in enumerate(["200M", "400M", "600M"]):
            ly = cy - 80 + i * 40
            s2 = elev_font.render(lbl, False, (0, 200, 60))
            s2.set_alpha(pulse_a)
            surf.blit(s2, (cx + r - 65, ly))

        # ── Wind indicator ─────────────────────────────────────────────────
        wind_x = cx - r + 8
        wind_y = cy - 20
        w_font = FontManager.get(7)
        w_surf = w_font.render("WIND", False, (0, 160, 80))
        surf.blit(w_surf, (wind_x, wind_y))
        # Arrow
        arrow_len = int(20 + 10 * math.sin(t * 0.5))
        pygame.draw.line(surf, (0, 200, 80),
                         (wind_x + 2, wind_y + 18),
                         (wind_x + 2 + arrow_len, wind_y + 18), 2)
        pygame.draw.polygon(surf, (0, 200, 80), [
            (wind_x + 2 + arrow_len,     wind_y + 14),
            (wind_x + 2 + arrow_len,     wind_y + 22),
            (wind_x + 2 + arrow_len + 8, wind_y + 18),
        ])


# ─────────────────────────────────────────────────────────────────────────────
#  BOOT / SPLASH SCREEN
# ─────────────────────────────────────────────────────────────────────────────

class BootScreen:
    """Animated intro splash with pixel logo reveal."""
    def __init__(self, sw: int, sh: int):
        self.sw, self.sh = sw, sh
        self.t           = 0.0
        self.phase       = 0          # 0=logo reveal, 1=hold, 2=fade out
        self.alpha        = 0
        self.done         = False
        self._bar_w       = 0
        self._bar_target  = sw

    LOGO_LINES = [
        "  ███╗   ███╗ █████╗ ████████╗██╗  ██╗",
        "  ████╗ ████║██╔══██╗╚══██╔══╝██║  ██║",
        "  ██╔████╔██║███████║   ██║   ███████║",
        "  ██║╚██╔╝██║██╔══██║   ██║   ██╔══██║",
        "  ██║ ╚═╝ ██║██║  ██║   ██║   ██║  ██║",
        "  ╚═╝     ╚═╝╚═╝  ╚═╝   ╚═╝   ╚═╝  ╚═╝",
        "",
        "  ███████╗███╗   ██╗██╗██████╗ ███████╗██████╗",
        "  ██╔════╝████╗  ██║██║██╔══██╗██╔════╝██╔══██╗",
        "  ███████╗██╔██╗ ██║██║██████╔╝█████╗  ██████╔╝",
        "  ╚════██║██║╚██╗██║██║██╔═══╝ ██╔══╝  ██╔══██╗",
        "  ███████║██║ ╚████║██║██║     ███████╗██║  ██║",
        "  ╚══════╝╚═╝  ╚═══╝╚═╝╚═╝     ╚══════╝╚═╝  ╚═╝",
    ]

    def update(self, dt: float) -> bool:
        self.t += dt
        if self.phase == 0:
            self.alpha = min(255, int(self.t * 300))
            self._bar_w = int(self.sw * clamp(self.t / 1.5, 0, 1))
            if self.t > 1.8:
                self.phase = 1
        elif self.phase == 1:
            if self.t > 3.2:
                self.phase = 2
        elif self.phase == 2:
            fade = (self.t - 3.2) * 2.5
            self.alpha = max(0, 255 - int(fade * 255))
            if self.alpha == 0:
                self.done = True
        return self.done

    def draw(self, surf: pygame.Surface) -> None:
        surf.fill(C_DARK)

        # Scanline background
        for y2 in range(0, self.sh, 4):
            pygame.draw.line(surf, (12, 18, 32), (0, y2), (self.sw, y2), 1)

        # Title
        font_big  = FontManager.get(36)
        font_sub  = FontManager.get(14)
        font_tiny = FontManager.get(9)

        cy = self.sh // 2 - 80

        # Glowing MATH text
        colors_cycle = [C_NEON_GREEN, C_NEON_CYAN, C_NEON_YELLOW,
                        C_NEON_PINK, C_NEON_ORANGE]
        title_letters = "MATH SNIPER"
        letter_x = self.sw // 2 - len(title_letters) * 22
        for i, ch in enumerate(title_letters):
            col = colors_cycle[i % len(colors_cycle)]
            reveal_t = clamp(self.t * 3 - i * 0.15, 0, 1)
            if reveal_t <= 0:
                continue
            alpha_l = int(ease_out_quad(reveal_t) * self.alpha)
            l_surf = font_big.render(ch, False, col)
            l_surf.set_alpha(alpha_l)
            surf.blit(l_surf, (letter_x + i * 44, cy))

        # Tagline
        tag = "[ AIM  •  SOLVE  •  SHOOT ]"
        t_surf = font_sub.render(tag, False, C_NEON_CYAN)
        t_surf.set_alpha(self.alpha)
        surf.blit(t_surf, t_surf.get_rect(center=(self.sw//2, cy + 80)))

        # Loading bar
        bar_rect = pygame.Rect(self.sw//2 - 300, cy + 130, 600, 16)
        pygame.draw.rect(surf, (20, 30, 50), bar_rect)
        pygame.draw.rect(surf, C_NEON_GREEN,
                         (bar_rect.x, bar_rect.y,
                          int(600 * clamp(self.t/1.8, 0, 1)), 16))
        pygame.draw.rect(surf, C_NEON_GREEN, bar_rect, 2)

        # PRESS ANY KEY pulse (phase 1+)
        if self.phase >= 1:
            pa = int(160 + 80 * math.sin(self.t * 4))
            ak_surf = font_tiny.render("PRESS ANY KEY TO CONTINUE", False, C_WHITE)
            ak_surf.set_alpha(pa)
            surf.blit(ak_surf, ak_surf.get_rect(center=(self.sw//2, cy + 180)))

        # Version tag
        v_surf = FontManager.get(7).render("v2.0  DEVSHAALA-SANTHOSH", False, C_GRAY)
        surf.blit(v_surf, (14, self.sh - 24))

        # Corner decorations
        for cx2, cy2, flip in [(0,0,0),(self.sw,0,1),(0,self.sh,2),(self.sw,self.sh,3)]:
            pts = [(cx2, cy2), (cx2+40*(1-2*(flip%2==1)), cy2),
                   (cx2, cy2+30*(1-2*(flip//2==1)))]
            pygame.draw.polygon(surf, C_NEON_GREEN, pts, 2)


# ─────────────────────────────────────────────────────────────────────────────
#  INPUT TEXT BOX
# ─────────────────────────────────────────────────────────────────────────────

class PixelInputBox:
    """Pixel-art styled text input field with cursor blink."""
    def __init__(self, rect: pygame.Rect, placeholder: str = "",
                 password: bool = False, max_len: int = 16,
                 font_size: int = 14):
        self.rect        = rect
        self.placeholder = placeholder
        self.password    = password
        self.max_len     = max_len
        self.text        = ""
        self.active      = False
        self.cursor_t    = 0.0
        self.font        = FontManager.get(font_size)
        self.error       = ""
        self._shake_t    = 0.0

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        """Returns text on Enter, None otherwise."""
        if event.type == MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
        if not self.active:
            return None
        if event.type == KEYDOWN:
            if event.key == K_RETURN:
                return self.text
            elif event.key == K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.key == K_ESCAPE:
                self.active = False
            elif len(self.text) < self.max_len:
                ch = event.unicode
                if ch.isprintable() and ch != " ":
                    self.text += ch
        return None

    def shake(self) -> None:
        """Trigger error shake animation."""
        self._shake_t = 0.3

    def update(self, dt: float) -> None:
        self.cursor_t  += dt
        self._shake_t   = max(0.0, self._shake_t - dt)

    def draw(self, surf: pygame.Surface) -> None:
        # Shake offset
        off_x = 0
        if self._shake_t > 0:
            off_x = int(math.sin(self._shake_t * 40) * 5)

        r = self.rect.move(off_x, 0)
        border_col = C_NEON_GREEN if self.active else C_BORDER
        bg_col     = (18, 28, 48) if self.active else (12, 18, 32)

        pygame.draw.rect(surf, bg_col, r)
        pygame.draw.rect(surf, border_col, r, 3)

        # Display text
        display = self.text if not self.password else "•" * len(self.text)
        if display:
            t_surf = self.font.render(display, False, C_WHITE)
            surf.blit(t_surf, (r.x + 12, r.centery - t_surf.get_height()//2))
        elif not self.active:
            p_surf = self.font.render(self.placeholder, False, C_GRAY)
            surf.blit(p_surf, (r.x + 12, r.centery - p_surf.get_height()//2))

        # Cursor
        if self.active and int(self.cursor_t * 2) % 2 == 0:
            tx = self.font.size(display)[0] if display else 0
            cx2 = r.x + 12 + tx + 2
            pygame.draw.line(surf, C_NEON_GREEN,
                             (cx2, r.y + 8), (cx2, r.y + r.h - 8), 2)

        # Error message
        if self.error:
            e_surf = FontManager.get(8).render(self.error, False, C_NEON_RED)
            surf.blit(e_surf, (r.x, r.y + r.h + 4))


# ─────────────────────────────────────────────────────────────────────────────
#  LOGIN SCREEN
# ─────────────────────────────────────────────────────────────────────────────

class LoginScreen:
    """
    Login screen with animated background, username + PIN fields,
    LOGIN / SIGNUP toggle, and decorative pixel art.
    """
    def __init__(self, sw: int, sh: int):
        self.sw, self.sh  = sw, sh
        self.bg           = PixelBackground(sw, sh)
        self.t            = 0.0
        self.mode         = "LOGIN"     # "LOGIN" | "SIGNUP"
        self.message      = ""
        self.msg_col      = C_NEON_GREEN
        self.msg_t        = 0.0

        cx = sw // 2
        panel_x = cx - 220
        panel_y = sh // 2 - 180

        self.user_box = PixelInputBox(
            pygame.Rect(panel_x, panel_y + 110, 440, 44),
            placeholder="ENTER USERNAME", max_len=16, font_size=13)
        self.pin_box  = PixelInputBox(
            pygame.Rect(panel_x, panel_y + 200, 440, 44),
            placeholder="ENTER PIN (4+ digits)", password=True, max_len=12, font_size=13)
        self.confirm_box = PixelInputBox(
            pygame.Rect(panel_x, panel_y + 290, 440, 44),
            placeholder="CONFIRM PIN", password=True, max_len=12, font_size=13)

        # Buttons
        self.btn_action  = pygame.Rect(panel_x,       panel_y + 360, 205, 48)
        self.btn_toggle  = pygame.Rect(panel_x + 235, panel_y + 360, 205, 48)
        self.btn_hover   = None

        # Pixel art decorations
        self._bullet_spin = 0.0
        self._star_scroll = 0.0

    def set_message(self, msg: str, success: bool = False) -> None:
        self.message = msg
        self.msg_col = C_NEON_GREEN if success else C_NEON_RED
        self.msg_t   = 3.0
        if not success:
            self.user_box.shake()
            self.pin_box.shake()

    def handle_events(self, events: List) -> Optional[Dict]:
        """Returns user_data dict on successful login, None otherwise."""
        for event in events:
            if event.type == MOUSEMOTION:
                self.btn_hover = None
                if self.btn_action.collidepoint(event.pos):
                    self.btn_hover = "action"
                elif self.btn_toggle.collidepoint(event.pos):
                    self.btn_hover = "toggle"

            if event.type == MOUSEBUTTONDOWN and event.button == 1:
                if self.btn_action.collidepoint(event.pos):
                    self._submit()
                elif self.btn_toggle.collidepoint(event.pos):
                    self._toggle_mode()

            if event.type == KEYDOWN and event.key == K_TAB:
                # Tab between fields
                if self.user_box.active:
                    self.user_box.active = False
                    self.pin_box.active  = True
                elif self.pin_box.active:
                    self.pin_box.active  = False
                    if self.mode == "SIGNUP":
                        self.confirm_box.active = True
                    else:
                        self._submit()
                elif self.confirm_box.active and self.mode == "SIGNUP":
                    self.confirm_box.active = False
                    self._submit()

            if event.type == KEYDOWN and event.key == K_RETURN:
                self._submit()

            self.user_box.handle_event(event)
            self.pin_box.handle_event(event)
            if self.mode == "SIGNUP":
                self.confirm_box.handle_event(event)

        # Check if login succeeded (set by _submit via game state)
        return self._pending_user

    _pending_user = None

    def _submit(self) -> None:
        u = self.user_box.text.strip().upper()
        p = self.pin_box.text.strip()

        if not u:
            self.set_message("USERNAME CANNOT BE EMPTY")
            return
        if not p:
            self.set_message("PIN CANNOT BE EMPTY")
            return

        if self.mode == "LOGIN":
            ok, msg, user_data = login_user(u, p)
            if ok:
                self.set_message(f"WELCOME BACK, {u}!", success=True)
                self._pending_user = user_data
            else:
                self.set_message(msg.upper())
        else:
            c = self.confirm_box.text.strip()
            if p != c:
                self.set_message("PINS DO NOT MATCH!")
                self.confirm_box.shake()
                return
            ok, msg = register_user(u, p)
            if ok:
                self.set_message(f"REGISTERED! NOW LOGIN, {u}!", success=True)
                self._toggle_mode(force="LOGIN")
            else:
                self.set_message(msg.upper())

    def _toggle_mode(self, force: Optional[str] = None) -> None:
        self.mode = force if force else ("SIGNUP" if self.mode == "LOGIN" else "LOGIN")
        self.message = ""
        self.user_box.text  = ""
        self.pin_box.text   = ""
        self.confirm_box.text = ""
        self.user_box.error = ""
        self.pin_box.error  = ""
        self._pending_user  = None

    def update(self, dt: float) -> None:
        self.t             += dt
        self._bullet_spin  += dt * 120    # degrees per second
        self._star_scroll  += dt
        self.bg.update()
        self.user_box.update(dt)
        self.pin_box.update(dt)
        self.confirm_box.update(dt)
        if self.msg_t > 0:
            self.msg_t -= dt

    def draw(self, surf: pygame.Surface) -> None:
        # Background
        self.bg.draw(surf, self.t)

        cx = self.sw // 2
        panel_y = self.sh // 2 - 180
        panel_h = 420 if self.mode == "SIGNUP" else 340
        panel_r = pygame.Rect(cx - 240, panel_y, 480, panel_h)

        # Tinted overlay behind panel
        ov = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 120))
        surf.blit(ov, (0, 0))

        # Panel
        draw_panel(surf, panel_r, bg=(8, 14, 28, 240),
                   border=C_NEON_GREEN, border_w=3)

        # ── LOGO / TITLE ──────────────────────────────────────────────────
        title_font = FontManager.get(22)
        sub_font   = FontManager.get(10)
        mode_font  = FontManager.get(13)

        colors_cycle = [C_NEON_GREEN, C_NEON_YELLOW, C_NEON_CYAN, C_NEON_PINK]
        letters      = "MATH SNIPER"
        lx = cx - len(letters) * 13
        for i, ch in enumerate(letters):
            col = colors_cycle[i % len(colors_cycle)]
            render_text_shadow(surf, ch, title_font, col,
                               lx + i*26, panel_y + 14,
                               (0,0,0), 2)

        # Animated crosshair decoration
        spin_r   = math.radians(self._bullet_spin)
        dec_cx   = panel_r.x + 30
        dec_cy   = panel_y + 30
        for deg in [0, 90, 180, 270]:
            a = spin_r + math.radians(deg)
            ex = dec_cx + int(math.cos(a)*14)
            ey = dec_cy + int(math.sin(a)*14)
            pygame.draw.line(surf, C_NEON_GREEN, (dec_cx, dec_cy), (ex, ey), 2)
        pygame.draw.circle(surf, C_NEON_RED, (dec_cx, dec_cy), 5)

        # Mode label
        mode_lbl = "— LOGIN —" if self.mode == "LOGIN" else "— CREATE ACCOUNT —"
        render_text_shadow(surf, mode_lbl, mode_font, C_NEON_CYAN,
                           cx, panel_y + 72, (0,0,0), 2, center=True)

        # ── Input fields ───────────────────────────────────────────────────
        lbl_font = FontManager.get(9)
        surf.blit(lbl_font.render("USERNAME", False, C_NEON_YELLOW),
                  (panel_r.x + 20, panel_y + 98))
        self.user_box.draw(surf)

        surf.blit(lbl_font.render("PIN", False, C_NEON_YELLOW),
                  (panel_r.x + 20, panel_y + 188))
        self.pin_box.draw(surf)

        if self.mode == "SIGNUP":
            surf.blit(lbl_font.render("CONFIRM PIN", False, C_NEON_YELLOW),
                      (panel_r.x + 20, panel_y + 278))
            self.confirm_box.draw(surf)

        # ── Buttons ────────────────────────────────────────────────────────
        btn_y_off = 90 if self.mode == "SIGNUP" else 0
        act_r    = self.btn_action.move(0, btn_y_off)
        tog_r    = self.btn_toggle.move(0, btn_y_off)

        action_lbl  = "LOGIN"   if self.mode == "LOGIN"  else "REGISTER"
        action_bg   = (20, 100, 40) if self.mode == "LOGIN" else (100, 40, 20)
        action_bord = C_NEON_GREEN  if self.mode == "LOGIN" else C_NEON_ORANGE

        draw_pixel_button(surf, act_r, action_lbl, FontManager.get(12),
                          action_bg, C_WHITE, action_bord,
                          hover=(self.btn_hover == "action"))

        toggle_lbl = "SIGN UP" if self.mode == "LOGIN" else "BACK TO LOGIN"
        draw_pixel_button(surf, tog_r, toggle_lbl, FontManager.get(10),
                          (30, 30, 80), C_NEON_CYAN, C_NEON_CYAN,
                          hover=(self.btn_hover == "toggle"))

        # ── Message ────────────────────────────────────────────────────────
        if self.message and self.msg_t > 0:
            alpha = min(255, int(self.msg_t * 255))
            m_surf = FontManager.get(9).render(self.message, False, self.msg_col)
            m_surf.set_alpha(alpha)
            surf.blit(m_surf, m_surf.get_rect(center=(cx, act_r.y + 70)))

        # ── Bottom hint ────────────────────────────────────────────────────
        hint = "TAB to switch fields  •  ENTER to submit"
        h_surf = FontManager.get(7).render(hint, False, C_GRAY)
        surf.blit(h_surf, h_surf.get_rect(center=(cx, act_r.y + 90)))


# ─────────────────────────────────────────────────────────────────────────────
#  MAIN MENU
# ─────────────────────────────────────────────────────────────────────────────

class MainMenu:
    """Animated main menu with parallax bg, floating pixel art, menu entries."""
    ITEMS = [
        ("PLAY",        STATE_DIFF_SELECT, C_NEON_GREEN),
        ("LEADERBOARD", STATE_LEADERBOARD, C_NEON_YELLOW),
        ("PROFILE",     STATE_PROFILE,     C_NEON_CYAN),
        ("SETTINGS",    STATE_SETTINGS,    C_NEON_ORANGE),
        ("CREDITS",     STATE_CREDITS,     C_NEON_PINK),
        ("QUIT",        STATE_QUIT,        C_NEON_RED),
    ]

    def __init__(self, sw: int, sh: int, username: str = "PLAYER"):
        self.sw, self.sh  = sw, sh
        self.bg           = PixelBackground(sw, sh)
        self.username     = username
        self.t            = 0.0
        self.selected     = 0
        self.hover        = -1
        self._float_t     = 0.0
        self._bullets     = self._spawn_bullets()
        self._draw_rects  : List[pygame.Rect] = []

    def _spawn_bullets(self) -> List[Dict]:
        """Decorative floating bullet sprites."""
        bullets = []
        for i in range(8):
            bullets.append({
                "x": random.randint(0, self.sw),
                "y": random.randint(80, self.sh - 80),
                "vx": random.choice([-1,1]) * random.uniform(0.3, 1.0),
                "vy": random.choice([-1,1]) * random.uniform(0.1, 0.4),
                "rot": random.randint(0, 360),
                "rot_speed": random.uniform(-90, 90),
                "col": random.choice([C_NEON_YELLOW, C_NEON_GREEN,
                                      C_NEON_CYAN, C_NEON_ORANGE]),
                "size": random.randint(6, 14),
            })
        return bullets

    def handle_events(self, events: List) -> Optional[str]:
        for event in events:
            if event.type == MOUSEMOTION:
                self.hover = -1
                for i, r in enumerate(self._draw_rects):
                    if r.collidepoint(event.pos):
                        self.hover = i

            if event.type == MOUSEBUTTONDOWN and event.button == 1:
                for i, r in enumerate(self._draw_rects):
                    if r.collidepoint(event.pos):
                        return self.ITEMS[i][1]

            if event.type == KEYDOWN:
                if event.key in (K_UP, K_w):
                    self.selected = (self.selected - 1) % len(self.ITEMS)
                elif event.key in (K_DOWN, K_s):
                    self.selected = (self.selected + 1) % len(self.ITEMS)
                elif event.key in (K_RETURN, K_SPACE):
                    return self.ITEMS[self.selected][1]
        return None

    def update(self, dt: float) -> None:
        self.t          += dt
        self._float_t   += dt
        self.bg.update()
        for b in self._bullets:
            b["x"]   += b["vx"]
            b["y"]   += b["vy"]
            b["rot"] += b["rot_speed"] * dt
            if b["x"] < -30: b["x"] = self.sw + 30
            if b["x"] > self.sw+30: b["x"] = -30
            if b["y"] < 60:  b["vy"] =  abs(b["vy"])
            if b["y"] > self.sh-60: b["vy"] = -abs(b["vy"])

    def draw(self, surf: pygame.Surface) -> None:
        self.bg.draw(surf, self.t)
        self._draw_rects = []

        # Dark overlay
        ov = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 100))
        surf.blit(ov, (0,0))

        # ── Title ─────────────────────────────────────────────────────────
        title_font = FontManager.get(28)
        letters    = "MATH SNIPER"
        cols_cycle = [C_NEON_GREEN, C_NEON_YELLOW, C_NEON_CYAN,
                      C_NEON_PINK, C_NEON_ORANGE]
        title_y    = 60
        lx         = self.sw//2 - len(letters)*18
        for i, ch in enumerate(letters):
            bob = math.sin(self.t * 2 + i * 0.5) * 4
            col = cols_cycle[i % len(cols_cycle)]
            render_text_shadow(surf, ch, title_font, col,
                               lx + i*36, int(title_y + bob),
                               (0,0,0), 3)

        # Subtitle
        sub = f"SNIPER: {self.username}"
        s_surf = FontManager.get(9).render(sub, False, C_NEON_CYAN)
        surf.blit(s_surf, s_surf.get_rect(center=(self.sw//2, title_y + 56)))

        # ── Menu items ────────────────────────────────────────────────────
        menu_x  = self.sw // 2
        start_y = 200
        item_h  = 58
        item_font = FontManager.get(14)

        for i, (lbl, _, col) in enumerate(self.ITEMS):
            is_sel = (i == self.selected)
            is_hov = (i == self.hover)
            bob    = math.sin(self.t * 2.5 + i * 0.8) * 3

            panel_w = 340 if not (is_sel or is_hov) else 380
            panel_h2 = 44
            iy       = int(start_y + i * item_h + bob)
            r = pygame.Rect(menu_x - panel_w//2, iy, panel_w, panel_h2)
            self._draw_rects.append(r)

            if is_sel or is_hov:
                # Glowing selected item
                glow_surf = pygame.Surface((panel_w+12, panel_h2+12), pygame.SRCALPHA)
                pygame.draw.rect(glow_surf, (*col, 40),
                                 glow_surf.get_rect(), 0)
                surf.blit(glow_surf, (r.x-6, r.y-6))
                draw_panel(surf, r, bg=(10, 20, 15), border=col, border_w=3)
                # Bullet markers
                bx = r.x - 18
                pygame.draw.polygon(surf, col, [
                    (bx,   iy + 14), (bx+12, iy+22), (bx, iy+30)
                ])
                pygame.draw.polygon(surf, col, [
                    (r.right+18, iy+14), (r.right+6, iy+22), (r.right+18, iy+30)
                ])
            else:
                draw_panel(surf, r, bg=(8, 14, 26), border=C_BORDER, border_w=2)

            render_text_outline(surf, lbl, item_font, col, C_BLACK,
                                menu_x, iy + panel_h2//2, center=True)

        # ── Floating bullet decorations ────────────────────────────────────
        for b in self._bullets:
            self._draw_bullet_sprite(surf, int(b["x"]), int(b["y"]),
                                     b["size"], b["col"], int(b["rot"]))

        # ── Keyboard hint ──────────────────────────────────────────────────
        hint = "↑↓ SELECT   ENTER CONFIRM   ESC QUIT"
        h_s  = FontManager.get(7).render(hint, False, C_GRAY)
        surf.blit(h_s, h_s.get_rect(center=(self.sw//2, self.sh - 20)))

    def _draw_bullet_sprite(self, surf: pygame.Surface,
                             x: int, y: int, size: int,
                             col: Tuple, rot: int) -> None:
        """Draw a tiny rotating bullet/target reticle."""
        rad = math.radians(rot)
        for deg in [0, 90, 180, 270]:
            a = rad + math.radians(deg)
            ex = x + int(math.cos(a) * size)
            ey = y + int(math.sin(a) * size)
            pygame.draw.line(surf, col, (x, y), (ex, ey), 1)
        pygame.draw.circle(surf, col, (x, y), size//3, 1)


# ─────────────────────────────────────────────────────────────────────────────
#  DIFFICULTY SELECT SCREEN
# ─────────────────────────────────────────────────────────────────────────────

class DifficultyScreen:
    """Animated difficulty selection with stats preview per difficulty."""
    DIFFS = [
        ("EASY",    C_NEON_GREEN,  "ARITHMETIC",   "30s TIMER", "3 DECOYS"),
        ("MEDIUM",  C_NEON_YELLOW, "ALGEBRA",      "22s TIMER", "4 DECOYS"),
        ("HARD",    C_NEON_ORANGE, "TRIGONOMETRY", "15s TIMER", "5 DECOYS"),
        ("EXTREME", C_NEON_RED,    "COMPETITIVE",  "10s TIMER", "6 DECOYS"),
    ]

    def __init__(self, sw: int, sh: int):
        self.sw, self.sh = sw, sh
        self.selected    = 0
        self.hover       = -1
        self.t           = 0.0
        self._rects: List[pygame.Rect] = []

    def handle_events(self, events: List) -> Optional[str]:
        for event in events:
            if event.type == MOUSEMOTION:
                self.hover = -1
                for i, r in enumerate(self._rects):
                    if r.collidepoint(event.pos):
                        self.hover = i
            if event.type == MOUSEBUTTONDOWN and event.button == 1:
                for i, r in enumerate(self._rects):
                    if r.collidepoint(event.pos):
                        return self.DIFFS[i][0]
            if event.type == KEYDOWN:
                if event.key in (K_LEFT, K_a):
                    self.selected = (self.selected - 1) % 4
                elif event.key in (K_RIGHT, K_d):
                    self.selected = (self.selected + 1) % 4
                elif event.key in (K_RETURN, K_SPACE):
                    return self.DIFFS[self.selected][0]
                elif event.key == K_ESCAPE:
                    return "BACK"
        return None

    def update(self, dt: float) -> None:
        self.t += dt

    def draw(self, surf: pygame.Surface) -> None:
        surf.fill(C_DARK)
        # Scanlines
        for y2 in range(0, self.sh, 3):
            pygame.draw.line(surf, (14, 18, 32), (0, y2), (self.sw, y2), 1)

        self._rects = []
        cx = self.sw // 2

        # Title
        render_text_shadow(surf, "SELECT DIFFICULTY",
                           FontManager.get(18), C_NEON_CYAN,
                           cx, 50, (0,0,0), 3, center=True)

        card_w, card_h = 260, 300
        total_w = 4 * card_w + 3 * 20
        start_x = cx - total_w // 2
        card_y  = 130

        for i, (name, col, topic, timer_str, decoy_str) in enumerate(self.DIFFS):
            is_sel = (i == self.selected) or (i == self.hover)
            cx2 = start_x + i * (card_w + 20)
            bob = math.sin(self.t * 2 + i * 1.2) * (6 if is_sel else 2)
            iy  = int(card_y + (0 if is_sel else 20) + bob)
            r   = pygame.Rect(cx2, iy, card_w, card_h + (20 if is_sel else 0))
            self._rects.append(r)

            # Card bg
            bg_col = (12, 24, 20) if is_sel else (8, 14, 22)
            draw_panel(surf, r, bg=bg_col, border=col, border_w=3 if is_sel else 2)

            # Difficulty name
            render_text_outline(surf, name, FontManager.get(14), col, C_BLACK,
                                r.centerx, r.y + 36, center=True)

            # Topic badge
            tb_r = pygame.Rect(r.x+10, r.y+62, r.w-20, 26)
            pygame.draw.rect(surf, (20, 30, 20), tb_r)
            pygame.draw.rect(surf, col, tb_r, 2)
            surf.blit(FontManager.get(8).render(topic, False, col),
                      (tb_r.centerx - FontManager.get(8).size(topic)[0]//2, tb_r.y+6))

            # Stats
            stat_font = FontManager.get(9)
            stats = [
                ("⏱", timer_str, C_NEON_CYAN),
                ("🎯", decoy_str, C_NEON_YELLOW),
                ("×", f"{DIFFICULTY_CONFIG[name]['score_mult']}x SCORE", col),
                ("↑", f"SPD {DIFFICULTY_CONFIG[name]['speed']}", C_LGRAY),
            ]
            for j, (icon, val, sc) in enumerate(stats):
                sy = r.y + 105 + j * 34
                pygame.draw.rect(surf, (15, 22, 35), (r.x+10, sy, r.w-20, 28))
                surf.blit(stat_font.render(val, False, sc), (r.x + 24, sy + 6))

            # Select indicator
            if is_sel:
                render_text_shadow(surf, "▼ SELECT ▼",
                                   FontManager.get(8), col,
                                   r.centerx, r.y + r.h - 22,
                                   (0,0,0), 1, center=True)

        # Back button
        back_r = pygame.Rect(cx - 80, self.sh - 55, 160, 38)
        draw_pixel_button(surf, back_r, "← BACK", FontManager.get(10),
                          (30,20,50), C_LGRAY, C_BORDER)

        hint = "← → to select   ENTER to confirm   ESC to go back"
        surf.blit(FontManager.get(7).render(hint, False, C_GRAY),
                  (cx - 220, self.sh - 22))


# ─────────────────────────────────────────────────────────────────────────────
#  HUD  (Heads-Up Display)
# ─────────────────────────────────────────────────────────────────────────────

class GameHUD:
    """
    Top-bar HUD: question text, score, level, lives, ammo, timer, combo.
    """
    def __init__(self, sw: int, hud_h: int):
        self.sw     = sw
        self.hud_h  = hud_h
        self._q_scroll  = 0      # for long questions
        self._q_scroll_t = 0.0

    def draw(self, surf: pygame.Surface,
             question: str, score: int, level: int,
             lives: int, max_lives: int,
             ammo: int, max_ammo: int,
             timer_frac: float, timer_str: str,
             combo: int, difficulty: str, t: float) -> None:

        # Background bar
        hud_surf = pygame.Surface((self.sw, self.hud_h), pygame.SRCALPHA)
        hud_surf.fill((5, 8, 18, 230))
        surf.blit(hud_surf, (0, 0))
        pygame.draw.line(surf, C_NEON_GREEN, (0, self.hud_h), (self.sw, self.hud_h), 2)

        # ── Timer bar (bottom of HUD) ──────────────────────────────────────
        bar_y = self.hud_h - 6
        timer_col = Colors.timer_color(timer_frac)
        pygame.draw.rect(surf, (20, 20, 30), (0, bar_y, self.sw, 6))
        pygame.draw.rect(surf, timer_col,    (0, bar_y, int(self.sw * timer_frac), 6))

        # ── SCORE ──────────────────────────────────────────────────────────
        sc_font  = FontManager.hud(18)
        lbl_font = FontManager.get(7)
        surf.blit(lbl_font.render("SCORE", False, C_GRAY), (14, 4))
        render_text_shadow(surf, format_score(score), sc_font, C_NEON_YELLOW,
                           14, 16, (0,0,0), 2)

        # ── LEVEL ──────────────────────────────────────────────────────────
        surf.blit(lbl_font.render("LEVEL", False, C_GRAY), (160, 4))
        render_text_shadow(surf, f"{level:02d}", sc_font, C_NEON_CYAN,
                           160, 16, (0,0,0), 2)

        # ── TIMER ──────────────────────────────────────────────────────────
        t_col = timer_col
        if timer_frac < 0.3:
            # Pulse red when low
            pa = 155 + int(100 * math.sin(t * 8))
            t_col = (min(255, pa), 40, 40)
        surf.blit(lbl_font.render("TIME", False, C_GRAY), (240, 4))
        render_text_shadow(surf, timer_str, sc_font, t_col,
                           240, 16, (0,0,0), 2)

        # ── COMBO ──────────────────────────────────────────────────────────
        if combo > 1:
            combo_col = Colors.COMBO_COLORS[min(combo-1, len(Colors.COMBO_COLORS)-1)]
            bob = int(math.sin(t*8)*3)
            render_text_outline(surf, f"x{combo} COMBO!",
                                FontManager.get(11), combo_col, C_BLACK,
                                350, 14 + bob, center=False)

        # ── LIVES ──────────────────────────────────────────────────────────
        surf.blit(lbl_font.render("LIVES", False, C_GRAY), (580, 4))
        for i in range(max_lives):
            heart_x = 580 + i * 30
            col = C_NEON_RED if i < lives else C_GRAY
            # Pixel heart shape
            for pts in [[(0,1),(1,0),(2,0),(3,1),(3,2),(2,3),(1,4),(0,3),(-1,2),(-1,1)],]:
                pygame.draw.circle(surf, col, (heart_x+12, 26), 8)
                pygame.draw.circle(surf, col, (heart_x+20, 26), 8)
                pygame.draw.polygon(surf, col, [
                    (heart_x+4,  30), (heart_x+16, 40), (heart_x+28, 30)
                ])

        # ── AMMO ───────────────────────────────────────────────────────────
        surf.blit(lbl_font.render("AMMO", False, C_GRAY), (680, 4))
        draw_ammo_pips(surf, 680, 18, ammo, max_ammo, pip_w=14, pip_h=22, gap=4)

        # ── QUESTION ──────────────────────────────────────────────────────
        q_font   = FontManager.get(12)
        q_max_w  = 440
        q_x      = self.sw // 2 - q_max_w // 2
        q_y      = 8

        # Question box
        q_box = pygame.Rect(q_x - 8, q_y - 2, q_max_w + 16, 66)
        pygame.draw.rect(surf, (10, 20, 40), q_box)
        pygame.draw.rect(surf, C_NEON_CYAN,  q_box, 2)

        surf.blit(lbl_font.render("SOLVE:", False, C_NEON_CYAN), (q_x, q_y))
        # Truncate long questions for HUD
        q_display = truncate_text(question, 38)
        q_col     = C_WHITE
        if timer_frac < 0.3:
            qa = 155 + int(100 * math.sin(t * 6))
            q_col = (255, qa, qa)
        render_text_shadow(surf, q_display, q_font, q_col,
                           q_x, q_y + 18, (0,0,0), 1)

        # Difficulty badge
        d_cols = {"EASY": C_NEON_GREEN, "MEDIUM": C_NEON_YELLOW,
                  "HARD": C_NEON_ORANGE, "EXTREME": C_NEON_RED}
        d_col = d_cols.get(difficulty, C_WHITE)
        d_r = pygame.Rect(self.sw - 110, 10, 96, 24)
        pygame.draw.rect(surf, (20, 10, 10), d_r)
        pygame.draw.rect(surf, d_col, d_r, 2)
        surf.blit(FontManager.get(8).render(difficulty, False, d_col),
                  (d_r.x + 6, d_r.y + 5))


# ─────────────────────────────────────────────────────────────────────────────
#  TARGET SPRITE
# ─────────────────────────────────────────────────────────────────────────────

class AnswerTarget:
    """
    A single answer bubble target with animation states:
    idle → hit → death
    """
    def __init__(self, x: int, y: int, text: str, is_correct: bool,
                 is_bonus: bool = False, is_skull: bool = False):
        self.x, self.y   = float(x), float(y)
        self.text        = text
        self.is_correct  = is_correct
        self.is_bonus    = is_bonus
        self.is_skull    = is_skull
        self.alive       = True
        self.hit         = False
        self.hit_t       = 0.0
        self.spawn_t     = 0.0      # time since spawn (for grow-in anim)
        self.radius      = 42
        self._wobble_t   = random.uniform(0, math.pi * 2)
        self._wobble_speed = random.uniform(1.5, 3.0)

        # Color assignment
        # Bonus and skull targets have unique colors for visual identification
        # Regular answers get randomized colors so correct answer is NOT obvious by color
        if is_bonus:
            self.color        = (180, 140, 10)
            self.border_color = C_TARGET_GOLD
        elif is_skull:
            self.color        = (80, 20, 100)
            self.border_color = C_TARGET_SKULL
        else:
            # Randomize colors for regular answers to make it harder
            # Color palette: blue, purple, teal, orange, pink, yellow-green
            color_palette = [
                (20, 80, 150),    # deep blue
                (120, 40, 150),   # purple
                (30, 120, 120),   # teal
                (150, 100, 30),   # orange-brown
                (150, 40, 100),   # pink-magenta
                (100, 120, 40),   # olive-green
                (60, 100, 150),   # slate blue
                (120, 80, 120),   # dusty purple
            ]
            self.color = random.choice(color_palette)
            self.border_color = (min(255, self.color[0]+80), 
                                min(255, self.color[1]+80), 
                                min(255, self.color[2]+80))

    def update(self, dt: float) -> bool:
        """Returns True while alive."""
        self.spawn_t += dt
        self._wobble_t += dt * self._wobble_speed
        if self.hit:
            self.hit_t += dt
            return self.hit_t < 0.6
        return self.alive

    def draw(self, surf: pygame.Surface, font: pygame.font.Font,
             t: float, show_hint: bool = False) -> None:
        # Grow-in animation
        grow = ease_out_quad(min(1.0, self.spawn_t * 3))
        r = int(self.radius * grow)
        if r < 4:
            return

        cx, cy = int(self.x), int(self.y)

        # Wobble
        cy += int(math.sin(self._wobble_t) * 5)

        if self.hit:
            # Death explosion shrink
            shrink = ease_out_quad(self.hit_t / 0.6)
            r      = int(r * (1.0 - shrink))
            alpha  = int(255 * (1.0 - shrink))
            if r < 2:
                return
            col = (255, 200, 50) if self.is_correct else (255, 80, 80)
            circ_surf = pygame.Surface((r*2+4, r*2+4), pygame.SRCALPHA)
            pygame.draw.circle(circ_surf, (*col, alpha), (r+2, r+2), r)
            surf.blit(circ_surf, (cx-r-2, cy-r-2))
            return

        # Shadow
        pygame.draw.circle(surf, (0,0,0), (cx+4, cy+4), r)

        # Fill
        pygame.draw.circle(surf, self.color, (cx, cy), r)

        # Border
        border_w = 3
        if show_hint and self.is_correct:
            pulse = int(160 + 80 * math.sin(t * 5))
            pygame.draw.circle(surf, (*C_NEON_GREEN, pulse), (cx,cy), r+8, 3)
        pygame.draw.circle(surf, self.border_color, (cx, cy), r, border_w)

        # Inner ring
        pygame.draw.circle(surf, tuple(min(255,c+60) for c in self.color),
                           (cx, cy), int(r * 0.7), 2)

        # Text
        t_surf = font.render(truncate_text(self.text, 7), False, C_WHITE)
        surf.blit(t_surf, t_surf.get_rect(center=(cx, cy)))

        # Type icon
        if self.is_bonus:
            # Try to use star image first
            star_img = ImageCache.get("star_bonus.png")
            if star_img:
                star_scaled = pygame.transform.scale(star_img, (r//2, r//2))
                star_rect = star_scaled.get_rect(center=(cx, cy - r - 8))
                surf.blit(star_scaled, star_rect)
            else:
                # Fallback: draw triangle
                pygame.draw.polygon(surf, C_NEON_YELLOW, [
                    (cx, cy-r-12), (cx+5, cy-r-2), (cx-5, cy-r-2)
                ])
        elif self.is_skull:
            # Try to use skull image first
            skull_img = ImageCache.get("skull.png")
            if skull_img:
                skull_scaled = pygame.transform.scale(skull_img, (int(r*1.2), int(r*1.2)))
                skull_rect = skull_scaled.get_rect(center=(cx, cy - r - 6))
                surf.blit(skull_scaled, skull_rect)
            else:
                # Fallback: draw X
                pygame.draw.line(surf, C_NEON_PURPLE,
                                 (cx-6, cy+r-10), (cx+6, cy+r-4), 2)
                pygame.draw.line(surf, C_NEON_PURPLE,
                                 (cx+6, cy+r-10), (cx-6, cy+r-4), 2)


# ─────────────────────────────────────────────────────────────────────────────
#  ROUND END OVERLAY
# ─────────────────────────────────────────────────────────────────────────────

class RoundEndOverlay:
    """Short animated overlay shown after each correct/wrong shot."""
    def __init__(self, sw: int, sh: int):
        self.sw, self.sh = sw, sh
        self.active      = False
        self.success     = False
        self.message     = ""
        self.sub_msg     = ""
        self.t           = 0.0
        self.duration    = 1.8

    def trigger(self, success: bool, message: str, sub: str = "") -> None:
        self.active  = True
        self.success = success
        self.message = message
        self.sub_msg = sub
        self.t       = 0.0

    def update(self, dt: float) -> bool:
        """Returns True when overlay is finished."""
        if not self.active:
            return True
        self.t += dt
        if self.t >= self.duration:
            self.active = False
            return True
        return False

    def draw(self, surf: pygame.Surface) -> None:
        if not self.active:
            return
        progress = self.t / self.duration
        alpha    = int(180 * (1 - ease_out_quad(min(1.0, progress * 2.5))))
        if alpha <= 0:
            return

        col  = C_NEON_GREEN if self.success else C_NEON_RED
        col2 = (0,100,30) if self.success else (100,0,0)

        # Flash overlay
        flash = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        flash.fill((*col2, alpha // 3))
        surf.blit(flash, (0, 0))

        # Text
        scale = ease_out_quad(min(1.0, self.t * 4))
        font_size = int(28 * scale)
        if font_size < 6:
            return
        m_surf = FontManager.get(min(font_size, 28)).render(self.message, False, col)
        m_surf.set_alpha(alpha)
        surf.blit(m_surf, m_surf.get_rect(center=(self.sw//2, self.sh//2 - 20)))

        if self.sub_msg:
            s_surf = FontManager.get(min(12, max(8, font_size//2))).render(
                self.sub_msg, False, C_WHITE)
            s_surf.set_alpha(alpha)
            surf.blit(s_surf, s_surf.get_rect(center=(self.sw//2, self.sh//2 + 30)))


# ─────────────────────────────────────────────────────────────────────────────
#  LEVEL-UP OVERLAY
# ─────────────────────────────────────────────────────────────────────────────

class LevelUpOverlay:
    """Full-screen animated level-up celebration."""
    def __init__(self, sw: int, sh: int):
        self.sw, self.sh = sw, sh
        self.active      = False
        self.new_level   = 1
        self.new_badge   = ""
        self.t           = 0.0
        self.duration    = 3.0
        self._stars: List[Dict] = []

    def trigger(self, level: int, badge: str) -> None:
        self.active    = True
        self.new_level = level
        self.new_badge = badge
        self.t         = 0.0
        self._stars    = [
            {"x": random.randint(0, self.sw),
             "y": random.randint(0, self.sh),
             "vy": random.uniform(-200, -80),
             "vx": random.uniform(-60, 60),
             "col": random.choice([C_NEON_GREEN, C_NEON_YELLOW,
                                   C_NEON_CYAN, C_NEON_PINK, C_NEON_ORANGE]),
             "r": random.randint(4, 10),
             "spin": random.uniform(-5, 5)}
            for _ in range(60)
        ]

    def update(self, dt: float) -> bool:
        if not self.active:
            return True
        self.t += dt
        for s in self._stars:
            s["x"] += s["vx"] * dt
            s["y"] += s["vy"] * dt
            s["vy"] += 200 * dt
        if self.t >= self.duration:
            self.active = False
            return True
        return False

    def draw(self, surf: pygame.Surface) -> None:
        if not self.active:
            return
        progress = self.t / self.duration
        alpha    = int(220 * (1 - max(0, progress - 0.7) / 0.3))

        ov = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        ov.fill((0, 8, 0, min(180, alpha)))
        surf.blit(ov, (0, 0))

        # Stars
        for s in self._stars:
            if 0 < s["x"] < self.sw and -20 < s["y"] < self.sh:
                pygame.draw.circle(surf, s["col"], (int(s["x"]), int(s["y"])), s["r"])

        # LEVEL UP text
        scale = ease_out_quad(min(1.0, self.t * 3))
        y_base = int(self.sh//2 - 60 + (1-scale)*80)
        render_text_outline(surf, "LEVEL UP!", FontManager.get(40),
                            C_NEON_YELLOW, C_BLACK,
                            self.sw//2, y_base, center=True)

        render_text_shadow(surf, f"LEVEL {self.new_level:02d}",
                           FontManager.get(22), C_NEON_GREEN,
                           self.sw//2, y_base + 60, (0,0,0), 2, center=True)

        if self.new_badge:
            b_surf = FontManager.get(12).render(
                f"BADGE: {self.new_badge}", False, C_NEON_CYAN)
            b_surf.set_alpha(int(alpha * scale))
            surf.blit(b_surf, b_surf.get_rect(center=(self.sw//2, y_base+105)))

        # Countdown to continue
        remain = max(0, self.duration - self.t)
        if remain < 1.5:
            ct_surf = FontManager.get(9).render(
                "CONTINUE...", False, C_WHITE)
            ct_a    = int(255 * (1 - remain/1.5))
            ct_surf.set_alpha(ct_a)
            surf.blit(ct_surf, ct_surf.get_rect(center=(self.sw//2, y_base+150)))


# ─────────────────────────────────────────────────────────────────────────────
#  GAME OVER SCREEN
# ─────────────────────────────────────────────────────────────────────────────

class GameOverScreen:
    """Animated game over screen with stats summary."""
    def __init__(self, sw: int, sh: int):
        self.sw, self.sh = sw, sh
        self.t           = 0.0
        self.stats: Dict = {}
        self._result     = None
        self._hover      = None
        self._btns: List[Tuple[str, pygame.Rect]] = []

    def set_stats(self, stats: Dict) -> None:
        self.stats   = stats
        self.t       = 0.0
        self._result = None

    def handle_events(self, events: List) -> Optional[str]:
        for event in events:
            if event.type == MOUSEMOTION:
                self._hover = None
                for lbl, r in self._btns:
                    if r.collidepoint(event.pos):
                        self._hover = lbl
            if event.type == MOUSEBUTTONDOWN and event.button == 1:
                for lbl, r in self._btns:
                    if r.collidepoint(event.pos):
                        return lbl
            if event.type == KEYDOWN:
                if event.key == K_r:
                    return "RETRY"
                elif event.key == K_m:
                    return "MENU"
                elif event.key == K_q:
                    return "QUIT"
        return None

    def update(self, dt: float) -> None:
        self.t += dt

    def draw(self, surf: pygame.Surface) -> None:
        # Dark red tinted overlay
        surf.fill((8, 4, 4))
        for y2 in range(0, self.sh, 4):
            pygame.draw.line(surf, (12, 6, 6), (0, y2), (self.sw, y2), 1)

        cx     = self.sw // 2
        cy_top = 60
        self._btns = []

        # GAME OVER text with reveal
        reveal = ease_out_quad(min(1.0, self.t * 1.5))
        scale  = int(32 * reveal)
        if scale > 4:
            # Red glowing title
            for off in range(4, 0, -1):
                s2 = FontManager.get(scale).render("GAME  OVER", False,
                                                   (min(255,off*40), 0, 0))
                s2.set_alpha(60)
                surf.blit(s2, s2.get_rect(center=(cx+off, cy_top+off)))
            render_text_outline(surf, "GAME  OVER", FontManager.get(scale),
                                C_NEON_RED, (80,0,0), cx, cy_top, center=True)

        # Stats box
        stats_r = pygame.Rect(cx - 280, cy_top + 70, 560, 300)
        draw_panel(surf, stats_r, bg=(12,6,6), border=C_NEON_RED, border_w=3)

        stat_rows = [
            ("FINAL SCORE",    format_score(self.stats.get("score", 0)),       C_NEON_YELLOW),
            ("LEVEL REACHED",  str(self.stats.get("level", 1)),                C_NEON_CYAN),
            ("ROUNDS PLAYED",  str(self.stats.get("rounds", 0)),               C_LGRAY),
            ("SHOTS FIRED",    str(self.stats.get("shots_fired", 0)),          C_LGRAY),
            ("HITS",           str(self.stats.get("shots_hit", 0)),            C_NEON_GREEN),
            ("ACCURACY",       f"{self.stats.get('accuracy', 0.0):.1f}%",      C_NEON_ORANGE),
            ("MAX COMBO",      f"x{self.stats.get('max_combo', 0)}",           C_NEON_PINK),
            ("TIME PLAYED",    format_time(self.stats.get("duration", 0)),     C_GRAY),
        ]

        lbl_f = FontManager.get(9)
        val_f = FontManager.hud(13)
        rows_per_col = 4
        col_w = 260

        for i, (lbl, val, col) in enumerate(stat_rows):
            col_n = i // rows_per_col
            row_n = i % rows_per_col
            rx    = stats_r.x + 20 + col_n * col_w
            ry    = stats_r.y + 20 + row_n * 68
            # Slide-in animation
            slide = ease_out_quad(min(1.0, max(0.0, self.t * 2.5 - i * 0.15)))
            rx    += int((1-slide) * 60)
            alpha_s = int(255 * slide)
            ls = lbl_f.render(lbl, False, C_GRAY)
            ls.set_alpha(alpha_s)
            surf.blit(ls, (rx, ry))
            vs = val_f.render(val, False, col)
            vs.set_alpha(alpha_s)
            surf.blit(vs, (rx, ry + 20))

        # Buttons
        btn_y = stats_r.y + stats_r.h + 20
        btn_defs = [
            ("RETRY",       "R — RETRY",     (30,80,30),  C_NEON_GREEN),
            ("MENU",        "M — MENU",      (30,30,80),  C_NEON_CYAN),
            ("LEADERBOARD", "L — BOARD",     (60,50,10),  C_NEON_YELLOW),
            ("QUIT",        "Q — QUIT",      (80,10,10),  C_NEON_RED),
        ]
        total_bw = len(btn_defs) * 140 + (len(btn_defs)-1) * 12
        bx_start = cx - total_bw // 2
        for i, (key, lbl, bg, col) in enumerate(btn_defs):
            r = pygame.Rect(bx_start + i*152, btn_y, 140, 44)
            self._btns.append((key, r))
            draw_pixel_button(surf, r, lbl, FontManager.get(10),
                              bg, C_WHITE, col,
                              hover=(self._hover == key))

        # High score indicator
        if self.stats.get("is_high_score", False):
            hs_t = self.t * 4
            hs_a = int(200 + 55 * math.sin(hs_t))
            hs_s = FontManager.get(14).render("★ NEW HIGH SCORE! ★", False, C_NEON_YELLOW)
            hs_s.set_alpha(hs_a)
            surf.blit(hs_s, hs_s.get_rect(center=(cx, btn_y + 62)))


# ─────────────────────────────────────────────────────────────────────────────
#  LEADERBOARD SCREEN
# ─────────────────────────────────────────────────────────────────────────────

class LeaderboardScreen:
    """Animated leaderboard with rank animations and badge display."""
    def __init__(self, sw: int, sh: int, current_user: str = ""):
        self.sw, self.sh    = sw, sh
        self.current_user   = current_user.upper()
        self.t              = 0.0
        self._entries: List[Dict] = []
        self._back_r        = pygame.Rect(sw//2 - 80, sh - 55, 160, 38)
        self._hover_back    = False
        self.refresh()

    def refresh(self) -> None:
        rebuild_leaderboard()
        self._entries = get_leaderboard(12)

    def handle_events(self, events: List) -> Optional[str]:
        for event in events:
            if event.type == MOUSEMOTION:
                self._hover_back = self._back_r.collidepoint(event.pos)
            if event.type == MOUSEBUTTONDOWN and event.button == 1:
                if self._back_r.collidepoint(event.pos):
                    return "BACK"
            if event.type == KEYDOWN:
                if event.key in (K_ESCAPE, K_m):
                    return "BACK"
        return None

    def update(self, dt: float) -> None:
        self.t += dt

    def draw(self, surf: pygame.Surface) -> None:
        surf.fill(C_DARK)
        for y2 in range(0, self.sh, 3):
            pygame.draw.line(surf, (12,14,26), (0,y2),(self.sw,y2),1)

        cx = self.sw // 2

        # Title
        render_text_shadow(surf, "LEADERBOARD",
                           FontManager.get(22), C_NEON_YELLOW,
                           cx, 28, (0,0,0), 3, center=True)

        # Column headers
        hy      = 80
        col_xs  = [60, 130, 400, 560, 680, 820, 960]
        col_lbf = FontManager.get(8)
        headers = ["#", "PLAYER", "SCORE", "LEVEL", "ACC%", "GAMES", "BADGE"]
        for lbl, hx in zip(headers, col_xs):
            surf.blit(col_lbf.render(lbl, False, C_NEON_CYAN), (hx, hy))

        pygame.draw.line(surf, C_NEON_GREEN, (40, hy+18), (self.sw-40, hy+18), 2)

        # Entries
        row_h   = 44
        row_y   = hy + 28
        rank_cols = [C_NEON_YELLOW, (200,200,200), (200,140,60)]

        for i, entry in enumerate(self._entries):
            slide  = ease_out_quad(min(1.0, max(0.0, self.t * 3.5 - i * 0.12)))
            row_x  = int((1-slide)*-80)
            ry     = row_y + i * row_h
            is_me  = (str(entry.get("username","")).upper() == self.current_user)

            # Row bg
            row_bg = (15, 30, 15) if is_me else (
                (20, 20, 40) if i % 2 == 0 else (12, 14, 28))
            row_r  = pygame.Rect(40 + row_x, ry, self.sw - 80, row_h - 4)
            pygame.draw.rect(surf, row_bg, row_r)
            if is_me:
                pygame.draw.rect(surf, C_NEON_GREEN, row_r, 2)

            rank   = int(entry.get("rank", i+1))
            r_col  = rank_cols[rank-1] if rank <= 3 else C_LGRAY
            name_c = C_NEON_GREEN if is_me else C_WHITE

            row_f  = FontManager.get(10)
            vals   = [
                (str(rank),                                  r_col,       col_xs[0]),
                (str(entry.get("username","?"))[:12],        name_c,      col_xs[1]),
                (format_score(int(entry.get("high_score",0))),C_NEON_YELLOW,col_xs[2]),
                (str(entry.get("max_level", 1)),             C_NEON_CYAN, col_xs[3]),
                (f"{safe_float(entry.get('accuracy_pct',0)):.1f}%",
                                                             C_NEON_ORANGE,col_xs[4]),
                (str(entry.get("total_games",0)),            C_LGRAY,     col_xs[5]),
                (str(entry.get("badge","RECRUIT"))[:10],     C_NEON_PINK, col_xs[6]),
            ]
            for val, col, vx in vals:
                v_s = row_f.render(val, False, col)
                v_s.set_alpha(int(255*slide))
                surf.blit(v_s, (vx + row_x, ry + 12))

            # Trophy for top 3
            if rank <= 3:
                trophy_col = [C_NEON_YELLOW, (200,200,200), (200,140,60)][rank-1]
                pygame.draw.polygon(surf, trophy_col, [
                    (row_r.x-24, ry+8), (row_r.x-10, ry+8),
                    (row_r.x-10, ry+30), (row_r.x-24, ry+30)
                ], 2)

        # Back button
        draw_pixel_button(surf, self._back_r, "← MENU", FontManager.get(10),
                          (20,20,60), C_LGRAY, C_BORDER,
                          hover=self._hover_back)


# ─────────────────────────────────────────────────────────────────────────────
#  PROFILE SCREEN
# ─────────────────────────────────────────────────────────────────────────────

class ProfileScreen:
    """Player profile with stats, session history, badge, rank."""
    def __init__(self, sw: int, sh: int, username: str):
        self.sw, self.sh = sw, sh
        self.username    = username.upper()
        self.t           = 0.0
        self._profile: Optional[Dict] = None
        self._agg_stats: Dict = {}
        self._sessions: List = []
        self._back_r     = pygame.Rect(sw//2 - 80, sh-55, 160, 38)
        self._hover_back = False
        self.refresh()

    def refresh(self) -> None:
        self._profile   = get_user_profile(self.username)
        self._agg_stats = compute_session_stats(self.username)
        df              = get_user_sessions(self.username, 5)
        self._sessions  = df.to_dict("records") if not df.empty else []

    def handle_events(self, events: List) -> Optional[str]:
        for event in events:
            if event.type == MOUSEMOTION:
                self._hover_back = self._back_r.collidepoint(event.pos)
            if event.type == MOUSEBUTTONDOWN and event.button == 1:
                if self._back_r.collidepoint(event.pos):
                    return "BACK"
            if event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    return "BACK"
        return None

    def update(self, dt: float) -> None:
        self.t += dt

    def draw(self, surf: pygame.Surface) -> None:
        surf.fill(C_DARK)
        for y2 in range(0, self.sh, 3):
            pygame.draw.line(surf, (10,14,24),(0,y2),(self.sw,y2),1)

        cx = self.sw // 2
        p  = self._profile or {}
        a  = self._agg_stats

        # Title
        render_text_shadow(surf, f"AGENT: {self.username}",
                           FontManager.get(16), C_NEON_CYAN,
                           cx, 24, (0,0,0), 2, center=True)

        badge    = str(p.get("badge",     get_badge(int(p.get("high_score",0)))))
        rank_val = get_player_rank(self.username)
        hi_score = int(p.get("high_score", 0))
        level    = int(p.get("max_level",  1))

        # ── Left panel: stats grid ─────────────────────────────────────────
        left_r = pygame.Rect(40, 72, 360, 380)
        draw_panel(surf, left_r, bg=(10,18,32), border=C_NEON_CYAN, border_w=2)

        surf.blit(FontManager.get(8).render("CAREER STATS", False, C_NEON_CYAN),
                  (left_r.x+12, left_r.y+10))

        stat_items = [
            ("HIGH SCORE",  format_score(hi_score),                      C_NEON_YELLOW),
            ("GLOBAL RANK", f"#{rank_val}" if rank_val > 0 else "UNRANKED", C_NEON_ORANGE),
            ("MAX LEVEL",   str(level),                                   C_NEON_GREEN),
            ("TOTAL GAMES", str(int(p.get("total_games",0))),             C_LGRAY),
            ("AVG SCORE",   format_score(int(a.get("avg_score",0))),      C_NEON_YELLOW),
            ("ACCURACY",    f"{a.get('overall_accuracy',0.0):.1f}%",      C_NEON_ORANGE),
            ("TOTAL SHOTS", str(a.get("total_shots",0)),                  C_LGRAY),
            ("TOTAL HITS",  str(a.get("total_hits",0)),                   C_NEON_GREEN),
            ("MAX COMBO",   f"x{a.get('max_combo',0)}",                   C_NEON_PINK),
            ("PLAY TIME",   format_time(a.get("total_duration",0)),       C_LGRAY),
        ]

        lf = FontManager.get(9)
        vf = FontManager.hud(11)
        for i, (lbl, val, col) in enumerate(stat_items):
            ix   = left_r.x + (0 if i < 5 else 180) + 14
            iy   = left_r.y + 34 + (i % 5) * 64
            slide = ease_out_quad(min(1.0, max(0, self.t*3 - i*0.12)))
            ls    = lf.render(lbl, False, C_GRAY)
            ls.set_alpha(int(255*slide))
            surf.blit(ls, (ix, iy))
            vs = vf.render(val, False, col)
            vs.set_alpha(int(255*slide))
            surf.blit(vs, (ix, iy+16))

        # ── Right panel: badge + recent sessions ──────────────────────────
        right_r = pygame.Rect(420, 72, 820, 380)
        draw_panel(surf, right_r, bg=(10,18,32), border=C_NEON_PINK, border_w=2)

        # Badge display
        badge_col = {
            "RECRUIT": C_GRAY, "SHARPSHOOTER": C_LGRAY,
            "MARKSMAN": C_NEON_YELLOW, "SNIPER": C_NEON_ORANGE,
            "ELITE": C_NEON_RED, "GHOST": C_NEON_PURPLE,
            "LEGEND": C_NEON_YELLOW,
        }.get(badge, C_WHITE)

        render_text_outline(surf, f"◆ {badge} ◆",
                            FontManager.get(14), badge_col, C_BLACK,
                            right_r.x + 200, right_r.y + 24, center=True)

        # Badge progress bar
        pts_needed, next_thresh = score_to_next_level(hi_score)
        if pts_needed > 0:
            bar_r = pygame.Rect(right_r.x+20, right_r.y+52, 360, 14)
            frac  = 1.0 - pts_needed / max(next_thresh, 1)
            draw_health_bar(surf, bar_r.x, bar_r.y, bar_r.w, bar_r.h,
                            int(frac*100), 100, C_NEON_YELLOW, C_NEON_RED)
            surf.blit(FontManager.get(7).render(
                f"{pts_needed} pts to next rank", False, C_GRAY),
                (bar_r.x, bar_r.y + 18))

        # Recent sessions table
        surf.blit(FontManager.get(8).render("RECENT SESSIONS", False, C_NEON_PINK),
                  (right_r.x+14, right_r.y+90))
        pygame.draw.line(surf, C_NEON_PINK,
                         (right_r.x+10, right_r.y+104),
                         (right_r.right-10, right_r.y+104), 1)

        sess_headers = ["DATE", "DIFF", "SCORE", "LVL", "ACC%", "COMBO"]
        sh_xs        = [right_r.x+10, right_r.x+140, right_r.x+270,
                        right_r.x+370, right_r.x+450, right_r.x+540]
        sf           = FontManager.get(8)
        for lbl, sx in zip(sess_headers, sh_xs):
            surf.blit(sf.render(lbl, False, C_NEON_CYAN), (sx, right_r.y+108))

        for j, sess in enumerate(self._sessions[:5]):
            sy    = right_r.y + 128 + j * 40
            slide = ease_out_quad(min(1.0, max(0, self.t*3 - j*0.15)))
            alpha = int(255*slide)
            ts    = str(sess.get("timestamp",""))[:10]
            vals  = [ts,
                     str(sess.get("difficulty","?"))[:6],
                     format_score(int(safe_float(sess.get("score",0)))),
                     str(int(safe_float(sess.get("level_reached",1)))),
                     f"{safe_float(sess.get('accuracy_pct',0)):.0f}%",
                     f"x{int(safe_float(sess.get('max_combo',0)))}"]
            cols2 = [C_LGRAY, C_NEON_CYAN, C_NEON_YELLOW,
                     C_NEON_GREEN, C_NEON_ORANGE, C_NEON_PINK]
            for val, col, vx in zip(vals, cols2, sh_xs):
                vs = sf.render(val, False, col)
                vs.set_alpha(alpha)
                surf.blit(vs, (vx, sy))

        draw_pixel_button(surf, self._back_r, "← MENU", FontManager.get(10),
                          (20,20,60), C_LGRAY, C_BORDER,
                          hover=self._hover_back)


# ─────────────────────────────────────────────────────────────────────────────
#  SETTINGS SCREEN
# ─────────────────────────────────────────────────────────────────────────────

class SettingsScreen:
    """Settings panel: volume, crosshair, API key, display toggles."""
    def __init__(self, sw: int, sh: int):
        self.sw, self.sh = sw, sh
        self.t           = 0.0
        self.settings    = load_settings()
        self._hover      = None
        self._back_r     = pygame.Rect(sw//2-80, sh-58, 160, 38)
        self._save_r     = pygame.Rect(sw//2+10, sh-58, 160, 38)
        self._api_box    = PixelInputBox(
            pygame.Rect(sw//2-200, 320, 400, 40),
            placeholder="gsk_...", max_len=80, font_size=9)
        self._api_box.text = str(self.settings.get("groq_api_key",""))
        self._saved_msg  = ""
        self._saved_t    = 0.0
        # Toggle states
        self.toggles = {
            "fullscreen": True,
            "show_fps":   bool(self.settings.get("show_fps",   True)),
        }
        self.sliders = {
            "sfx_volume":   float(self.settings.get("sfx_volume",   0.8)),
            "music_volume": float(self.settings.get("music_volume", 0.5)),
        }
        self.crosshair_styles = ["CLASSIC","CIRCLE","TACTICAL","DOT"]
        self.ch_idx = self.crosshair_styles.index(
            str(self.settings.get("crosshair_style","CLASSIC")))
        self._slider_drag: Optional[str] = None

    def handle_events(self, events: List) -> Optional[str]:
        for event in events:
            if event.type == MOUSEMOTION:
                self._hover = None
                for lbl, r in [("back",self._back_r),("save",self._save_r)]:
                    if r.collidepoint(event.pos):
                        self._hover = lbl
                if self._slider_drag and event.type == MOUSEMOTION:
                    pass   # handled below

            if event.type == MOUSEBUTTONDOWN and event.button == 1:
                if self._back_r.collidepoint(event.pos):
                    return "BACK"
                if self._save_r.collidepoint(event.pos):
                    self._save()

            if event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    return "BACK"
                if event.key == K_s and pygame.key.get_mods() & KMOD_CTRL:
                    self._save()

            self._api_box.handle_event(event)
        return None

    def _save(self) -> None:
        self.settings["groq_api_key"]     = self._api_box.text.strip()
        self.settings["fullscreen"]       = True
        self.settings["show_fps"]         = self.toggles["show_fps"]
        self.settings["sfx_volume"]       = self.sliders["sfx_volume"]
        self.settings["music_volume"]     = self.sliders["music_volume"]
        self.settings["crosshair_style"]  = self.crosshair_styles[self.ch_idx]
        save_settings(self.settings)
        self._saved_msg = "SETTINGS SAVED!"
        self._saved_t   = 2.5

    def update(self, dt: float) -> None:
        self.t += dt
        self._api_box.update(dt)
        if self._saved_t > 0:
            self._saved_t -= dt

    def draw(self, surf: pygame.Surface) -> None:
        surf.fill(C_DARK)
        for y2 in range(0, self.sh, 3):
            pygame.draw.line(surf, (10,12,22),(0,y2),(self.sw,y2),1)

        cx = self.sw // 2
        render_text_shadow(surf, "SETTINGS", FontManager.get(18), C_NEON_ORANGE,
                           cx, 24, (0,0,0), 3, center=True)

        panel_r = pygame.Rect(cx-340, 70, 680, 500)
        draw_panel(surf, panel_r, bg=(8,14,26), border=C_NEON_ORANGE, border_w=3)

        lf = FontManager.get(9)
        tf = FontManager.get(10)

        # ── Volume sliders ────────────────────────────────────────────────
        surf.blit(FontManager.get(8).render("AUDIO", False, C_NEON_ORANGE),
                  (panel_r.x+20, panel_r.y+14))
        for i, (key, lbl) in enumerate([
            ("sfx_volume","SFX VOLUME"), ("music_volume","MUSIC VOLUME")]):
            sy   = panel_r.y + 40 + i * 56
            surf.blit(lf.render(lbl, False, C_LGRAY), (panel_r.x+20, sy))
            # Bar
            bar_r = pygame.Rect(panel_r.x+20, sy+18, 300, 16)
            pygame.draw.rect(surf, (20,20,30), bar_r)
            fill_w = int(300 * self.sliders[key])
            pygame.draw.rect(surf, C_NEON_ORANGE, (bar_r.x, bar_r.y, fill_w, 16))
            pygame.draw.rect(surf, C_LGRAY, bar_r, 2)
            # Drag handle
            hx = bar_r.x + fill_w
            pygame.draw.rect(surf, C_WHITE, (hx-6, bar_r.y-4, 12, 24))
            # Percentage
            surf.blit(lf.render(f"{int(self.sliders[key]*100)}%", False, C_WHITE),
                      (bar_r.x + 310, sy+18))

        # ── Crosshair selector ────────────────────────────────────────────
        sy = panel_r.y + 168
        surf.blit(lf.render("CROSSHAIR STYLE", False, C_LGRAY), (panel_r.x+20, sy))
        for ci, style in enumerate(self.crosshair_styles):
            cr = pygame.Rect(panel_r.x+20+ci*140, sy+20, 130, 36)
            is_sel = (ci == self.ch_idx)
            pygame.draw.rect(surf, (20,30,20) if is_sel else (12,18,28), cr)
            pygame.draw.rect(surf, C_NEON_GREEN if is_sel else C_BORDER, cr, 2)
            surf.blit(tf.render(style, False, C_NEON_GREEN if is_sel else C_LGRAY),
                      (cr.x+8, cr.y+10))
            if pygame.mouse.get_pressed()[0]:
                if cr.collidepoint(pygame.mouse.get_pos()):
                    self.ch_idx = ci

        # ── Toggles ────────────────────────────────────────────────────────
        sy = panel_r.y + 250
        surf.blit(lf.render("DISPLAY", False, C_LGRAY), (panel_r.x+20, sy))
        show_fps_r = pygame.Rect(panel_r.x+20, sy+22, 200, 34)
        is_on = self.toggles["show_fps"]
        pygame.draw.rect(surf, (10,40,10) if is_on else (30,10,10), show_fps_r)
        pygame.draw.rect(surf, C_NEON_GREEN if is_on else C_NEON_RED, show_fps_r, 2)
        surf.blit(tf.render(f"SHOW FPS: {'ON' if is_on else 'OFF'}",
                            False, C_NEON_GREEN if is_on else C_NEON_RED),
                  (show_fps_r.x+8, show_fps_r.y+8))
        if pygame.mouse.get_pressed()[0] and show_fps_r.collidepoint(pygame.mouse.get_pos()):
            self.toggles["show_fps"] = not self.toggles["show_fps"]

        # Fullscreen is always enabled in this build.
        info_r = pygame.Rect(panel_r.x+240, sy+22, 360, 34)
        pygame.draw.rect(surf, (20,20,30), info_r)
        pygame.draw.rect(surf, C_NEON_YELLOW, info_r, 2)
        surf.blit(tf.render("FULLSCREEN MODE IS ALWAYS ON", False, C_NEON_YELLOW),
                  (info_r.x+8, info_r.y+8))

        # ── API Key ────────────────────────────────────────────────────────
        sy = panel_r.y + 320
        surf.blit(lf.render("GROQ API KEY", False, C_LGRAY), (panel_r.x+20, sy))
        surf.blit(FontManager.get(7).render(
            "Get free key at: console.groq.com", False, C_GRAY),
            (panel_r.x+20, sy+16))
        self._api_box.draw(surf)

        # ── Saved message ──────────────────────────────────────────────────
        if self._saved_t > 0:
            alpha = min(255, int(self._saved_t * 180))
            sm = FontManager.get(10).render(self._saved_msg, False, C_NEON_GREEN)
            sm.set_alpha(alpha)
            surf.blit(sm, sm.get_rect(center=(cx, panel_r.y+panel_r.h+18)))

        # ── Buttons ────────────────────────────────────────────────────────
        draw_pixel_button(surf, self._back_r, "← BACK", FontManager.get(10),
                          (20,20,60), C_LGRAY, C_BORDER,
                          hover=(self._hover == "back"))
        draw_pixel_button(surf, self._save_r, "SAVE ✓", FontManager.get(10),
                          (20,80,20), C_NEON_GREEN, C_NEON_GREEN,
                          hover=(self._hover == "save"))


# ─────────────────────────────────────────────────────────────────────────────
#  CREDITS SCREEN
# ─────────────────────────────────────────────────────────────────────────────

class CreditsScreen:
    """Scrolling pixel-art credits."""
    CREDITS = [
        ("", ""),
        ("MATH SNIPER", ""),
        ("VERSION 2.0 — POV EDITION", ""),
        ("", ""),
        ("DEVELOPMENT", ""),
        ("DEVSHAALA-SANTHOSH PROJECT", ""),
        ("", ""),
        ("POWERED BY", ""),
        ("PYGAME 2.6", "game engine"),
        ("GROQ / LLAMA-3.1-8B", "AI question engine"),
        ("PANDAS + NUMPY", "data & math"),
        ("PYTHON 3.10+", "language"),
        ("", ""),
        ("FONTS", ""),
        ("PRESS START 2P", "Cody \"CodeMan38\" Boisclair"),
        ("ORBITRON", "The League of Moveable Type"),
        ("", ""),
        ("SOUNDS", ""),
        ("FREESOUND.ORG", "CC0 sound effects"),
        ("OPENGAMEART.ORG", "game assets"),
        ("", ""),
        ("SPECIAL THANKS", ""),
        ("YOU — THE PLAYER!", "for shooting answers"),
        ("MATH TEACHERS EVERYWHERE", "for the inspiration"),
        ("", ""),
        ("AIM. SOLVE. SHOOT.", ""),
        ("", ""),
        ("© 2025 DEVSHAALA-SANTHOSH", ""),
        ("", ""),
        ("", ""),
    ]

    def __init__(self, sw: int, sh: int):
        self.sw, self.sh = sw, sh
        self.t           = 0.0
        self.scroll_y    = float(sh)
        self._back_r     = pygame.Rect(20, sh-50, 130, 36)
        self._hover      = False

    def handle_events(self, events: List) -> Optional[str]:
        for event in events:
            if event.type == MOUSEMOTION:
                self._hover = self._back_r.collidepoint(event.pos)
            if event.type == MOUSEBUTTONDOWN and event.button == 1:
                if self._back_r.collidepoint(event.pos):
                    return "BACK"
            if event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    return "BACK"
        return None

    def update(self, dt: float) -> None:
        self.t        += dt
        self.scroll_y -= 60 * dt
        if self.scroll_y < -(len(self.CREDITS) * 50):
            self.scroll_y = float(self.sh)

    def draw(self, surf: pygame.Surface) -> None:
        surf.fill(C_DARK)
        for y2 in range(0, self.sh, 3):
            pygame.draw.line(surf, (10,12,22),(0,y2),(self.sw,y2),1)

        cx   = self.sw // 2
        cols = [C_NEON_GREEN, C_NEON_YELLOW, C_NEON_CYAN, C_NEON_PINK, C_NEON_ORANGE]

        for i, (main, sub) in enumerate(self.CREDITS):
            y2 = int(self.scroll_y + i * 50)
            if y2 < -60 or y2 > self.sh + 10:
                continue
            if main == "" and sub == "":
                continue
            if sub == "" and main:
                col = cols[i % len(cols)]
                render_text_shadow(surf, main, FontManager.get(13), col,
                                   cx, y2, (0,0,0), 2, center=True)
            elif main:
                col1 = C_WHITE
                render_text_shadow(surf, main, FontManager.get(11), col1,
                                   cx - 20, y2, (0,0,0), 1, center=True)
                sub_s = FontManager.get(8).render(sub, False, C_GRAY)
                surf.blit(sub_s, sub_s.get_rect(center=(cx, y2+22)))

        # Top/bottom fade
        for fade_y, flip in [(0, False), (self.sh, True)]:
            for j in range(80):
                a = int(255 * j / 80)
                fy = fade_y + j * (1 if not flip else -1)
                line = pygame.Surface((self.sw, 1), pygame.SRCALPHA)
                line.fill((8, 8, 16, a))
                surf.blit(line, (0, fy))

        draw_pixel_button(surf, self._back_r, "← BACK", FontManager.get(9),
                          (20,20,60), C_LGRAY, C_BORDER, hover=self._hover)


# ─────────────────────────────────────────────────────────────────────────────
#  PAUSE OVERLAY
# ─────────────────────────────────────────────────────────────────────────────

class PauseOverlay:
    """Semi-transparent pause menu drawn over the game."""
    ITEMS = [("RESUME", "RESUME"), ("MENU", "MAIN MENU"),
             ("SETTINGS","SETTINGS"), ("QUIT","QUIT GAME")]

    def __init__(self, sw: int, sh: int):
        self.sw, self.sh = sw, sh
        self.selected    = 0
        self.t           = 0.0
        self._rects: List[pygame.Rect] = []
        self._hover = -1

    def handle_events(self, events: List) -> Optional[str]:
        for event in events:
            if event.type == MOUSEMOTION:
                self._hover = -1
                for i, r in enumerate(self._rects):
                    if r.collidepoint(event.pos):
                        self._hover = i
            if event.type == MOUSEBUTTONDOWN and event.button == 1:
                for i, r in enumerate(self._rects):
                    if r.collidepoint(event.pos):
                        return self.ITEMS[i][0]
            if event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    return "RESUME"
                elif event.key in (K_UP, K_w):
                    self.selected = (self.selected-1)%len(self.ITEMS)
                elif event.key in (K_DOWN, K_s):
                    self.selected = (self.selected+1)%len(self.ITEMS)
                elif event.key in (K_RETURN, K_SPACE):
                    return self.ITEMS[self.selected][0]
        return None

    def update(self, dt: float) -> None:
        self.t += dt

    def draw(self, surf: pygame.Surface) -> None:
        # Semi-transparent overlay
        ov = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 160))
        surf.blit(ov, (0,0))

        cx    = self.sw // 2
        self._rects = []

        render_text_outline(surf, "PAUSED", FontManager.get(32),
                            C_NEON_YELLOW, C_BLACK,
                            cx, self.sh//2 - 130, center=True)

        for i, (key, lbl) in enumerate(self.ITEMS):
            is_sel = (i == self.selected) or (i == self._hover)
            bob    = math.sin(self.t*3 + i*0.8)*3
            iy     = self.sh//2 - 50 + i*60 + int(bob)
            r      = pygame.Rect(cx-140, iy, 280, 44)
            self._rects.append(r)
            cols_map = {"RESUME":C_NEON_GREEN,"MENU":C_NEON_CYAN,
                        "SETTINGS":C_NEON_ORANGE,"QUIT":C_NEON_RED}
            col = cols_map.get(key, C_WHITE)
            if is_sel:
                draw_panel(surf, r, bg=(10,20,10), border=col, border_w=3)
            else:
                draw_panel(surf, r, bg=(8,10,18), border=C_BORDER, border_w=2)
            render_text_shadow(surf, lbl, FontManager.get(13), col,
                               cx, iy+22, (0,0,0), 2, center=True)


# ─────────────────────────────────────────────────────────────────────────────
#  COUNTDOWN OVERLAY  (3-2-1-GO!)
# ─────────────────────────────────────────────────────────────────────────────

class CountdownOverlay:
    def __init__(self, sw: int, sh: int):
        self.sw, self.sh = sw, sh
        self.t           = 0.0
        self.done        = False

    def reset(self) -> None:
        self.t    = 0.0
        self.done = False

    def update(self, dt: float) -> bool:
        self.t += dt
        if self.t >= 4.0:
            self.done = True
        return self.done

    def draw(self, surf: pygame.Surface) -> None:
        if self.done:
            return
        ov = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        ov.fill((0,0,0,120))
        surf.blit(ov, (0,0))

        beat = self.t % 1.0
        scale = int(60 * ease_out_quad(1.0 - beat))
        alpha = int(255 * (1.0 - beat))
        phase = int(self.t)

        if phase < 3:
            n     = str(3 - phase)
            col   = [C_NEON_RED, C_NEON_YELLOW, C_NEON_GREEN][2-phase]
            if scale > 8:
                ns = FontManager.get(scale).render(n, False, col)
                ns.set_alpha(alpha)
                surf.blit(ns, ns.get_rect(center=(self.sw//2, self.sh//2)))
        else:
            go_t = self.t - 3.0
            gs   = FontManager.get(min(50, int(50 * ease_out_quad(go_t*3))))
            if gs.size("GO!")[0] > 0:
                gs_s = gs.render("GO!", False, C_NEON_GREEN)
                ga   = int(255 * max(0, 1 - go_t))
                gs_s.set_alpha(ga)
                surf.blit(gs_s, gs_s.get_rect(center=(self.sw//2, self.sh//2)))


# ─────────────────────────────────────────────────────────────────────────────
#  GAME SESSION  (the actual sniper gameplay)
# ─────────────────────────────────────────────────────────────────────────────

class GameSession:
    """
    Core game session: manages rounds, targets, shooting, scoring.
    Integrates with scope overlay, particles, HUD, etc.
    """
    MAX_LIVES  = 3
    MAX_AMMO   = 5
    BASE_SCORE = 100

    def __init__(self, sw: int, sh: int, difficulty: str,
                 username: str, sound: SoundManager):
        self.sw, self.sh   = sw, sh
        self.difficulty    = difficulty
        self.username      = username
        self.sound         = sound

        # State
        self.score         = 0
        self.level         = 1
        self.lives         = self.MAX_LIVES
        self.ammo          = self.MAX_AMMO
        self.combo         = 0
        self.max_combo     = 0
        self.rounds        = 0
        self.shots_fired   = 0
        self.shots_hit     = 0
        self.bonus_hits    = 0
        self.active        = True
        self.paused        = False
        self.start_time    = time.perf_counter()

        # Current question data
        self._q_data: Optional[Dict]     = None
        self._answers: List[str]         = []
        self._correct_idx: int           = 0
        self._targets: List[AnswerTarget] = []
        self._pending_next: bool         = False
        self._next_t: float              = 0.0
        self._show_hint: bool            = False
        self._hint_used: bool            = False

        # Config from difficulty
        cfg              = DIFFICULTY_CONFIG[difficulty]
        self._timer_dur  = float(cfg["timer"])
        self._speed      = float(cfg["speed"])
        self._n_decoys   = int(cfg["decoys"])

        # Sub-systems
        self.bg          = PixelBackground(sw, sh)
        self.scope       = ScopeOverlay(sw, sh)
        self.particles   = ParticleSystem(600)
        self.shake       = ScreenShake()
        self.hud         = GameHUD(sw, HUD_H)
        self.floats      = FloatingTextManager()
        self.round_end   = RoundEndOverlay(sw, sh)
        self.level_up    = LevelUpOverlay(sw, sh)
        self.pause_menu  = PauseOverlay(sw, sh)

        # Timer
        self._timer      = CountdownTimer(self._timer_dur)

        # Motion engine (initialised after first question)
        self._motion: Optional[TargetMotionEngine] = None

        # Prefetcher
        self._prefetcher = QuestionPrefetcher(difficulty)
        self._prefetcher.start()

        # Background surface (game world behind scope)
        self._world_surf = pygame.Surface((sw, sh))

        # FPS display
        self._fps        = 0.0
        self._fps_t      = 0.0

        # Load first question
        self._load_next_question()

    # ── Question loading ────────────────────────────────────────────────────

    def _load_next_question(self) -> None:
        """Fetch next question (from prefetcher or fallback) and spawn targets."""
        q = self._prefetcher.get(timeout=6.0)
        self._q_data = q
        self._answers, self._correct_idx = build_answer_set(q)
        n = len(self._answers)

        # Spawn positions
        positions = generate_grid_positions(n, self.sw, self.sh - HUD_H, 70, HUD_H)
        positions = [(p[0], p[1]) for p in positions[:n]]

        self._targets = []
        for i, (ans, pos) in enumerate(zip(self._answers, positions)):
            is_bonus = (i == n-1 and random.random() < 0.15
                        and i != self._correct_idx)
            is_skull  = (i == n-1 and self.difficulty == "EXTREME"
                         and random.random() < 0.2
                         and not is_bonus and i != self._correct_idx)
            t = AnswerTarget(
                pos[0], pos[1]+HUD_H, ans,
                is_correct=(i == self._correct_idx),
                is_bonus=is_bonus, is_skull=is_skull)
            self._targets.append(t)

        # Motion engine
        self._motion = TargetMotionEngine(
            n, self.sw, self.sh - HUD_H,
            base_speed=self._speed * (1.0 + self.level * 0.06),
            target_radius=46)
        self._motion.randomise_positions()

        # Sync initial positions
        for i, tgt in enumerate(self._targets):
            self._motion.pos[i] = [float(tgt.x), float(tgt.y - HUD_H)]

        self._timer.start()
        self._hint_used = False
        self._show_hint = False
        self._pending_next = False

        # Maintain selected difficulty for all rounds
        self._prefetcher.prefetch(self.difficulty)

    # ── Event handling ──────────────────────────────────────────────────────

    def handle_events(self, events: List) -> Optional[str]:
        for event in events:
            if event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    self.paused = not self.paused
                elif event.key == K_h and not self._hint_used:
                    self._show_hint   = True
                    self._hint_used   = True
                    self.score        = max(0, self.score - 50)
                    self.floats.add_message("-50 (HINT USED)", self.sw//2,
                                           self.sh//2, C_NEON_ORANGE)
                elif event.key == K_p:
                    self.paused = not self.paused

            # Pause menu
            if self.paused:
                result = self.pause_menu.handle_events([event])
                if result == "RESUME":
                    self.paused = False
                elif result == "MENU":
                    return "MENU"
                elif result == "QUIT":
                    return "QUIT"
                continue

            # Shooting: left-click
            if event.type == MOUSEBUTTONDOWN and event.button == 1:
                if not self._pending_next and not self._timer.expired:
                    self._handle_shot(event.pos)

        return None

    def _handle_shot(self, mouse_pos: Tuple[int,int]) -> None:
        """Process a shot at mouse_pos."""
        self.shots_fired += 1
        self.ammo         = max(0, self.ammo - 1)
        self.sound.play("shoot")

        # Muzzle flash at scope center
        sc_cx, sc_cy = self.scope.get_center()
        self.particles.emit_muzzle_flash(sc_cx, sc_cy)

        # Check hit on any target
        hit_any = False
        for i, tgt in enumerate(self._targets):
            if not tgt.alive or tgt.hit:
                continue
            tx, ty = int(tgt.x), int(tgt.y)
            if point_in_circle(mouse_pos[0], mouse_pos[1], tx, ty, tgt.radius):
                hit_any = True
                tgt.hit = True
                tgt.alive = False

                if tgt.is_correct:
                    self._on_correct_hit(i, tx, ty)
                elif tgt.is_bonus:
                    self._on_bonus_hit(tx, ty)
                elif tgt.is_skull:
                    self._on_skull_hit(tx, ty)
                else:
                    self._on_wrong_hit(tx, ty)
                break

        if not hit_any:
            # Miss
            self.sound.play("shoot")
            self.combo = 0
            self.shake.trigger(3.0, 0.15)
            # Check ammo out
            if self.ammo <= 0:
                self._timeout_round()

    def _on_correct_hit(self, idx: int, tx: int, ty: int) -> None:
        self.shots_hit += 1
        self.combo     += 1
        self.max_combo  = max(self.max_combo, self.combo)
        pts = calculate_round_score(
            self.BASE_SCORE, self._timer.remaining,
            self._timer_dur, self.combo, self.difficulty)
        self.score += pts
        self.rounds += 1
        self.sound.play("hit_correct")
        self.particles.emit_correct_hit(tx, ty)
        self.shake.trigger(5.0, 0.2)
        self.floats.add_score(pts, tx, ty - 60)
        if self.combo > 1:
            self.floats.add_combo(self.combo, tx, ty - 100)
            self.sound.play("combo")

        # Level up check
        old_level = self.level
        self.level = get_level_from_score(self.score)
        if self.level > old_level:
            badge = get_badge(self.score)
            self.level_up.trigger(self.level, badge)
            self.sound.play("level_up")
            self._speed = DIFFICULTY_CONFIG[self.difficulty]["speed"] * \
                          (1.0 + self.level * 0.08)

        self.round_end.trigger(True, "CORRECT!", f"+{pts} PTS")
        self._schedule_next()

    def _on_bonus_hit(self, tx: int, ty: int) -> None:
        self.bonus_hits += 1
        pts = 200
        self.score += pts
        self.sound.play("bonus")
        self.particles.emit(tx, ty, C_TARGET_GOLD, count=30,
                            speed_range=(3,8), life_range=(0.5,1.2))
        self.floats.add_score(pts, tx, ty-60)
        self.floats.add_message("BONUS!", tx, ty-90, C_NEON_YELLOW)

    def _on_skull_hit(self, tx: int, ty: int) -> None:
        self.lives = max(0, self.lives - 1)
        self._timer._duration = max(3.0, self._timer_dur * 0.5)
        self.particles.emit_wrong_hit(tx, ty)
        self.shake.trigger(10.0, 0.4)
        self.sound.play("hit_wrong")
        self.floats.add_message("FREEZE!", tx, ty-60, C_TARGET_SKULL)
        self.combo = 0
        if self.lives <= 0:
            self.active = False

    def _on_wrong_hit(self, tx: int, ty: int) -> None:
        self.lives = max(0, self.lives - 1)
        self.combo = 0
        self.particles.emit_wrong_hit(tx, ty)
        self.shake.trigger(8.0, 0.3)
        self.sound.play("hit_wrong")
        pts_lost = -50
        self.score = max(0, self.score + pts_lost)
        self.floats.add_score(pts_lost, tx, ty-60)
        self.floats.add_message("WRONG!", tx, ty-90, C_NEON_RED)
        self.round_end.trigger(False, "WRONG ANSWER!", f"-50 PTS  ♥ -{1}")
        if self.lives <= 0:
            self.active = False
        else:
            self._schedule_next()

    def _timeout_round(self) -> None:
        """Time ran out or ammo depleted without hitting correct answer."""
        self.lives = max(0, self.lives - 1)
        self.combo = 0
        self.sound.play("hit_wrong")
        self.shake.trigger(6.0, 0.25)
        self.floats.add_message("TIME'S UP!", self.sw//2, self.sh//2, C_NEON_RED)
        self.round_end.trigger(False, "TIME'S UP!", "")
        if self.lives <= 0:
            self.active = False
        else:
            self._schedule_next()

    def _schedule_next(self, delay: float = 0.8) -> None:
        self._pending_next = True
        self._next_t       = delay

    # ── Update ──────────────────────────────────────────────────────────────

    def update(self, dt: float) -> bool:
        """Returns False when game session ends (game over)."""
        if not self.active:
            return False

        if self.paused:
            self.pause_menu.update(dt)
            return True

        self._fps_t   += dt
        self.bg.update()
        self.scope.update(dt, moving=False)
        self.particles.update(dt)
        shake_off = self.shake.update(dt)
        self.floats.update(dt)
        self.round_end.update(dt)
        self.level_up.update(dt)

        # Update targets
        if self._motion:
            new_pos = self._motion.update(dt)
            for i, tgt in enumerate(self._targets):
                if i < len(new_pos):
                    tgt.x = float(new_pos[i][0])
                    tgt.y = float(new_pos[i][1]) + HUD_H

        for tgt in self._targets:
            tgt.update(dt)

        # Timer
        if not self._pending_next:
            if self._timer.expired:
                self._timeout_round()

        # Next round scheduling
        if self._pending_next:
            self._next_t -= dt
            if self._next_t <= 0:
                self.ammo          = self.MAX_AMMO
                self._load_next_question()

        # Speed tick for countdown warning
        if self._timer.remaining < 5 and not self._timer.expired:
            if int(self._fps_t * 2) != int((self._fps_t - dt) * 2):
                self.sound.play("countdown")

        return True

    # ── Draw ────────────────────────────────────────────────────────────────

    def draw(self, surf: pygame.Surface, show_fps: bool = True) -> None:
        shake_off = (0, 0)
        if self.shake.is_active:
            shake_off = (random.randint(-4,4), random.randint(-4,4))

        # ── World (behind scope) ─────────────────────────────────────────
        ws = self._world_surf
        self.bg.draw(ws, time.perf_counter())

        # Draw targets on world surface
        t_font = FontManager.get(11)
        t2     = time.perf_counter()
        for tgt in self._targets:
            tgt.draw(ws, t_font, t2,
                     show_hint=(self._show_hint and tgt.is_correct))

        # Apply world to screen with shake
        surf.blit(ws, shake_off)

        # ── Scope POV overlay ──────────────────────────────────────────────
        self.scope.draw(surf, t2)

        # ── Particles (on top of scope) ────────────────────────────────────
        self.particles.draw(surf)

        # ── Floating text ─────────────────────────────────────────────────
        self.floats.draw(surf)

        # ── HUD ───────────────────────────────────────────────────────────
        self.hud.draw(
            surf,
            question    = self._q_data.get("question", "?") if self._q_data else "Loading...",
            score       = self.score,
            level       = self.level,
            lives       = self.lives,
            max_lives   = self.MAX_LIVES,
            ammo        = self.ammo,
            max_ammo    = self.MAX_AMMO,
            timer_frac  = self._timer.fraction,
            timer_str   = self._timer.format(),
            combo       = self.combo,
            difficulty  = self.difficulty,
            t           = t2,
        )

        # ── Round end overlay ─────────────────────────────────────────────
        self.round_end.draw(surf)

        # ── Level up overlay ──────────────────────────────────────────────
        self.level_up.draw(surf)

        # ── Pause menu ────────────────────────────────────────────────────
        if self.paused:
            self.pause_menu.draw(surf)

        # ── FPS counter ───────────────────────────────────────────────────
        if show_fps:
            fps_s = FontManager.get(7).render(f"FPS:{int(self._fps)}", False, C_GRAY)
            surf.blit(fps_s, (self.sw - 70, self.sh - 18))

        # ── H hint ────────────────────────────────────────────────────────
        if not self._hint_used:
            hs = FontManager.get(7).render("H=HINT(-50pts)", False, C_GRAY)
            surf.blit(hs, (10, self.sh - 18))

    def update_fps(self, fps: float) -> None:
        self._fps = fps

    # ── Session summary ─────────────────────────────────────────────────────

    def build_session_data(self) -> Dict:
        duration = time.perf_counter() - self.start_time
        accuracy = calculate_accuracy(self.shots_fired, self.shots_hit)
        return {
            "session_id":    generate_session_id(),
            "username":      self.username,
            "timestamp":     get_timestamp(),
            "difficulty":    self.difficulty,
            "score":         self.score,
            "level_reached": self.level,
            "rounds_played": self.rounds,
            "shots_fired":   self.shots_fired,
            "shots_hit":     self.shots_hit,
            "accuracy_pct":  accuracy,
            "max_combo":     self.max_combo,
            "bonus_hits":    self.bonus_hits,
            "duration_secs": round(duration, 1),
        }


# ─────────────────────────────────────────────────────────────────────────────
#  MAIN GAME  (state machine orchestrator)
# ─────────────────────────────────────────────────────────────────────────────

class MathSniperGame:
    """
    Top-level game orchestrator.
    Manages the state machine, pygame window, clock, transitions.
    """
    def __init__(self):
        pygame.init()
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        pygame.mouse.set_visible(False)   # Hide OS cursor (POV mode)

        # Init filesystem
        init_filesystem()
        self.settings    = load_settings()
        self.settings["fullscreen"] = True

        # Display is always fullscreen
        window_flags = pygame.FULLSCREEN | pygame.SCALED | pygame.NOFRAME
        self.screen = pygame.display.set_mode((SW, SH), window_flags)
        pygame.display.set_caption(TITLE)

        # Try to set window icon
        icon_path = os.path.join(IMAGES_DIR, "icon.png")
        if os.path.exists(icon_path):
            pygame.display.set_icon(pygame.image.load(icon_path))

        self.clock       = pygame.time.Clock()
        self.running     = True
        self.state       = STATE_BOOT
        self.prev_state  = None

        # User context
        self._user_data: Optional[Dict] = None
        self._username   = ""

        # Difficulty selection
        self._selected_diff = "EASY"

        # Sound
        sfx_vol   = float(self.settings.get("sfx_volume", 0.8))
        music_vol = float(self.settings.get("music_volume", 0.5))
        self.sound = SoundManager(sfx_volume=sfx_vol, music_volume=music_vol)
        self.sound.play_music("main_bg.wav", loop=True)

        # Screen instances (created lazily or on demand)
        self._boot:       Optional[BootScreen]       = BootScreen(SW, SH)
        self._login:      Optional[LoginScreen]      = None
        self._menu:       Optional[MainMenu]         = None
        self._diff_sel:   Optional[DifficultyScreen] = None
        self._countdown:  Optional[CountdownOverlay] = None
        self._game:       Optional[GameSession]      = None
        self._leaderboard:Optional[LeaderboardScreen]= None
        self._profile:    Optional[ProfileScreen]    = None
        self._settings:   Optional[SettingsScreen]   = None
        self._credits:    Optional[CreditsScreen]    = None
        self._gameover:   Optional[GameOverScreen]   = None

        # FPS tracking
        self._fps_buf: List[float] = []

        LOGGER.info("MathSniperGame initialised")

    # ── State transitions ───────────────────────────────────────────────────

    def _goto(self, new_state: str) -> None:
        LOGGER.info(f"State: {self.state} → {new_state}")
        self.prev_state = self.state
        self.state      = new_state

        if new_state == STATE_PLAYING:
            self.sound.play_music("game_bg.wav", loop=True)
        else:
            self.sound.play_music("main_bg.wav", loop=True)

        if new_state == STATE_LOGIN:
            self._login = LoginScreen(SW, SH)

        elif new_state == STATE_MENU:
            self._menu = MainMenu(SW, SH, self._username)

        elif new_state == STATE_DIFF_SELECT:
            self._diff_sel = DifficultyScreen(SW, SH)

        elif new_state == STATE_COUNTDOWN:
            self._countdown = CountdownOverlay(SW, SH)
            if not self._game:
                self._game = GameSession(SW, SH, self._selected_diff,
                                         self._username, self.sound)
            self._countdown.reset()

        elif new_state == STATE_PLAYING:
            if not self._game:
                self._game = GameSession(SW, SH, self._selected_diff,
                                         self._username, self.sound)

        elif new_state == STATE_GAME_OVER:
            if self._game:
                sess_data = self._game.build_session_data()
                save_session(sess_data)
                update_user_stats(self._username, sess_data)
                rebuild_leaderboard()

                # Check high score
                profile   = get_user_profile(self._username)
                old_best  = int(profile.get("high_score", 0)) if profile else 0

                stats = {
                    "score":       sess_data["score"],
                    "level":       sess_data["level_reached"],
                    "rounds":      sess_data["rounds_played"],
                    "shots_fired": sess_data["shots_fired"],
                    "shots_hit":   sess_data["shots_hit"],
                    "accuracy":    sess_data["accuracy_pct"],
                    "max_combo":   sess_data["max_combo"],
                    "duration":    sess_data["duration_secs"],
                    "is_high_score": sess_data["score"] >= old_best,
                }
                self._gameover = GameOverScreen(SW, SH)
                self._gameover.set_stats(stats)
                self.sound.play("game_over")

        elif new_state == STATE_LEADERBOARD:
            self._leaderboard = LeaderboardScreen(SW, SH, self._username)

        elif new_state == STATE_PROFILE:
            self._profile = ProfileScreen(SW, SH, self._username)

        elif new_state == STATE_SETTINGS:
            self._settings = SettingsScreen(SW, SH)

        elif new_state == STATE_CREDITS:
            self._credits = CreditsScreen(SW, SH)

    # ── Main loop ───────────────────────────────────────────────────────────

    def run(self) -> None:
        while self.running:
            dt   = self.clock.tick(FPS_TARGET) / 1000.0
            dt   = min(dt, 0.05)   # cap at 50ms to avoid spiral-of-death

            # FPS tracking
            self._fps_buf.append(1.0 / max(dt, 0.001))
            if len(self._fps_buf) > 30:
                self._fps_buf.pop(0)
            fps = sum(self._fps_buf) / len(self._fps_buf)
            if self._game:
                self._game.update_fps(fps)

            events = pygame.event.get()
            for event in events:
                if event.type == QUIT:
                    self.running = False

            # ── Dispatch to current state ──────────────────────────────────
            try:
                self._dispatch(events, dt)
            except Exception as ex:
                LOGGER.error(f"State dispatch error: {ex}\n{traceback.format_exc()}")

            draw_app_logo(self.screen)
            pygame.display.flip()

        pygame.quit()
        LOGGER.info("Game exited cleanly")

    def _dispatch(self, events: List, dt: float) -> None:
        surf = self.screen

        # ── BOOT ──────────────────────────────────────────────────────────
        if self.state == STATE_BOOT:
            pygame.mouse.set_visible(False)   # Hide cursor during boot
            for ev in events:
                if ev.type in (KEYDOWN, MOUSEBUTTONDOWN):
                    if self._boot.phase >= 1:
                        self._goto(STATE_LOGIN)
                        return
            done = self._boot.update(dt)
            self._boot.draw(surf)
            if done:
                self._goto(STATE_LOGIN)

        # ── LOGIN ─────────────────────────────────────────────────────────
        elif self.state == STATE_LOGIN:
            pygame.mouse.set_visible(True)   # Show cursor on login page
            if not self._login:
                self._login = LoginScreen(SW, SH)
            self._login.update(dt)
            result = self._login.handle_events(events)
            self._login.draw(surf)
            if result:
                pygame.mouse.set_visible(False)   # Hide cursor when leaving login
                self._user_data = result
                self._username  = str(result.get("username","PLAYER")).upper()
                self.sound.play("login")
                self._goto(STATE_MENU)

        # ── MENU ──────────────────────────────────────────────────────────
        elif self.state == STATE_MENU:
            if not self._menu:
                self._menu = MainMenu(SW, SH, self._username)
            self._menu.update(dt)
            result = self._menu.handle_events(events)
            self._menu.draw(surf)
            if result:
                if result == STATE_QUIT:
                    self.running = False
                else:
                    self._game = None
                    self._goto(result)

        # ── DIFFICULTY SELECT ─────────────────────────────────────────────
        elif self.state == STATE_DIFF_SELECT:
            if not self._diff_sel:
                self._diff_sel = DifficultyScreen(SW, SH)
            self._diff_sel.update(dt)
            result = self._diff_sel.handle_events(events)
            self._diff_sel.draw(surf)
            if result:
                if result == "BACK":
                    self._goto(STATE_MENU)
                else:
                    self._selected_diff = result
                    self._game          = None
                    self._goto(STATE_COUNTDOWN)

        # ── COUNTDOWN ─────────────────────────────────────────────────────
        elif self.state == STATE_COUNTDOWN:
            # Draw game world behind countdown
            if not self._game:
                self._game = GameSession(SW, SH, self._selected_diff,
                                          self._username, self.sound)
            self._game.bg.update()
            self._game.bg.draw(surf, time.perf_counter())
            self._game.scope.draw(surf, time.perf_counter())
            if not self._countdown:
                self._countdown = CountdownOverlay(SW, SH)
            self._countdown.update(dt)
            self._countdown.draw(surf)
            if self._countdown.done:
                self._goto(STATE_PLAYING)

        # ── PLAYING ───────────────────────────────────────────────────────
        elif self.state == STATE_PLAYING:
            if not self._game:
                self._goto(STATE_DIFF_SELECT)
                return
            result = self._game.handle_events(events)
            alive  = self._game.update(dt)
            self._game.draw(surf,
                            show_fps=bool(self.settings.get("show_fps", True)))
            if result == "MENU":
                self._game = None
                self._goto(STATE_MENU)
            elif result == "QUIT":
                self.running = False
            elif not alive:
                self._goto(STATE_GAME_OVER)

        # ── GAME OVER ─────────────────────────────────────────────────────
        elif self.state == STATE_GAME_OVER:
            if not self._gameover:
                self._goto(STATE_MENU)
                return
            self._gameover.update(dt)
            self._gameover.draw(surf)
            result = self._gameover.handle_events(events)
            if result == "RETRY":
                self._game = None
                self._goto(STATE_COUNTDOWN)
            elif result == "MENU":
                self._game = None
                self._goto(STATE_MENU)
            elif result == "LEADERBOARD":
                self._goto(STATE_LEADERBOARD)
            elif result == "QUIT":
                self.running = False

        # ── LEADERBOARD ───────────────────────────────────────────────────
        elif self.state == STATE_LEADERBOARD:
            if not self._leaderboard:
                self._leaderboard = LeaderboardScreen(SW, SH, self._username)
            self._leaderboard.update(dt)
            result = self._leaderboard.handle_events(events)
            self._leaderboard.draw(surf)
            if result == "BACK":
                prev = self.prev_state or STATE_MENU
                if prev == STATE_GAME_OVER:
                    self._goto(STATE_MENU)
                else:
                    self._goto(STATE_MENU)

        # ── PROFILE ───────────────────────────────────────────────────────
        elif self.state == STATE_PROFILE:
            if not self._profile:
                self._profile = ProfileScreen(SW, SH, self._username)
            self._profile.update(dt)
            result = self._profile.handle_events(events)
            self._profile.draw(surf)
            if result == "BACK":
                self._goto(STATE_MENU)

        # ── SETTINGS ──────────────────────────────────────────────────────
        elif self.state == STATE_SETTINGS:
            if not self._settings:
                self._settings = SettingsScreen(SW, SH)
            self._settings.update(dt)
            result = self._settings.handle_events(events)
            self._settings.draw(surf)
            if result == "BACK":
                # Reload settings
                self.settings = load_settings()
                sfx_vol   = float(self.settings.get("sfx_volume", 0.8))
                music_vol = float(self.settings.get("music_volume", 0.5))
                self.sound.set_volume(sfx_vol)
                self.sound.set_music_volume(music_vol)
                self._goto(STATE_MENU)

        # ── CREDITS ───────────────────────────────────────────────────────
        elif self.state == STATE_CREDITS:
            if not self._credits:
                self._credits = CreditsScreen(SW, SH)
            self._credits.update(dt)
            result = self._credits.handle_events(events)
            self._credits.draw(surf)
            if result == "BACK":
                self._goto(STATE_MENU)

        # ── QUIT (fallthrough) ─────────────────────────────────────────────
        elif self.state == STATE_QUIT:
            self.running = False

        # ── Draw crosshair overlay on top of everything ────────────────────
        mx, my = pygame.mouse.get_pos()
        cs = str(self.settings.get("crosshair_style", "CLASSIC"))
        # Only draw custom crosshair outside of scope (HUD buttons etc.)
        if self.state not in (STATE_BOOT, STATE_LOGIN, STATE_SIGNUP):
            draw_crosshair(surf, mx, my, color=C_NEON_GREEN, style=cs,
                           size=18, gap=6, thickness=2)


# ─────────────────────────────────────────────────────────────────────────────
#  DATA FILE SEEDING UTILITY  (called once on first run)
# ─────────────────────────────────────────────────────────────────────────────

def seed_data_files() -> None:
    """
    Ensure all CSV and JSON data files exist with correct headers.
    Safe to call on every launch — skips if already present.
    init_filesystem() from utils handles this, but we also
    write the blank CSV stubs here for completeness.
    """
    init_filesystem()

    import csv as _csv

    # users.csv
    if os.path.exists(USERS_CSV):
        with open(USERS_CSV, newline="") as f:
            if f.read(10):   # non-empty
                pass
    # sessions.csv, leaderboard.csv, questions_cache.csv
    # are all handled by init_filesystem()

    # settings.json: ensure groq_api_key is writable
    s = load_settings()
    if "groq_api_key" not in s:
        s["groq_api_key"] = ""
        save_settings(s)

    LOGGER.info("seed_data_files complete")


# ─────────────────────────────────────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    """
    Application entry point.
    1. Seed all data files
    2. Launch the game
    """
    print("=" * 60)
    print("  ◉ MATH SNIPER  —  v2.0 POV Edition")
    print("  DEVSHAALA-SANTHOSH Project")
    print("=" * 60)

    try:
        seed_data_files()
    except Exception as e:
        print(f"[WARN] seed_data_files: {e}")

    game = MathSniperGame()
    try:
        game.run()
    except KeyboardInterrupt:
        print("\n[INFO] Interrupted by user.")
    except Exception as e:
        LOGGER.error(f"Fatal error: {e}\n{traceback.format_exc()}")
        print(f"[FATAL] {e}")
    finally:
        try:
            pygame.quit()
        except Exception:
            pass
    print("[INFO] Thanks for playing MATH SNIPER!")


if __name__ == "__main__":
    main()
