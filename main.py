"""
Air Stair Height Matcher
========================
A Pygame desktop application that lets you align a mobile passenger
boarding stair truck platform with an aircraft door sill height.

Controls
--------
  Height Slider      – drag the vertical slider to set platform height
  Angle Slider       – drag the horizontal slider to set extension angle
  Reset Stairs       – return sliders to default positions
  Fine-Tune Height   – nudge platform height ±1 px with arrow keys while
                       this button is active (toggles on/off)
  Verify Alignment   – show a detailed alignment report overlay
"""

import math
import sys
import pygame

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

WINDOW_W, WINDOW_H = 1100, 700
FPS = 60
TITLE = "Air Stair Height Matcher"

# Colours
C_BG          = (18,  22,  36)
C_PANEL       = (26,  31,  50)
C_BORDER      = (50,  60,  90)
C_ACCENT      = (60, 140, 240)
C_ACCENT2     = (100, 210, 180)
C_WHITE       = (230, 235, 245)
C_MUTED       = (120, 130, 155)
C_SKY_TOP     = (20,  40,  80)
C_SKY_BOT     = (40,  70, 130)
C_GROUND      = (55,  65,  45)
C_GROUND_LINE = (75,  90,  60)
C_FUSE_BODY   = (195, 205, 220)
C_FUSE_SHADE  = (150, 162, 180)
C_FUSE_WIN    = (90, 160, 220)
C_DOOR_SILL   = (255, 210,  50)
C_DOOR_SILL_G = (80, 220, 100)  # matched
C_STAIR_BODY  = (160, 130,  80)
C_STAIR_STEP  = (200, 170, 100)
C_STAIR_WHEEL = (60,  60,  60)
C_STAIR_TOP   = (220, 190, 120)
C_MATCH_OK    = (60, 220,  90)
C_MATCH_WARN  = (255, 200,  50)
C_MATCH_BAD   = (220,  60,  60)
C_BTN_IDLE    = (38,  48,  80)
C_BTN_HOV     = (50,  65, 110)
C_BTN_ACT     = (60, 120, 200)
C_BTN_TEXT    = (220, 228, 245)
C_SLIDER_RAIL = (40,  50,  75)
C_SLIDER_KNOB = (80, 150, 255)
C_SLIDER_KNOB_H=(120, 185, 255)

# Layout: left panel (canvas) + right panel (controls)
CANVAS_W   = 740
CANVAS_H   = WINDOW_H
CTRL_X     = CANVAS_W
CTRL_W     = WINDOW_W - CANVAS_W

# Aircraft geometry (in canvas space)
FUSE_Y_CEN  = 230          # vertical centre of fuselage
FUSE_RADIUS = 85           # cross-section half-height
FUSE_X0     = 80           # nose tip x
FUSE_X1     = 660          # tail cutoff x
FUSE_BODY_Y1 = FUSE_Y_CEN - FUSE_RADIUS
FUSE_BODY_Y2 = FUSE_Y_CEN + FUSE_RADIUS

DOOR_X      = 280          # door centre x
DOOR_W      = 48
DOOR_H      = 76
DOOR_SILL_NOMINAL = FUSE_Y_CEN + FUSE_RADIUS - 6   # bottom of door frame

# Ground
GROUND_Y    = 560

# Stair truck base (wheel axle level)
TRUCK_BASE_X = 390         # horizontal centre of stair truck
TRUCK_W      = 110
TRUCK_BODY_H = 40
TRUCK_BODY_Y = GROUND_Y - TRUCK_BODY_H   # top of truck chassis

# Slider geometry (in control panel)
VSLIDER_X   = CTRL_X + 55
VSLIDER_Y1  = 100
VSLIDER_Y2  = 450
VSLIDER_LEN = VSLIDER_Y2 - VSLIDER_Y1
VSLIDER_W   = 10

HSLIDER_X1  = CTRL_X + 20
HSLIDER_X2  = CTRL_X + CTRL_W - 20
HSLIDER_Y   = 520
HSLIDER_H   = 10

# Platform height range: pixels above TRUCK_BODY_Y
PLAT_H_MIN  = 20
# Maximum height: platform can reach the door sill and a bit above
PLAT_H_MAX  = TRUCK_BODY_Y - DOOR_SILL_NOMINAL + 60   # headroom above sill
PLAT_H_MAX  = max(PLAT_H_MAX, 200)                    # ensure sensible range

