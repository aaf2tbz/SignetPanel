"""
16x16 pixel art frames for the Signet status panel.
Each frame is a list of 256 (r, g, b) tuples.

Coordinate helper: pixel_index = y * 16 + x
"""

# Color palette
OFF = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 200, 0)
RED = (220, 0, 0)
YELLOW = (255, 180, 0)
BLUE = (0, 100, 255)
PURPLE = (150, 0, 255)
CYAN = (0, 200, 200)
ORANGE = (255, 100, 0)
DIM_GREEN = (0, 60, 0)
DIM_RED = (60, 0, 0)
DIM_WHITE = (30, 30, 30)
GOLD = (255, 200, 0)
SKIN = (180, 120, 60)
DARK_SKIN = (140, 90, 40)


def blank() -> list[tuple[int, int, int]]:
    """All pixels off."""
    return [OFF] * 256


def solid(color: tuple[int, int, int]) -> list[tuple[int, int, int]]:
    """Solid color fill."""
    return [color] * 256


def _set(frame: list[tuple[int, int, int]], x: int, y: int,
         color: tuple[int, int, int]) -> None:
    """Set a pixel in a frame by (x, y) coordinate."""
    if 0 <= x < 16 and 0 <= y < 16:
        frame[y * 16 + x] = color


def _draw(coords: list[tuple[int, int]],
          color: tuple[int, int, int],
          bg: tuple[int, int, int] = OFF) -> list[tuple[int, int, int]]:
    """Draw a list of coordinates in a color on a background."""
    frame = [bg] * 256
    for x, y in coords:
        _set(frame, x, y, color)
    return frame


# --- Status Icons ---

def checkmark() -> list[tuple[int, int, int]]:
    """Green checkmark - all systems healthy."""
    frame = blank()
    coords = [
        (12, 4), (11, 5), (10, 6), (9, 7), (8, 8),
        (7, 9), (6, 10), (5, 11),
        (4, 10), (3, 9),
    ]
    for x, y in coords:
        _set(frame, x, y, GREEN)
        _set(frame, x, y + 1, GREEN)  # thicken
    return frame