# Default height: platform top-step (plat_top_y - 10) == DOOR_SILL_NOMINAL
#   actual_top_y = TRUCK_BODY_Y - plat_height - 10  → solve for plat_height:
PLAT_H_DEFAULT = TRUCK_BODY_Y - DOOR_SILL_NOMINAL - 10

# Extension angle range
ANGLE_MIN   =  0.0   # degrees – fully retracted (vertical)
ANGLE_MAX   = 55.0   # degrees – fully extended

MATCH_TOL   = 6      # pixels – within this counts as "matched"

# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def lerp(a, b, t):
    return a + (b - a) * t

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

def draw_rounded_rect(surf, color, rect, radius=8, width=0):
    pygame.draw.rect(surf, color, rect, width, border_radius=radius)

def draw_gradient_rect(surf, c1, c2, rect):
    """Vertical gradient from c1 (top) to c2 (bottom)."""
    x, y, w, h = rect
    for i in range(h):
        t = i / max(h - 1, 1)
        col = tuple(int(lerp(c1[k], c2[k], t)) for k in range(3))
        pygame.draw.line(surf, col, (x, y + i), (x + w - 1, y + i))

# ---------------------------------------------------------------------------
# UI Widgets
# ---------------------------------------------------------------------------

class Button:
    def __init__(self, rect, label, toggle=False):
        self.rect   = pygame.Rect(rect)
        self.label  = label
        self.toggle = toggle
        self.active = False   # toggled state (for toggle buttons)
        self.hovered= False

    def handle_event(self, event):
        fired = False
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                if self.toggle:
                    self.active = not self.active
                fired = True
        return fired and self.rect.collidepoint(
            pygame.mouse.get_pos())

    def draw(self, surf, font):
        col = C_BTN_ACT if self.active else (C_BTN_HOV if self.hovered else C_BTN_IDLE)
        draw_rounded_rect(surf, col, self.rect, 7)
        draw_rounded_rect(surf, C_BORDER, self.rect, 7, width=1)
        txt = font.render(self.label, True, C_BTN_TEXT)
        surf.blit(txt, txt.get_rect(center=self.rect.center))