def warning_icon() -> list[tuple[int, int, int]]:
    """Yellow warning triangle."""
    frame = blank()
    # Triangle outline
    for i in range(13):
        _set(frame, 8 + i // 2, 2 + i, YELLOW)
        _set(frame, 8 - i // 2, 2 + i, YELLOW)
    # Bottom line
    for x in range(3, 14):
        _set(frame, x, 14, YELLOW)
    # Exclamation mark
    for y in range(6, 11):
        _set(frame, 8, y, YELLOW)
    _set(frame, 8, 12, YELLOW)
    return frame


def error_x() -> list[tuple[int, int, int]]:
    """Red X - something is broken."""
    frame = blank()
    for i in range(12):
        _set(frame, 2 + i, 2 + i, RED)
        _set(frame, 3 + i, 2 + i, RED)
        _set(frame, 13 - i, 2 + i, RED)
        _set(frame, 12 - i, 2 + i, RED)
    return frame


def skull() -> list[tuple[int, int, int]]:
    """Skull emoji - build failure / critical error."""
    frame = blank()
    # Cranium outline
    cranium = [
        (5, 2), (6, 2), (7, 2), (8, 2), (9, 2), (10, 2),
        (4, 3), (11, 3),
        (3, 4), (12, 4),
        (3, 5), (12, 5),
        (3, 6), (12, 6),
        (4, 7), (11, 7),
        (4, 8), (11, 8),
        (5, 9), (6, 9), (7, 9), (8, 9), (9, 9), (10, 9),
    ]
    for x, y in cranium:
        _set(frame, x, y, WHITE)
    # Fill cranium
    for y in range(3, 9):
        for x in range(5, 11):
            if frame[y * 16 + x] == OFF:
                _set(frame, x, y, DIM_WHITE)
    # Eyes
    for x, y in [(5, 5), (6, 5), (5, 6), (6, 6)]:
        _set(frame, x, y, OFF)
    for x, y in [(9, 5), (10, 5), (9, 6), (10, 6)]:
        _set(frame, x, y, OFF)
    # Teeth
    for x in [5, 7, 9, 11]:
        _set(frame, x, 10, WHITE)
        _set(frame, x, 11, WHITE)
    return frame


def heart() -> list[tuple[int, int, int]]:
    """Red heart - love / connected."""
    frame = blank()
    rows = [
        (4, [4, 5, 6, 9, 10, 11]),
        (5, [3, 4, 5, 6, 7, 8, 9, 10, 11, 12]),
        (6, [3, 4, 5, 6, 7, 8, 9, 10, 11, 12]),
        (7, [3, 4, 5, 6, 7, 8, 9, 10, 11, 12]),
        (8, [4, 5, 6, 7, 8, 9, 10, 11]),
        (9, [5, 6, 7, 8, 9, 10]),
        (10, [6, 7, 8, 9]),
        (11, [7, 8]),
    ]
    for y, xs in rows:
        for x in xs:
            _set(frame, x, y, RED)
    return frame


def genie() -> list[tuple[int, int, int]]:
    """Boogy the genie - 16x16 pixel art."""
    frame = blank()
    # Head/face (brown)
    for y in range(3, 8):
        for x in range(5, 11):
            _set(frame, x, y, SKIN)
    # Dreadlocks (dark)
    locks = [
        (4, 2), (5, 2), (6, 2), (9, 2), (10, 2), (11, 2),
        (3, 3), (4, 3), (11, 3), (12, 3),
        (3, 4), (12, 4),
        (3, 5), (12, 5),
        (2, 6), (3, 6), (12, 6), (13, 6),
        (2, 7), (13, 7),
    ]
    for x, y in locks:
        _set(frame, x, y, DARK_SKIN)
    # Eyes
    _set(frame, 6, 5, WHITE)
    _set(frame, 9, 5, WHITE)
    # Smile
    _set(frame, 6, 7, GOLD)
    _set(frame, 7, 7, GOLD)
    _set(frame, 8, 7, GOLD)
    _set(frame, 9, 7, GOLD)
    # Body / smoke trail (purple/blue genie tail)
    body = [
        (6, 8), (7, 8), (8, 8), (9, 8),
        (6, 9), (7, 9), (8, 9), (9, 9),
        (7, 10), (8, 10), (9, 10),
        (7, 11), (8, 11),
        (8, 12),
        (7, 13), (8, 13), (9, 13),
        (6, 14), (7, 14), (8, 14), (9, 14), (10, 14),
    ]
    for x, y in body:
        _set(frame, x, y, PURPLE)
    # Smoke wisps
    wisps = [(5, 13), (10, 12), (11, 13), (5, 14), (11, 14)]
    for x, y in wisps:
        _set(frame, x, y, CYAN)
    return frame


def genie_bob_up() -> list[tuple[int, int, int]]:
    """Boogy shifted up 1px with smoke trail variation."""
    frame = blank()
    # Head/face shifted up 1
    for y in range(2, 7):
        for x in range(5, 11):
            _set(frame, x, y, SKIN)
    # Dreadlocks shifted up 1
    locks = [
        (4, 1), (5, 1), (6, 1), (9, 1), (10, 1), (11, 1),
        (3, 2), (4, 2), (11, 2), (12, 2),
        (3, 3), (12, 3),
        (3, 4), (12, 4),
        (2, 5), (3, 5), (12, 5), (13, 5),
        (2, 6), (13, 6),
    ]
    for x, y in locks:
        _set(frame, x, y, DARK_SKIN)
    # Eyes shifted up 1
    _set(frame, 6, 4, WHITE)
    _set(frame, 9, 4, WHITE)
    # Smile shifted up 1
    _set(frame, 6, 6, GOLD)
    _set(frame, 7, 6, GOLD)
    _set(frame, 8, 6, GOLD)
    _set(frame, 9, 6, GOLD)
    # Body shifted up 1
    body = [
        (6, 7), (7, 7), (8, 7), (9, 7),
        (6, 8), (7, 8), (8, 8), (9, 8),
        (7, 9), (8, 9), (9, 9),
        (7, 10), (8, 10),
        (8, 11),
        (7, 12), (8, 12), (9, 12),
        (6, 13), (7, 13), (8, 13), (9, 13), (10, 13),
    ]
    for x, y in body:
        _set(frame, x, y, PURPLE)
    # Smoke wisps - shifted and swirled
    wisps = [(4, 12), (10, 11), (11, 12), (4, 14), (12, 14), (6, 14), (9, 14)]
    for x, y in wisps:
        _set(frame, x, y, CYAN)
    # Extra smoke particles at bottom
    _set(frame, 5, 15, (0, 100, 100))
    _set(frame, 10, 15, (0, 100, 100))
    return frame


def genie_bob_down() -> list[tuple[int, int, int]]:
    """Boogy shifted down 1px with smoke trail variation."""
    frame = blank()
    # Head/face shifted down 1
    for y in range(4, 9):
        for x in range(5, 11):
            _set(frame, x, y, SKIN)
    # Dreadlocks shifted down 1
    locks = [
        (4, 3), (5, 3), (6, 3), (9, 3), (10, 3), (11, 3),
        (3, 4), (4, 4), (11, 4), (12, 4),
        (3, 5), (12, 5),
        (3, 6), (12, 6),
        (2, 7), (3, 7), (12, 7), (13, 7),
        (2, 8), (13, 8),
    ]
    for x, y in locks:
        _set(frame, x, y, DARK_SKIN)
    # Eyes shifted down 1
    _set(frame, 6, 6, WHITE)
    _set(frame, 9, 6, WHITE)
    # Smile shifted down 1
    _set(frame, 6, 8, GOLD)
    _set(frame, 7, 8, GOLD)
    _set(frame, 8, 8, GOLD)
    _set(frame, 9, 8, GOLD)
    # Body shifted down 1
    body = [
        (6, 9), (7, 9), (8, 9), (9, 9),
        (6, 10), (7, 10), (8, 10), (9, 10),
        (7, 11), (8, 11), (9, 11),
        (7, 12), (8, 12),
        (8, 13),
        (7, 14), (8, 14), (9, 14),
        (6, 15), (7, 15), (8, 15), (9, 15), (10, 15),
    ]
    for x, y in body:
        _set(frame, x, y, PURPLE)
    # Smoke wisps - different pattern
    wisps = [(5, 14), (11, 13), (4, 15), (11, 15)]
    for x, y in wisps:
        _set(frame, x, y, CYAN)
    return frame


def genie_blink() -> list[tuple[int, int, int]]:
    """Boogy with eyes closed (blink frame)."""
    frame = genie()
    # Replace white eyes with skin color (closed)
    _set(frame, 6, 5, DARK_SKIN)
    _set(frame, 9, 5, DARK_SKIN)
    return frame


def smoke_shimmer(base_frame: list[tuple[int, int, int]],
                  phase: int) -> list[tuple[int, int, int]]:
    """Add shimmering smoke particles around the base of Boogy."""
    import math as _math
    frame = list(base_frame)  # copy
    # Floating particles that shift with phase
    particles = [
        (3 + (phase % 3), 14),
        (12 - (phase % 3), 13),
        (4 + ((phase + 1) % 4), 15),
        (11 - ((phase + 1) % 4), 15),
        (2 + (phase % 5), 13),
        (13 - (phase % 5), 14),
    ]
    # Vary brightness with phase
    brightness = 0.4 + 0.6 * (0.5 + 0.5 * _math.sin(phase * 0.5))
    c = int(200 * brightness)
    for x, y in particles:
        if 0 <= x < 16 and 0 <= y < 16:
            _set(frame, x, y, (0, c, c))
    return frame


def lizard() -> list[tuple[int, int, int]]:
    """Greptile lizard - new review comment detected! 🦎"""
    frame = blank()
    LIZ = (0, 200, 60)
    LIZ_DARK = (0, 140, 40)
    EYE = (255, 255, 0)
    # Head
    head = [
        (8, 3), (9, 3), (10, 3),
        (7, 4), (8, 4), (9, 4), (10, 4), (11, 4),
        (7, 5), (8, 5), (10, 5), (11, 5),
        (7, 6), (8, 6), (9, 6), (10, 6), (11, 6),
    ]
    for x, y in head:
        _set(frame, x, y, LIZ)
    # Eyes
    _set(frame, 9, 5, EYE)
    # Body
    body = [
        (6, 7), (7, 7), (8, 7), (9, 7),
        (5, 8), (6, 8), (7, 8), (8, 8),
        (4, 9), (5, 9), (6, 9), (7, 9),
        (4, 10), (5, 10), (6, 10),
        (4, 11), (5, 11), (6, 11),
        (5, 12), (6, 12),
    ]
    for x, y in body:
        _set(frame, x, y, LIZ)
    # Belly (lighter)
    belly = [(7, 8), (6, 9), (5, 10), (5, 11)]
    for x, y in belly:
        _set(frame, x, y, LIZ_DARK)
    # Front legs
    legs_f = [(11, 7), (12, 7), (12, 8)]
    for x, y in legs_f:
        _set(frame, x, y, LIZ)
    # Back legs
    legs_b = [(3, 10), (2, 11), (3, 11)]
    for x, y in legs_b:
        _set(frame, x, y, LIZ)
    # Tail curling
    tail = [
        (6, 13), (7, 13),
        (7, 14), (8, 14),
        (8, 15), (9, 15), (10, 15),
    ]
    for x, y in tail:
        _set(frame, x, y, LIZ)
    return frame


def wrench() -> list[tuple[int, int, int]]:
    """Wrench icon - Claude is working on a fix."""
    frame = blank()
    W = (200, 200, 200)
    # Wrench shape
    coords = [
        (5, 3), (6, 3), (7, 3),
        (4, 4), (8, 4),
        (4, 5), (7, 5), (8, 5),
        (5, 6), (6, 6), (7, 6),
        (7, 7), (8, 7),
        (8, 8), (9, 8),
        (9, 9), (10, 9),
        (10, 10), (11, 10),
        (10, 11), (11, 11), (12, 11),
        (10, 12), (11, 12), (12, 12),
    ]
    for x, y in coords:
        _set(frame, x, y, W)
    return frame


def memory_icon() -> list[tuple[int, int, int]]:
    """Brain/memory icon - memory count display."""
    frame = blank()
    # Brain outline
    brain = [
        (6, 3), (7, 3), (8, 3), (9, 3),
        (5, 4), (10, 4),
        (4, 5), (8, 5), (11, 5),
        (4, 6), (7, 6), (8, 6), (11, 6),
        (4, 7), (8, 7), (11, 7),
        (5, 8), (10, 8),
        (6, 9), (7, 9), (8, 9), (9, 9),
    ]
    for x, y in brain:
        _set(frame, x, y, PURPLE)
    # Fill
    for y in range(4, 9):
        for x in range(5, 11):
            if frame[y * 16 + x] == OFF:
                _set(frame, x, y, (80, 0, 130))
    return frame


# --- Number Rendering (3x5 font for counts) ---

FONT_3X5 = {
    "0": [(0,0),(1,0),(2,0),(0,1),(2,1),(0,2),(2,2),(0,3),(2,3),(0,4),(1,4),(2,4)],
    "1": [(1,0),(0,1),(1,1),(1,2),(1,3),(0,4),(1,4),(2,4)],
    "2": [(0,0),(1,0),(2,0),(2,1),(0,2),(1,2),(2,2),(0,3),(0,4),(1,4),(2,4)],
    "3": [(0,0),(1,0),(2,0),(2,1),(0,2),(1,2),(2,2),(2,3),(0,4),(1,4),(2,4)],
    "4": [(0,0),(2,0),(0,1),(2,1),(0,2),(1,2),(2,2),(2,3),(2,4)],
    "5": [(0,0),(1,0),(2,0),(0,1),(0,2),(1,2),(2,2),(2,3),(0,4),(1,4),(2,4)],
    "6": [(0,0),(1,0),(2,0),(0,1),(0,2),(1,2),(2,2),(0,3),(2,3),(0,4),(1,4),(2,4)],
    "7": [(0,0),(1,0),(2,0),(2,1),(2,2),(2,3),(2,4)],
    "8": [(0,0),(1,0),(2,0),(0,1),(2,1),(0,2),(1,2),(2,2),(0,3),(2,3),(0,4),(1,4),(2,4)],
    "9": [(0,0),(1,0),(2,0),(0,1),(2,1),(0,2),(1,2),(2,2),(2,3),(0,4),(1,4),(2,4)],
    # Letters
    "R": [(0,0),(1,0),(0,1),(2,1),(0,2),(1,2),(0,3),(2,3),(0,4),(2,4)],
    "E": [(0,0),(1,0),(2,0),(0,1),(0,2),(1,2),(0,3),(0,4),(1,4),(2,4)],
    "P": [(0,0),(1,0),(0,1),(2,1),(0,2),(1,2),(0,3),(0,4)],
    "O": [(1,0),(0,1),(2,1),(0,2),(2,2),(0,3),(2,3),(1,4)],
}
# Backwards compat alias
DIGITS_3X5 = FONT_3X5


def draw_number(frame: list[tuple[int, int, int]], num: int,
                x_offset: int, y_offset: int,
                color: tuple[int, int, int]) -> None:
    """Draw a number on a frame at the given offset. Max 3 digits."""
    draw_text(frame, str(num)[:4], x_offset, y_offset, color)


def draw_text(frame: list[tuple[int, int, int]], text: str,
              x_offset: int, y_offset: int,
              color: tuple[int, int, int]) -> None:
    """Draw text on a frame using the 3x5 font. Supports digits + R/E/P/O."""
    cursor_x = x_offset
    for ch in text.upper():
        if ch in FONT_3X5:
            for dx, dy in FONT_3X5[ch]:
                _set(frame, cursor_x + dx, y_offset + dy, color)
        cursor_x += 4  # 3px char + 1px gap


# --- Animation Sequences ---

def pulse_frame(base_frame: list[tuple[int, int, int]],
                brightness: float) -> list[tuple[int, int, int]]:
    """Dim/brighten a frame by a factor (0.0 to 1.0)."""
    return [
        (int(r * brightness), int(g * brightness), int(b * brightness))
        for r, g, b in base_frame
    ]


def time_display(hour: int, minute: int,
                 color: tuple[int, int, int] = WHITE) -> list[tuple[int, int, int]]:
    """Display HH:MM time centered on the panel."""
    frame = blank()
    digits = f"{hour:02d}{minute:02d}"
    y = 6  # vertically centered
    # x positions: H1=1, H2=5, colon=8, M1=9, M2=13
    positions = [1, 5, 9, 13]
    for i, ch in enumerate(digits):
        if ch in FONT_3X5:
            for dx, dy in FONT_3X5[ch]:
                _set(frame, positions[i] + dx, y + dy, color)
    # Colon dots
    _set(frame, 8, y + 1, color)
    _set(frame, 8, y + 3, color)
    return frame


def repo_ok() -> list[tuple[int, int, int]]:
    """Green checkmark with 'REPO' text - main branch CI passing."""
    frame = blank()
    # Small checkmark (top half, centered)
    check = [
        (11, 2), (10, 3), (9, 4), (8, 5), (7, 6), (6, 7),
        (5, 6), (4, 5),
    ]
    for x, y in check:
        _set(frame, x, y, GREEN)
        _set(frame, x, y + 1, GREEN)  # thicken
    # "REPO" text at bottom
    draw_text(frame, "REPO", 1, 11, GREEN)
    return frame


def repo_fail() -> list[tuple[int, int, int]]:
    """Red X with 'REPO' text - main branch CI failing."""
    frame = blank()
    # Small X (top half)
    for i in range(7):
        _set(frame, 4 + i, 1 + i, RED)
        _set(frame, 5 + i, 1 + i, RED)
        _set(frame, 10 - i, 1 + i, RED)
        _set(frame, 9 - i, 1 + i, RED)
    # "REPO" text at bottom
    draw_text(frame, "REPO", 1, 11, RED)
    return frame


def transition_frames(frame_a: list[tuple[int, int, int]],
                      frame_b: list[tuple[int, int, int]],
                      steps: int = 5) -> list[list[tuple[int, int, int]]]:
    """Generate crossfade frames between two frames."""
    result = []
    for step in range(steps + 1):
        t = step / steps
        blended = []
        for (r1, g1, b1), (r2, g2, b2) in zip(frame_a, frame_b):
            r = int(r1 + (r2 - r1) * t)
            g = int(g1 + (g2 - g1) * t)
            b = int(b1 + (b2 - b1) * t)
            blended.append((r, g, b))
        result.append(blended)
    return result