class Slider:
    """Generic slider – vertical or horizontal."""
    def __init__(self, x1, y1, x2, y2, val_min, val_max, initial, label,
                 vertical=True):
        self.x1, self.y1 = x1, y1
        self.x2, self.y2 = x2, y2
        self.val_min = val_min
        self.val_max = val_max
        self.value   = initial
        self.label   = label
        self.vertical= vertical
        self.dragging= False
        self.knob_r  = 10

    @property
    def _t(self):
        return (self.value - self.val_min) / (self.val_max - self.val_min)

    @property
    def knob_pos(self):
        if self.vertical:
            y = int(lerp(self.y2, self.y1, self._t))   # low val = bottom
            return (self.x1, y)
        else:
            x = int(lerp(self.x1, self.x2, self._t))
            return (x, self.y1)

    def _pos_to_val(self, pos):
        if self.vertical:
            t = 1.0 - (pos[1] - self.y1) / (self.y2 - self.y1)
        else:
            t = (pos[0] - self.x1) / (self.x2 - self.x1)
        t = clamp(t, 0.0, 1.0)
        return lerp(self.val_min, self.val_max, t)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            kx, ky = self.knob_pos
            dx = event.pos[0] - kx
            dy = event.pos[1] - ky
            if math.hypot(dx, dy) < self.knob_r + 6:
                self.dragging = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self.value = self._pos_to_val(event.pos)

    def nudge(self, delta):
        self.value = clamp(self.value + delta, self.val_min, self.val_max)

    def reset(self, value):
        self.value   = value
        self.dragging= False

    def draw(self, surf, font_sm):
        # Rail
        if self.vertical:
            pygame.draw.line(surf, C_SLIDER_RAIL,
                             (self.x1, self.y1), (self.x1, self.y2), 4)
            # Fill
            kx, ky = self.knob_pos
            pygame.draw.line(surf, C_ACCENT,
                             (self.x1, ky), (self.x1, self.y2), 4)
        else:
            pygame.draw.line(surf, C_SLIDER_RAIL,
                             (self.x1, self.y1), (self.x2, self.y1), 4)
            kx, ky = self.knob_pos
            pygame.draw.line(surf, C_ACCENT,
                             (self.x1, self.y1), (kx, self.y1), 4)

        # Knob
        kx, ky = self.knob_pos
        col = C_SLIDER_KNOB_H if self.dragging else C_SLIDER_KNOB
        pygame.draw.circle(surf, col, (kx, ky), self.knob_r)
        pygame.draw.circle(surf, C_WHITE, (kx, ky), self.knob_r, 2)

        # Label + value
        lbl = font_sm.render(self.label, True, C_MUTED)
        if self.vertical:
            surf.blit(lbl, (self.x1 - lbl.get_width() // 2, self.y1 - 22))
            val_txt = font_sm.render(f"{self.value:.1f}", True, C_WHITE)
            surf.blit(val_txt, (self.x1 - val_txt.get_width() // 2, self.y2 + 8))
        else:
            surf.blit(lbl, (self.x1, self.y1 - 20))
            val_txt = font_sm.render(f"{self.value:.1f}°", True, C_WHITE)
            surf.blit(val_txt, (self.x2 - val_txt.get_width(), self.y1 - 20))


# ---------------------------------------------------------------------------
# Drawing – Aircraft
# ---------------------------------------------------------------------------

def draw_sky(surf, rect):
    draw_gradient_rect(surf, C_SKY_TOP, C_SKY_BOT, rect)

def draw_ground(surf, y):
    pygame.draw.rect(surf, C_GROUND, (0, y, CANVAS_W, CANVAS_H - y))
    for xi in range(0, CANVAS_W, 22):
        pygame.draw.line(surf, C_GROUND_LINE, (xi, y), (xi + 14, y + 8), 1)

def draw_fuselage(surf, door_matched):
    # Main tube body (ellipse approximated with scaled circle)
    body_rect = pygame.Rect(FUSE_X0 + 60, FUSE_BODY_Y1,
                            FUSE_X1 - FUSE_X0 - 60, FUSE_RADIUS * 2)
    pygame.draw.ellipse(surf, C_FUSE_SHADE, body_rect)
    # Lighter top highlight
    hi_rect = pygame.Rect(body_rect.x, body_rect.y, body_rect.w, body_rect.h // 2)
    pygame.draw.ellipse(surf, C_FUSE_BODY, hi_rect)

    # Nose cone
    nose_pts = [
        (FUSE_X0,       FUSE_Y_CEN),
        (FUSE_X0 + 60,  FUSE_BODY_Y1),
        (FUSE_X0 + 60,  FUSE_BODY_Y2),
    ]
    pygame.draw.polygon(surf, C_FUSE_BODY, nose_pts)

    # Tail cone
    tail_pts = [
        (FUSE_X1,       FUSE_Y_CEN + 20),
        (FUSE_X1 - 50,  FUSE_BODY_Y1),
        (FUSE_X1 - 50,  FUSE_BODY_Y2),
    ]
    pygame.draw.polygon(surf, C_FUSE_SHADE, tail_pts)

    # Windows
    for wx in range(FUSE_X0 + 90, FUSE_X1 - 60, 42):
        wr = pygame.Rect(wx, FUSE_Y_CEN - 20, 20, 14)
        pygame.draw.rect(surf, C_FUSE_WIN, wr, border_radius=4)
        pygame.draw.rect(surf, (60, 120, 180), wr, 1, border_radius=4)

    # Wing (simple trapezoid below fuselage)
    wing_pts = [
        (340, FUSE_BODY_Y2 - 10),
        (560, FUSE_BODY_Y2 - 10),
        (610, FUSE_BODY_Y2 + 50),
        (290, FUSE_BODY_Y2 + 50),
    ]
    pygame.draw.polygon(surf, C_FUSE_SHADE, wing_pts)
    pygame.draw.polygon(surf, C_FUSE_BODY, wing_pts, 2)

    # Door frame
    door_rect = pygame.Rect(DOOR_X - DOOR_W // 2,
                            DOOR_SILL_NOMINAL - DOOR_H,
                            DOOR_W, DOOR_H)
    pygame.draw.rect(surf, (80, 90, 110), door_rect, border_radius=3)
    pygame.draw.rect(surf, C_FUSE_BODY, door_rect, 2, border_radius=3)

    # Sill highlight
    sill_col = C_DOOR_SILL_G if door_matched else C_DOOR_SILL
    pygame.draw.line(surf, sill_col,
                     (DOOR_X - DOOR_W // 2, DOOR_SILL_NOMINAL),
                     (DOOR_X + DOOR_W // 2, DOOR_SILL_NOMINAL), 4)

    # "DOOR" label
    return door_rect


def draw_stair_truck(surf, plat_height, angle_deg, font_sm):
    """
    plat_height : pixels from TRUCK_BODY_Y (top of chassis) upward
    angle_deg   : inclination of the stair ramp (0 = vertical stairs)
    """
    angle_rad = math.radians(angle_deg)

    # Wheel axle
    wheel_y   = GROUND_Y
    wheel_r   = 18
    left_wx   = TRUCK_BASE_X - TRUCK_W // 2 + wheel_r + 4
    right_wx  = TRUCK_BASE_X + TRUCK_W // 2 - wheel_r - 4
    for wx in (left_wx, right_wx):
        pygame.draw.circle(surf, C_STAIR_WHEEL, (wx, wheel_y), wheel_r)
        pygame.draw.circle(surf, C_MUTED,       (wx, wheel_y), wheel_r, 2)
        pygame.draw.circle(surf, C_MUTED,       (wx, wheel_y), 5)

    # Chassis body
    chassis_rect = pygame.Rect(
        TRUCK_BASE_X - TRUCK_W // 2,
        TRUCK_BODY_Y,
        TRUCK_W,
        TRUCK_BODY_H,
    )
    draw_rounded_rect(surf, C_STAIR_BODY, chassis_rect, 4)
    draw_rounded_rect(surf, C_STAIR_STEP, chassis_rect, 4, 2)

    # ---------- Stair structure ----------
    # Platform top-step Y
    plat_top_y  = TRUCK_BODY_Y - plat_height

    # The ramp base is at the rear of the chassis top centre.
    ramp_base_x = TRUCK_BASE_X
    ramp_base_y = TRUCK_BODY_Y

    # Ramp length to just reach the platform height
    if abs(math.cos(angle_rad)) > 0.01:
        ramp_len = plat_height / math.cos(angle_rad)
    else:
        ramp_len = plat_height

    ramp_len = clamp(ramp_len, plat_height, plat_height * 3)

    # Ramp top point
    ramp_top_x  = ramp_base_x - math.sin(angle_rad) * ramp_len
    ramp_top_y  = ramp_base_y - math.cos(angle_rad) * ramp_len

    # Draw the ramp rails (two parallel lines)
    rail_w = 6
    dx = math.cos(angle_rad) * rail_w * 0.5
    dy = math.sin(angle_rad) * rail_w * 0.5

    left_base  = (int(ramp_base_x - dx), int(ramp_base_y - dy))
    left_top   = (int(ramp_top_x  - dx), int(ramp_top_y  - dy))
    right_base = (int(ramp_base_x + dx), int(ramp_base_y + dy))
    right_top  = (int(ramp_top_x  + dx), int(ramp_top_y  + dy))

    pygame.draw.line(surf, C_STAIR_BODY, left_base,  left_top,  5)
    pygame.draw.line(surf, C_STAIR_BODY, right_base, right_top, 5)

    # Steps along the ramp
    num_steps = max(3, int(ramp_len / 22))
    for i in range(1, num_steps + 1):
        t = i / (num_steps + 1)
        sx = int(lerp(ramp_base_x, ramp_top_x, t))
        sy = int(lerp(ramp_base_y, ramp_top_y, t))
        step_w_half = 16
        # Step tread: horizontal line perpendicular to ramp direction
        step_dx = int(math.cos(angle_rad) * step_w_half)
        step_dy = int(math.sin(angle_rad) * step_w_half)  # noqa: F841
        # Draw step as a small horizontal rectangle
        pygame.draw.line(surf, C_STAIR_STEP,
                         (sx - step_dx, sy),
                         (sx + step_dx, sy), 3)

    # Platform at top
    plat_w     = 60
    plat_h_px  = 10
    plat_rect  = pygame.Rect(
        int(ramp_top_x) - plat_w // 2,
        int(plat_top_y) - plat_h_px,
        plat_w, plat_h_px,
    )
    draw_rounded_rect(surf, C_STAIR_TOP,  plat_rect, 3)
    draw_rounded_rect(surf, C_STAIR_STEP, plat_rect, 3, 2)

    # Platform top-step actual Y (centre of platform surface)
    actual_top_y = int(plat_top_y) - plat_h_px

    # Hand-rails
    rail_h = 28
    for rx in (plat_rect.left + 4, plat_rect.right - 4):
        pygame.draw.line(surf, C_MUTED,
                         (rx, actual_top_y),
                         (rx, actual_top_y - rail_h), 2)
    pygame.draw.line(surf, C_MUTED,
                     (plat_rect.left + 4,  actual_top_y - rail_h),
                     (plat_rect.right - 4, actual_top_y - rail_h), 2)

    return actual_top_y


# ---------------------------------------------------------------------------
# Match Indicator
# ---------------------------------------------------------------------------

def compute_match(stair_top_y, door_sill_y):
    delta = stair_top_y - door_sill_y   # positive → stair too high
    return delta

def match_color(delta):
    abs_d = abs(delta)
    if abs_d <= MATCH_TOL:
        return C_MATCH_OK
    elif abs_d <= MATCH_TOL * 4:
        return C_MATCH_WARN
    else:
        return C_MATCH_BAD

def draw_match_indicator(surf, stair_top_y, door_sill_y, font, font_sm):
    delta    = compute_match(stair_top_y, door_sill_y)
    abs_d    = abs(delta)
    col      = match_color(delta)

    panel_rect = pygame.Rect(CTRL_X + 8, WINDOW_H - 150, CTRL_W - 16, 138)
    draw_rounded_rect(surf, C_PANEL,  panel_rect, 10)
    draw_rounded_rect(surf, col,      panel_rect, 10, 2)

    # Status icon (circle)
    cx = panel_rect.centerx
    cy = panel_rect.y + 32
    pygame.draw.circle(surf, col, (cx, cy), 20)
    pygame.draw.circle(surf, C_PANEL, (cx, cy), 14)

    if abs_d <= MATCH_TOL:
        # Tick mark
        pygame.draw.lines(surf, col, False,
                          [(cx - 8, cy), (cx - 2, cy + 7), (cx + 9, cy - 8)], 3)
        status = "ALIGNED"
    elif delta > 0:
        # Down arrow
        pygame.draw.polygon(surf, col,
                            [(cx, cy + 10), (cx - 7, cy - 6), (cx + 7, cy - 6)])
        status = "TOO HIGH"
    else:
        # Up arrow
        pygame.draw.polygon(surf, col,
                            [(cx, cy - 10), (cx - 7, cy + 6), (cx + 7, cy + 6)])
        status = "TOO LOW"

    st = font.render(status, True, col)
    surf.blit(st, st.get_rect(centerx=cx, top=cy + 26))

    diff_px = font_sm.render(f"Δ {delta:+.0f} px", True, C_MUTED)
    surf.blit(diff_px, diff_px.get_rect(centerx=cx, top=cy + 50))

    # Mini gauge bar
    bar_w   = panel_rect.w - 30
    bar_h   = 8
    bar_x   = panel_rect.x + 15
    bar_y   = panel_rect.bottom - 22
    pygame.draw.rect(surf, C_SLIDER_RAIL,
                     (bar_x, bar_y, bar_w, bar_h), border_radius=4)
    fill_t  = clamp(0.5 + delta / (PLAT_H_MAX * 0.6), 0.0, 1.0)
    fill_w  = int(bar_w * fill_t)
    if fill_w > 0:
        pygame.draw.rect(surf, col,
                         (bar_x, bar_y, fill_w, bar_h), border_radius=4)
    # Centre tick
    mid_x = bar_x + bar_w // 2
    pygame.draw.line(surf, C_WHITE,
                     (mid_x, bar_y - 2), (mid_x, bar_y + bar_h + 2), 2)


# ---------------------------------------------------------------------------
# Verify Alignment Overlay
# ---------------------------------------------------------------------------

def draw_verify_overlay(surf, stair_top_y, door_sill_y, font_lg, font, font_sm):
    delta    = compute_match(stair_top_y, door_sill_y)
    abs_d    = abs(delta)
    col      = match_color(delta)

    ow, oh   = 460, 290
    ox       = (WINDOW_W - ow) // 2
    oy       = (WINDOW_H - oh) // 2

    # Semi-transparent backdrop
    backdrop = pygame.Surface((WINDOW_W, WINDOW_H), pygame.SRCALPHA)
    backdrop.fill((0, 0, 0, 160))
    surf.blit(backdrop, (0, 0))

    draw_rounded_rect(surf, C_PANEL, (ox, oy, ow, oh), 14)
    draw_rounded_rect(surf, col,     (ox, oy, ow, oh), 14, 3)

    # Title
    t = font_lg.render("ALIGNMENT VERIFICATION", True, C_WHITE)
    surf.blit(t, t.get_rect(centerx=ox + ow // 2, top=oy + 18))

    # Separator
    pygame.draw.line(surf, C_BORDER,
                     (ox + 20, oy + 52), (ox + ow - 20, oy + 52), 1)

    rows = [
        ("Door Sill Y",    f"{door_sill_y} px",     C_WHITE),
        ("Platform Top Y", f"{stair_top_y} px",     C_WHITE),
        ("Difference",     f"{delta:+.0f} px",      col),
        ("Tolerance",      f"± {MATCH_TOL} px",     C_MUTED),
        ("Result",
         "✔  PASS — Platform aligned" if abs_d <= MATCH_TOL
         else f"✘  FAIL — Adjust by {abs(delta):.0f} px "
              f"({'lower' if delta > 0 else 'raise'} platform)",
         col),
    ]

    row_y = oy + 64
    for label, value, vcol in rows:
        lbl_s = font_sm.render(label, True, C_MUTED)
        val_s = font.render(value,    True, vcol)
        surf.blit(lbl_s, (ox + 30,  row_y))
        surf.blit(val_s, (ox + 240, row_y))
        row_y += 36

    note = font_sm.render("Press  V  or click  Verify  to dismiss", True, C_MUTED)
    surf.blit(note, note.get_rect(centerx=ox + ow // 2, bottom=oy + oh - 12))


# ---------------------------------------------------------------------------
# Main application
# ---------------------------------------------------------------------------

def main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
    pygame.display.set_caption(TITLE)
    clock  = pygame.time.Clock()

    # Fonts
    font_lg = pygame.font.SysFont("segoeui",  18, bold=True)
    font    = pygame.font.SysFont("segoeui",  15)
    font_sm = pygame.font.SysFont("segoeui",  13)

    # Sliders
    default_plat_h = float(PLAT_H_DEFAULT)
    default_angle  = 20.0

    height_slider = Slider(
        VSLIDER_X, VSLIDER_Y1, VSLIDER_X, VSLIDER_Y2,
        PLAT_H_MIN, PLAT_H_MAX, default_plat_h,
        "HEIGHT", vertical=True,
    )
    angle_slider = Slider(
        HSLIDER_X1, HSLIDER_Y, HSLIDER_X2, HSLIDER_Y,
        ANGLE_MIN, ANGLE_MAX, default_angle,
        "ANGLE", vertical=False,
    )

    # Buttons
    btn_x  = CTRL_X + 10
    btn_w  = CTRL_W - 20
    btn_reset  = Button((btn_x, 540, btn_w, 36), "Reset Stairs")
    btn_fine   = Button((btn_x, 584, btn_w, 36), "Fine-Tune Height ↑↓", toggle=True)
    btn_verify = Button((btn_x, 628, btn_w, 36), "Verify Alignment")

    show_verify = False
    fine_tune_active = False

    # Canvas surface
    canvas = pygame.Surface((CANVAS_W, CANVAS_H))

    running = True
    while running:
        dt = clock.tick(FPS)

        # ---- Events --------------------------------------------------------
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if show_verify:
                        show_verify = False
                    else:
                        running = False
                if event.key == pygame.K_v:
                    show_verify = not show_verify
                if btn_fine.active:
                    if event.key == pygame.K_UP:
                        height_slider.nudge(1)
                    elif event.key == pygame.K_DOWN:
                        height_slider.nudge(-1)

            # Sliders
            if not show_verify:
                height_slider.handle_event(event)
                angle_slider.handle_event(event)

            # Buttons
            if btn_reset.handle_event(event):
                height_slider.reset(default_plat_h)
                angle_slider.reset(default_angle)

            if btn_fine.handle_event(event):
                pass  # toggle handled inside Button

            if btn_verify.handle_event(event):
                show_verify = not show_verify

        # ---- Draw canvas ---------------------------------------------------
        draw_sky(canvas, (0, 0, CANVAS_W, GROUND_Y))
        draw_ground(canvas, GROUND_Y)

        plat_h    = height_slider.value
        angle_deg = angle_slider.value

        stair_top_y = draw_stair_truck(canvas, plat_h, angle_deg, font_sm)
        delta       = compute_match(stair_top_y, DOOR_SILL_NOMINAL)
        door_matched= abs(delta) <= MATCH_TOL

        draw_fuselage(canvas, door_matched)

        # Alignment guide lines
        guide_col = C_MATCH_OK if door_matched else C_MATCH_WARN
        # Dashed horizontal line from door sill across
        for gx in range(0, CANVAS_W, 16):
            if gx % 32 < 16:
                pygame.draw.line(canvas, guide_col,
                                 (gx, DOOR_SILL_NOMINAL),
                                 (min(gx + 12, CANVAS_W), DOOR_SILL_NOMINAL), 1)
        # Stair top indicator
        pygame.draw.line(canvas, C_ACCENT2,
                         (TRUCK_BASE_X - 80, stair_top_y),
                         (TRUCK_BASE_X + 80, stair_top_y), 1)

        # Delta callout
        if not door_matched:
            arr_x = DOOR_X + DOOR_W // 2 + 12
            y1    = min(stair_top_y, DOOR_SILL_NOMINAL)
            y2    = max(stair_top_y, DOOR_SILL_NOMINAL)
            pygame.draw.line(canvas, C_MATCH_WARN,
                             (arr_x, y1), (arr_x, y2), 2)
            label = font_sm.render(f"{abs(delta):.0f}px", True, C_MATCH_WARN)
            canvas.blit(label, (arr_x + 4, (y1 + y2) // 2 - 8))

        # Info labels on canvas
        title_s = font_lg.render(TITLE, True, C_WHITE)
        canvas.blit(title_s, (10, 8))
        sub = font_sm.render(
            "Align platform top-step (cyan) with door sill (yellow)",
            True, C_MUTED)
        canvas.blit(sub, (10, 30))

        # ---- Draw control panel --------------------------------------------
        screen.fill(C_BG)
        screen.blit(canvas, (0, 0))

        # Panel background
        pygame.draw.rect(screen, C_PANEL,
                         (CTRL_X, 0, CTRL_W, WINDOW_H))
        pygame.draw.line(screen, C_BORDER,
                         (CTRL_X, 0), (CTRL_X, WINDOW_H), 2)

        # Panel title
        pt = font_lg.render("Controls", True, C_WHITE)
        screen.blit(pt, (CTRL_X + (CTRL_W - pt.get_width()) // 2, 12))
        pygame.draw.line(screen, C_BORDER,
                         (CTRL_X + 10, 38), (CTRL_X + CTRL_W - 10, 38), 1)

        # Draw sliders
        height_slider.draw(screen, font_sm)
        angle_slider.draw(screen, font_sm)

        # Draw buttons
        btn_reset.draw(screen,  font)
        btn_fine.draw(screen,   font)
        btn_verify.draw(screen, font)

        # Match indicator (inside control panel)
        draw_match_indicator(screen, stair_top_y, DOOR_SILL_NOMINAL,
                             font, font_sm)

        # Fine-tune hint
        if btn_fine.active:
            hint = font_sm.render("↑ / ↓  to nudge", True, C_ACCENT)
            screen.blit(hint, (CTRL_X + 10, VSLIDER_Y2 + 30))

        # Verify overlay (drawn last, on top of everything)
        if show_verify:
            draw_verify_overlay(screen, stair_top_y, DOOR_SILL_NOMINAL,
                                font_lg, font, font_sm)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
