
"""
love_heart.py - full-screen heart made of "I love you" in 20 languages.

Standard library only (tkinter, math, random, bisect).  Esc = quit, Space = restart.

All text is horizontal and sits fully inside the heart.
Animation order (no pulsing, the heart never changes size):
  1. OUTLINE    words touching the heart edge appear one at a time, going around from the top centre
  2. INTERIOR   the remaining words fill inwards ring by ring, fading in
  2b. INFINITY  a yellowish-white infinity sign made of the word "infinity" in 10 languages
  3. BACKGROUND thousands of dim "LOVE YOU" fill the screen around the heart
  4. HOLD       the finished picture stays (optionally fades out and loops)
"""

import bisect
import math
import random
import tkinter as tk
import tkinter.font as tkfont

# =============================================================================
# SETTINGS - edit freely
# =============================================================================
FPS = 30                        # frames per second
OUTLINE_PER_FRAME = 0.7         # outline words per frame (0.25 = one word every 4 frames)
INTERIOR_PER_FRAME = 1.5          # interior words per frame
BACKGROUND_PER_FRAME = 60      # background "LOVE YOU" copies per frame

HEART_HEIGHT_RATIO = 0.92       # heart height as a fraction of the screen height
WIDTH_STRETCH = 1.15            # x stretch -> heart is wider than tall
HEART_POINTS = 720              # polygon points of the outline (500+)

BACKGROUND_TEXT = "LOVE YOU"
BACKGROUND_COLOR = "#5a0a10"    # dark red for the background text
BACKGROUND_FONT_RATIO = 0.011   # starting font size / screen height (auto-shrinks, see below)
BACKGROUND_MIN_COUNT = 2000     # shrink the font until at least this many copies fit
BACKGROUND_MIN_PX = 7           # ...but never go below this pixel size
BACKGROUND_HEART_GAP = 0.012    # clear space around the heart edge (fraction of screen height)

CANVAS_COLOR = "#000000"
OUTLINE_BAND_RATIO = 0.05       # words within this distance of the edge (x screen height) are the "outline"
EDGE_PAD_RATIO = 0.004          # clear space between a word and the heart edge
WORD_SIZE_MIN = 0.015           # heart and loop word sizes: 1.5% ...
WORD_SIZE_MAX = 0.022           # ... to 2.2% of the screen height

LOOP = True                     # fade out after HOLD_SECONDS and start again
HOLD_SECONDS = 15
FADE_IN_FRAMES = 8              # frames a heart word takes to fade in
FADE_OUT_FRAMES = 24

HOVER_ENABLED = True           # magnifier around the mouse (words may leave the heart while zoomed)
HOVER_RADIUS_RATIO = 0.05       # lens radius / screen height
HOVER_MAX_SCALE = 1.0           # size of a word right under the mouse
HOVER_PUSH = 0.3                # how strongly neighbours are pushed away
HIDE_CURSOR = False             # set True to hide the mouse cursor

# Signature at the lower left: your name with a few typed lines of code
SIGNATURE_ENABLED = True
NAME_TEXT = "Dnyanraj144"
NAME_COLOR = "#9f4b4b"
CODE_COLOR = "#b3202c"
SIGNATURE_CODE = ["# ElectroVerse", "while True:", "    love(heart)"]
SIGNATURE_CHARS_PER_FRAME = 1.5
MONO_FONTS = ["Consolas", "Cascadia Mono", "DejaVu Sans Mono", "Courier New", "Courier"]

# Shimmer (a light that travels across; nothing pulses or changes size)
SHIMMER_ENABLED = True
BG_BANDS = 28                   # the background is split into diagonal bands the light sweeps through
BG_SHIMMER_COLOR = "#b3202c"    # brightest red of the sweep (the base stays BACKGROUND_COLOR)
BG_SHIMMER_SPEED = 0.45         # bands per frame
BG_TWINKLES_PER_FRAME = 8       # random background words that flash briefly
SIGN_GLOW_COLOR = "#f6efacec"     # warm halo behind every infinity letter
SIGN_SHIMMER_SPEED = 1.9        # letters per frame

# Infinity sign drawn on top of the heart (curved text: every letter follows the curve)
INFINITY_ENABLED = True
INFINITY_COLOR = "#fff4c4"      # yellowish white
INFINITY_SIZE_RATIO = 0.023     # text size / screen height (shrinks if the 10 words don't fit)
INFINITY_WIDTH_RATIO = 0.36     # half-width of the sign / heart width (big: it extends past the heart)
INFINITY_TILT = 15              # degrees the sign is tilted (counter-clockwise)
INFINITY_PER_FRAME = 1.0        # infinity words per frame
INFINITY_WORDS = [              # "infinity" in 12 languages (one letter at a time is curved,
    "Infinity", "Infini", "Infinito", "Unendlich", "Oneindig", "Sonsuzluk",   # so no Hindi/Thai)
    "Άπειρο", "Бесконечность", "無限", "असीम", "Infinitum", "अनंत",
]

# Shades of red for the heart words: bright red, coral, crimson...
WORD_COLORS = ["#ff1f2d", "#ff3b3b", "#ff6b5e", "#ff4d5a", "#dc143c", "#e8283c", "#ff5a4f"]

# Fonts that cover many scripts; the first one installed is used.
FONT_CANDIDATES = [
    "Segoe UI", "Noto Sans", "Nirmala UI", "Microsoft YaHei", "Noto Sans CJK SC",
    "Arial Unicode MS", "Hiragino Sans", "DejaVu Sans", "Arial",
]

# "I love you" in 20 languages - editable
PHRASES = [
    "I love you",                # English
    "Je t'aime",                 # French
    "Te quiero",                 # Spanish
    "Eu te amo",                 # Portuguese
    "Ti amo",                    # Italian
    "Ich liebe dich",            # German
    "Ik hou van je",             # Dutch
    "Jag älskar dig",            # Swedish
    "Kocham cię",                # Polish
    "Seni seviyorum",            # Turkish
    "Aku cinta kamu",            # Indonesian
    "Anh yêu em",                # Vietnamese
    "Σ' αγαπώ",                  # Greek
    "Я тебя люблю",              # Russian
    "愛してる",                    # Japanese
    "사랑해",                      # Korean
    "我爱你",                      # Chinese
    "मुझे तुमसे प्यार है",          # Hindi
    "ฉันรักเธอ",                  # Thai
    "Szeretlek",                 # Hungarian
]

# =============================================================================
# SMALL HELPERS
# =============================================================================
BLACK = (0, 0, 0)


def hex_to_rgb(colour):
    """'#rrggbb' -> (r, g, b)."""
    return int(colour[1:3], 16), int(colour[3:5], 16), int(colour[5:7], 16)


def rgb_to_hex(rgb):
    """(r, g, b) -> '#rrggbb'."""
    return "#%02x%02x%02x" % rgb


def mix(c1, c2, f):
    """Linear blend between two RGB tuples (f = 0 gives c1, f = 1 gives c2)."""
    return tuple(int(a + (b - a) * f) for a, b in zip(c1, c2))


def rotation_supported(canvas):
    """True if this Tk version can rotate canvas text (Tk 8.6+)."""
    try:
        item = canvas.create_text(0, 0, text="x", angle=10)
        canvas.delete(item)
        return True
    except tk.TclError:
        return False


# =============================================================================
# FONTS
# =============================================================================
class MeasuredFont(tkfont.Font):
    """Font that remembers text widths and line height (Tk measuring is slow)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._widths, self._line = {}, None

    def measure(self, text, displayof=None):
        w = self._widths.get(text)
        if w is None:
            w = self._widths[text] = super().measure(text)
        return w

    def metrics(self, *options, **kw):
        if options == ("linespace",):
            if self._line is None:
                self._line = super().metrics("linespace")
            return self._line
        return super().metrics(*options, **kw)


class Fonts:
    """Picks a multi-script font family and caches one bold font per pixel size."""

    def __init__(self, root):
        self.root = root
        self.cache = {}
        installed = {name.lower(): name for name in tkfont.families(root)}
        self.family = None
        for name in FONT_CANDIDATES:
            if name.lower() in installed:
                self.family = installed[name.lower()]
                break
        if self.family is None:      # fallback: whatever Tk uses by default
            self.family = tkfont.nametofont("TkDefaultFont").actual("family")

    def mono(self, px):
        """Monospace font (for the code lines)."""
        key = ("mono", px)
        font = self.cache.get(key)
        if font is None:
            installed = {name.lower(): name for name in tkfont.families(self.root)}
            family = next((installed[n.lower()] for n in MONO_FONTS if n.lower() in installed),
                          "TkFixedFont")
            font = self.cache[key] = MeasuredFont(root=self.root, family=family, size=-px)
        return font

    def get(self, px):
        """Bold font of the given pixel size (created once, then reused)."""
        px = max(4, int(round(px)))
        font = self.cache.get(px)
        if font is None:
            font = MeasuredFont(root=self.root, family=self.family, size=-px, weight="bold")
            self.cache[px] = font
        return font


# =============================================================================
# HEART GEOMETRY
# =============================================================================
class Heart:
    """Heart outline polygon, arc-length lookup and a fast point-in-polygon test."""

    def __init__(self, width, height):
        n = HEART_POINTS
        raw = []
        for i in range(n):
            t = 2 * math.pi * i / n
            x = 16 * math.sin(t) ** 3 * WIDTH_STRETCH
            y = (13 * math.cos(t) - 5 * math.cos(2 * t)
                 - 2 * math.cos(3 * t) - math.cos(4 * t))
            raw.append((x, y))

        # Scale so the heart is HEART_HEIGHT_RATIO of the screen height, centred.
        y_min = min(p[1] for p in raw)
        y_max = max(p[1] for p in raw)
        scale = HEART_HEIGHT_RATIO * height / (y_max - y_min)
        y_mid = (y_min + y_max) / 2
        self.pts = [(width / 2 + x * scale, height / 2 - (y - y_mid) * scale)
                    for x, y in raw]
        self.n = n

        # Cumulative arc length; index 0 is the top centre, going clockwise.
        self.cum = [0.0]
        for i in range(n):
            a, b = self.pts[i], self.pts[(i + 1) % n]
            self.cum.append(self.cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        self.total = self.cum[-1]
        self.tip = self.cum[n // 2]                  # arc position of the bottom point

        self.top = min(p[1] for p in self.pts)
        self.bottom = max(p[1] for p in self.pts)
        self._build_scanlines()

    def _build_scanlines(self):
        """For every pixel row store the sorted x where the outline is crossed."""
        self.y0 = int(math.floor(self.top)) - 1
        y1 = int(math.ceil(self.bottom)) + 1
        self.rows = [[] for _ in range(y1 - self.y0 + 1)]
        for i in range(self.n):
            ax, ay = self.pts[i]
            bx, by = self.pts[(i + 1) % self.n]
            if ay == by:
                continue
            lo, hi = (ay, by) if ay < by else (by, ay)
            for r in range(math.ceil(lo - 0.5), math.ceil(hi - 0.5)):
                yy = r + 0.5
                self.rows[r - self.y0].append(ax + (yy - ay) * (bx - ax) / (by - ay))
        for row in self.rows:
            row.sort()

    # ---- point-in-polygon -------------------------------------------------
    def inside(self, x, y):
        """True if (x, y) is inside the heart polygon (even-odd rule via bisect)."""
        r = int(math.floor(y)) - self.y0
        if r < 0 or r >= len(self.rows):
            return False
        return bisect.bisect_right(self.rows[r], x) & 1 == 1

    def intervals(self, y):
        """Horizontal (x_start, x_end) spans that lie inside the heart at height y."""
        r = int(math.floor(y)) - self.y0
        if r < 0 or r >= len(self.rows):
            return []
        row = self.rows[r]
        return [(row[i], row[i + 1]) for i in range(0, len(row) - 1, 2)]

    def box_inside(self, cx, cy, hw, hh):
        """True if a rectangle (corners plus points along top/bottom edges) is inside."""
        for fy in (-1, 1):
            for fx in (-1, -0.5, 0, 0.5, 1):
                if not self.inside(cx + fx * hw, cy + fy * hh):
                    return False
        return True

    def box_touches(self, cx, cy, hw, hh):
        """True if any sample point of a rectangle lies inside the heart."""
        for fy in (-1, 0, 1):
            for fx in (-1, -0.5, 0, 0.5, 1):
                if self.inside(cx + fx * hw, cy + fy * hh):
                    return True
        return False

    # ---- arc length -------------------------------------------------------
    def point_at(self, s):
        """Point on the outline at arc length s (measured from the top centre)."""
        s = min(max(s, 0.0), self.total - 1e-6)
        i = min(bisect.bisect_right(self.cum, s) - 1, self.n - 1)
        seg = (self.cum[i + 1] - self.cum[i]) or 1.0
        f = (s - self.cum[i]) / seg
        a, b = self.pts[i], self.pts[(i + 1) % self.n]
        return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f


# =============================================================================
# APPLICATION
# =============================================================================
class HeartApp:
    def __init__(self, root, width, height):
        self.root = root
        self.W, self.H = width, height
        self.alive = True
        self.job = None
        self.delay = max(1, int(1000 / FPS))

        self.canvas = tk.Canvas(root, width=width, height=height, bg=CANVAS_COLOR,
                                highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        if HIDE_CURSOR:
            self.canvas.config(cursor="none")

        self.fonts = Fonts(root)
        self.can_rotate = rotation_supported(self.canvas)
        self.heart = Heart(width, height)
        self.mouse = None

        root.bind("<Escape>", lambda e: self.quit())
        root.bind("<space>", lambda e: self.restart())
        root.protocol("WM_DELETE_WINDOW", self.quit)
        self.canvas.bind("<Motion>", self.on_motion)
        self.canvas.bind("<Leave>", lambda e: setattr(self, "mouse", None))

        self.reset()

    # ---- lifecycle --------------------------------------------------------
    def start(self):
        self.job = self.root.after(self.delay, self.tick)

    def quit(self):
        """Stop the animation and close the window without raising errors."""
        self.alive = False
        try:
            if self.job is not None:
                self.root.after_cancel(self.job)
        except tk.TclError:
            pass
        self.job = None
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    def restart(self):
        """Space: clear everything and play the animation again."""
        if not self.alive:
            return
        try:
            if self.job is not None:
                self.root.after_cancel(self.job)
            self.reset()
            self.job = self.root.after(self.delay, self.tick)
        except tk.TclError:
            self.alive = False

    def on_motion(self, event):
        self.mouse = (event.x, event.y)

    def reset(self):
        """Clear the canvas, rebuild all layouts and go back to step 1."""
        self.canvas.delete("all")
        self.frame = 0
        self.band_q = [0] * BG_BANDS
        self.bg_ids, self.twinkles, self.inf_letters = [], [], []
        self.sig_n = 0
        self.fades = []              # [item, target_rgb, frame]
        self.heart_items = []        # (item, rgb) for the fade-out
        self.hover_words = []        # dicts used by the magnifier
        self.phase = "outline"
        self.budget = 0.0
        self.index = 0
        self.counter = 0

        self.inf_words, self.inf_path = self.build_infinity() if INFINITY_ENABLED else ([], [])
        self.lobe = self.make_region(self.inf_path) if self.inf_path else None
        self.outline_words, self.interior_words = self.build_words()
        self.fill_words = self.build_fill()
        self.bg_px, self.bg_items = self.build_background()
        self.bg_font = self.fonts.get(self.bg_px)
        self.make_signature()

    # ---- layout: heart words ----------------------------------------------
    @staticmethod
    def intersect(a, b):
        """Intersection of two lists of (start, end) spans."""
        out = []
        for a0, a1 in a:
            for b0, b1 in b:
                lo, hi = max(a0, b0), min(a1, b1)
                if hi > lo:
                    out.append((lo, hi))
        return out

    def safe_spans(self, region, cy, h, pad):
        """x-spans where a text row of height h centred on cy is fully inside the heart."""
        spans = None
        for fy in (-0.5, -0.25, 0, 0.25, 0.5):
            iv = [(a + pad, b - pad) for a, b in region.intervals(cy + fy * h) if b - a > 2 * pad]
            spans = iv if spans is None else self.intersect(spans, iv)
        return spans

    @staticmethod
    def fill_span(x0, x1, font, px):
        """Pick words that fill [x0, x1] as fully as possible; returns [(text, cx, width)]."""
        length = x1 - x0
        gap_min = 0.45 * px
        best = None
        for _ in range(12):                                   # random tries, keep the tightest
            picked, used = [], 0.0
            for text in random.sample(PHRASES, len(PHRASES)):
                w = font.measure(text)
                need = w + (gap_min if picked else 0)
                if used + need <= length:
                    picked.append((text, w))
                    used += need
            if picked and (best is None or used > best[0]):
                best = (used, picked)
        if best is None:
            return []
        used, picked = best
        n = len(picked)
        gap = gap_min
        if n > 1:                                             # justify so edge words touch the edge
            gap = min(gap_min + (length - used) / (n - 1), 2.2 * px)
        total = sum(w for _, w in picked) + gap * (n - 1)
        x = x0 + (length - total) / 2
        out = []
        for text, w in picked:
            out.append((text, x + w / 2, w))
            x += w + gap
        return out

    def rows_in(self, region, pad):
        """Horizontal justified rows of words filling `region` (heart or infinity loops)."""
        H = self.H
        steps = 4
        sizes = [round(H * (WORD_SIZE_MIN + (WORD_SIZE_MAX - WORD_SIZE_MIN) * i / (steps - 1)))
                 for i in range(steps)]
        small = [round(H * 0.013), round(H * 0.011)]        # only used where a span is narrow

        words = []
        y = region.top
        while y < region.bottom:
            px = random.choice(sizes)                         # one size per row keeps rows tidy
            h = self.fonts.get(px).metrics("linespace")
            cy = y + h / 2
            for x0, x1 in self.safe_spans(region, cy, h, pad):
                for trial in [px] + small:
                    font = self.fonts.get(trial)
                    row = self.fill_span(x0, x1, font, trial)
                    if row:
                        for text, cx, w in row:
                            if region.box_inside(cx, cy, w / 2, h / 2):          # final safety check
                                words.append({"text": text, "x": cx, "y": cy, "px": trial,
                                              "w": w, "h": h,
                                              "color": random.choice(WORD_COLORS)})
                        break
            y += h * 1.05
        return words

    @staticmethod
    def make_region(pts):
        """Polygon region (same point-in-polygon helpers as the heart) from a point list."""
        region = Heart.__new__(Heart)
        region.pts, region.n = pts, len(pts)
        region.top, region.bottom = min(p[1] for p in pts), max(p[1] for p in pts)
        region._build_scanlines()
        return region

    def build_fill(self):
        """Words inside the two loops of the infinity sign, kept clear of the sign itself."""
        if not self.lobe:
            return []
        words = self.rows_in(self.lobe, max(2.0, EDGE_PAD_RATIO * self.H))
        clear = 0.6 * self.inf_h
        keep = []
        for wd in words:
            x0, x1 = wd["x"] - wd["w"] / 2, wd["x"] + wd["w"] / 2
            y0, y1 = wd["y"] - wd["h"] / 2, wd["y"] + wd["h"] / 2
            if all(math.hypot(max(x0 - ox, 0, ox - x1), max(y0 - oy, 0, oy - y1)) > clear
                   for ox, oy in self.inf_path):
                keep.append(wd)
        keep.sort(key=lambda wd: wd["y"])                         # top to bottom
        return keep

    def build_words(self):
        """Horizontal words inside the heart, split into outline words and inner words."""
        heart, H = self.heart, self.H
        pad = max(2.0, EDGE_PAD_RATIO * H)
        words = self.rows_in(heart, pad)

        # Keep the infinity sign clear: drop heart words that touch its band.
        if self.inf_path:
            clear = 0.9 * self.inf_h
            kept = []
            for wd in words:
                x0, x1 = wd["x"] - wd["w"] / 2, wd["x"] + wd["w"] / 2
                y0, y1 = wd["y"] - wd["h"] / 2, wd["y"] + wd["h"] / 2
                if (all(math.hypot(max(x0 - ox, 0, ox - x1), max(y0 - oy, 0, oy - y1)) > clear
                        for ox, oy in self.inf_path)
                        and not self.lobe.box_touches(wd["x"], wd["y"], wd["w"] / 2, wd["h"] / 2)):
                    kept.append(wd)
            words = kept

        # Depth = distance from the word's box to the heart edge; arc = where along the edge.
        for wd in words:
            x0, x1 = wd["x"] - wd["w"] / 2, wd["x"] + wd["w"] / 2
            y0, y1 = wd["y"] - wd["h"] / 2, wd["y"] + wd["h"] / 2
            best, arc = 1e9, 0.0
            for i in range(0, heart.n, 2):
                ox, oy = heart.pts[i]
                d = math.hypot(max(x0 - ox, 0, ox - x1), max(y0 - oy, 0, oy - y1))
                if d < best:
                    best, arc = d, heart.cum[i]
            wd["depth"], wd["arc"] = best, arc

        band = OUTLINE_BAND_RATIO * H
        outline = sorted((w for w in words if w["depth"] <= band), key=lambda w: w["arc"])
        inner = sorted((w for w in words if w["depth"] > band),
                       key=lambda w: (int(w["depth"] // band), w["arc"]))   # ring by ring, inwards
        return outline, inner

    # ---- layout: infinity sign --------------------------------------------
    def build_infinity(self):
        """Tilted lemniscate written in curved text: every letter sits on the curve."""
        heart, W, H = self.heart, self.W, self.H
        n_path = 800
        xs = [p[0] for p in heart.pts]
        cx0, cy0 = W / 2, (heart.top + heart.bottom) / 2 - 0.03 * H
        a = INFINITY_WIDTH_RATIO * (max(xs) - min(xs))
        px = round(H * INFINITY_SIZE_RATIO)
        tilt = math.radians(INFINITY_TILT)

        for _ in range(40):
            font = self.fonts.get(px)
            h = font.metrics("linespace")
            gap = 0.5 * px

            # Lemniscate polyline (tilted) with cumulative arc length; starts at a tip.
            pts = []
            for i in range(n_path):
                t = 2 * math.pi * i / n_path
                d = 1 + math.sin(t) ** 2
                x, y = a * math.cos(t) / d, a * math.sin(t) * math.cos(t) / d
                pts.append((cx0 + x * math.cos(tilt) - y * math.sin(tilt),
                            cy0 - (x * math.sin(tilt) + y * math.cos(tilt))))
            cum = [0.0]
            for i in range(n_path):
                q, r = pts[i], pts[(i + 1) % n_path]
                cum.append(cum[-1] + math.hypot(r[0] - q[0], r[1] - q[1]))
            total, cross2 = cum[-1], cum[3 * n_path // 4]

            def at(s):
                s = min(max(s, 0.0), total - 1e-6)
                i = min(bisect.bisect_right(cum, s) - 1, n_path - 1)
                f = (s - cum[i]) / ((cum[i + 1] - cum[i]) or 1.0)
                q, r = pts[i], pts[(i + 1) % n_path]
                return q[0] + (r[0] - q[0]) * f, q[1] + (r[1] - q[1]) * f

            def width(t):
                return sum(font.measure(c) for c in t)

            words, s, k = [], 0.0, 0
            while True:
                text = INFINITY_WORDS[k % len(INFINITY_WORDS)]
                k += 1
                w = width(text)
                lo, hi = cross2 - h, cross2 + h                  # keep 2nd strand clear of the 1st
                if s < hi and s + w > lo:
                    fits = [t2 for t2 in INFINITY_WORDS if s + width(t2) <= lo]
                    if fits:
                        used = {wd["text"] for wd in words}
                        fresh = [t2 for t2 in fits if t2 not in used and t2 != text]
                        k -= 1                                    # try the skipped language next
                        text = max(fresh or fits, key=width)
                        w = width(text)
                    else:
                        s = hi
                if s + w > total - 0.5 * h:
                    break
                p1, p2 = at(s), at(s + w)
                flip = abs(math.degrees(math.atan2(-(p2[1] - p1[1]), p2[0] - p1[0]))) > 90
                order = text[::-1] if flip else text             # keep words readable, not upside down
                chars, pos = [], s
                for ch in order:
                    cw = font.measure(ch)
                    q1, q2, qm = at(pos), at(pos + cw), at(pos + cw / 2)
                    ang = math.degrees(math.atan2(-(q2[1] - q1[1]), q2[0] - q1[0])) + (180 if flip else 0)
                    chars.append({"text": ch, "x": qm[0], "y": qm[1], "angle": ang})
                    pos += cw
                words.append({"text": text, "chars": chars, "px": px, "color": INFINITY_COLOR})
                s += w + gap

            on_screen = all(h < c["x"] < W - h and h < c["y"] < H - h
                            for wd in words for c in wd["chars"])
            if not on_screen:
                a *= 0.95                                         # keep the sign on the screen
            elif {wd["text"] for wd in words} < set(INFINITY_WORDS):
                px = max(10, round(px * 0.93))                    # every language must fit
            else:
                self.inf_h = h
                return words, pts
        return [], []

    # ---- layout: background ----------------------------------------------
    def build_background(self):
        """Staggered rows of small text everywhere except in/near the heart."""
        heart, W, H = self.heart, self.W, self.H
        gap = BACKGROUND_HEART_GAP * H
        ratio = BACKGROUND_FONT_RATIO
        while True:
            px = max(BACKGROUND_MIN_PX, round(H * ratio))
            font = self.fonts.get(px)
            w = font.measure(BACKGROUND_TEXT)
            h = font.metrics("linespace")
            step_x = w + 0.4 * px
            items, row, y = [], 0, h / 2
            while y - h / 2 < H:
                x = w / 2 + (step_x / 2 if row % 2 else 0)     # stagger odd rows
                while x + w / 2 <= W:
                    if not heart.box_touches(x, y, w / 2 + gap, h / 2 + gap):
                        items.append((x, y))
                    x += step_x
                y += h
                row += 1
            if len(items) >= BACKGROUND_MIN_COUNT or px <= BACKGROUND_MIN_PX:
                return px, items
            ratio *= 0.93                                       # try a smaller font

    # ---- drawing ----------------------------------------------------------
    def add_heart_word(self, wd):
        """Create one heart word (once) and start its fade-in."""
        item = self.canvas.create_text(wd["x"], wd["y"], text=wd["text"],
                                       font=self.fonts.get(wd["px"]), fill=CANVAS_COLOR,
                                       anchor="center")
        rgb = hex_to_rgb(wd["color"])
        self.fades.append([item, rgb, 0])
        self.heart_items.append((item, rgb))
        self.hover_words.append({"item": item, "x": wd["x"], "y": wd["y"],
                                 "px": wd["px"], "on": False})

    def add_infinity_word(self, wd):
        """Create the letters of one infinity word (each rotated along the curve), with a glow."""
        rgb = hex_to_rgb(wd["color"])
        glow_rgb = hex_to_rgb(SIGN_GLOW_COLOR)
        for c in wd["chars"]:
            kw = {"angle": c["angle"]} if self.can_rotate else {}
            glow = self.canvas.create_text(c["x"], c["y"], text=c["text"],
                                           font=self.fonts.get(wd["px"] + 4), fill=CANVAS_COLOR,
                                           anchor="center", **kw)
            item = self.canvas.create_text(c["x"], c["y"], text=c["text"],
                                           font=self.fonts.get(wd["px"]), fill=CANVAS_COLOR,
                                           anchor="center", **kw)
            for it, col in ((glow, glow_rgb), (item, rgb)):
                self.fades.append([it, col, 0])
                self.heart_items.append((it, col))
            self.inf_letters.append((item, glow, rgb, glow_rgb))

    def make_signature(self):
        """Empty text items for the name and code at the lower left (typed in later)."""
        self.sig = []
        if not SIGNATURE_ENABLED:
            return
        W, H = self.W, self.H
        x, bottom = 0.03 * W, H - 0.035 * H
        for scale in (1.0, 0.85, 0.72, 0.6):                      # shrink until it clears the sign
            nf = self.fonts.get(round(H * 0.030 * scale))
            cf = self.fonts.mono(round(H * 0.018 * scale))
            name_h = nf.metrics("linespace")
            code_h = cf.metrics("linespace") * len(SIGNATURE_CODE)
            top = bottom - name_h - 0.012 * H - code_h
            right = x + max(nf.measure(NAME_TEXT), max(cf.measure(t) for t in SIGNATURE_CODE))
            pad = 0.03 * H
            if not any(x - pad < c["x"] < right + pad and top - pad < c["y"] < bottom + pad
                       for wd in self.inf_words for c in wd["chars"]):
                break
        specs = ((NAME_TEXT, nf, NAME_COLOR, bottom - name_h),
                 ("\n".join(SIGNATURE_CODE), cf, CODE_COLOR, top))
        for text, font, colour, y in specs:
            item = self.canvas.create_text(x, y, text="", font=font, fill=colour,
                                           anchor="nw", justify="left")
            self.sig.append((item, text))
            self.heart_items.append((item, hex_to_rgb(colour)))

    def type_signature(self):
        """Typewriter effect: name first, then the code lines."""
        self.sig_n += self.take(SIGNATURE_CHARS_PER_FRAME)
        used, total = self.sig_n, 0
        for item, text in self.sig:
            self.canvas.itemconfigure(item, text=text[:max(0, used)])
            used -= len(text)
            total += len(text)
        return self.sig_n >= total

    # ---- shimmer ----------------------------------------------------------
    def shimmer_sign(self):
        """A bright light that travels along the infinity letters and their glow."""
        letters = self.inf_letters
        if not letters:
            return
        pos = (self.frame * SIGN_SHIMMER_SPEED) % (len(letters) + 40) - 10
        lo, hi = max(0, int(pos) - 10), min(len(letters), int(pos) + 11)
        for i in range(lo, hi):
            t = max(0.0, 1 - abs(i - pos) / 6.0)
            item, glow, rgb, glow_rgb = letters[i]
            self.canvas.itemconfigure(item, fill=rgb_to_hex(mix(rgb, (255, 255, 255), t)))
            self.canvas.itemconfigure(glow, fill=rgb_to_hex(mix(glow_rgb, (255, 214, 90), t)))

    def shimmer_bg(self):
        """A diagonal light sweeps over the dim background text, plus a few twinkles."""
        base, peak = hex_to_rgb(BACKGROUND_COLOR), hex_to_rgb(BG_SHIMMER_COLOR)
        pos = (self.frame * BG_SHIMMER_SPEED) % (BG_BANDS + 16) - 6
        for b in range(BG_BANDS):
            q = round(max(0.0, 1 - abs(b - pos) / 4.0) * 8)
            if q != self.band_q[b]:
                self.band_q[b] = q
                self.canvas.itemconfigure("band%d" % b, fill=rgb_to_hex(mix(base, peak, q / 8)))
        while self.twinkles and self.twinkles[0][0] <= self.frame:      # end old twinkles
            _, item, b = self.twinkles.pop(0)
            self.canvas.itemconfigure(item, fill=rgb_to_hex(mix(base, peak, self.band_q[b] / 8)))
        for _ in range(BG_TWINKLES_PER_FRAME):
            item, b = random.choice(self.bg_ids)
            self.canvas.itemconfigure(item, fill=rgb_to_hex(mix(peak, (255, 120, 110), 0.5)))
            self.twinkles.append((self.frame + 10, item, b))

    def advance_fades(self):
        """Move every fading word one step towards its final colour."""
        remaining = []
        for item, rgb, k in self.fades:
            k += 1
            self.canvas.itemconfigure(item, fill=rgb_to_hex(mix(BLACK, rgb, k / FADE_IN_FRAMES)))
            if k < FADE_IN_FRAMES:
                remaining.append([item, rgb, k])
        self.fades = remaining

    def take(self, rate):
        """How many whole items to reveal this frame for a (fractional) rate."""
        self.budget += rate
        n = int(self.budget)
        self.budget -= n
        return n

    # ---- hover magnifier --------------------------------------------------
    def update_hover(self):
        """Grow and push apart heart words near the mouse (background untouched)."""
        if not HOVER_ENABLED or not self.hover_words:
            return
        mouse = self.mouse if self.phase != "fadeout" else None
        radius = self.H * HOVER_RADIUS_RATIO
        for e in self.hover_words:
            f = 0.0
            if mouse is not None:
                dx, dy = e["x"] - mouse[0], e["y"] - mouse[1]
                d = math.hypot(dx, dy)
                if d < radius:
                    f = (1 - d / radius) ** 2
            if f > 0.01:
                k = 1 + HOVER_PUSH * f
                state = (round(e["px"] * (1 + (HOVER_MAX_SCALE - 1) * f)),
                         round(mouse[0] + dx * k), round(mouse[1] + dy * k))
                if e.get("state") != state:
                    self.canvas.itemconfigure(e["item"], font=self.fonts.get(state[0]))
                    self.canvas.coords(e["item"], state[1], state[2])
                    if f > 0.3:
                        self.canvas.tag_raise(e["item"])
                    e["state"] = state
                e["on"] = True
            elif e["on"]:                                       # back to normal
                self.canvas.itemconfigure(e["item"], font=self.fonts.get(e["px"]))
                self.canvas.coords(e["item"], e["x"], e["y"])
                e["on"] = False
                e["state"] = None

    # ---- main loop --------------------------------------------------------
    def tick(self):
        self.job = None
        if not self.alive:
            return
        try:
            self.step()
        except tk.TclError:              # window was closed while drawing
            self.alive = False
            return
        if self.alive and self.job is None:
            self.job = self.root.after(self.delay, self.tick)

    def step(self):
        """One animation frame."""
        self.frame += 1
        self.advance_fades()
        self.update_hover()

        if self.phase == "outline":
            for _ in range(self.take(OUTLINE_PER_FRAME)):
                if self.index < len(self.outline_words):
                    self.add_heart_word(self.outline_words[self.index])
                    self.index += 1
            if self.index >= len(self.outline_words):
                self.phase, self.index, self.budget = "interior", 0, 0.0

        elif self.phase == "interior":
            for _ in range(self.take(INTERIOR_PER_FRAME)):
                if self.index < len(self.interior_words):
                    self.add_heart_word(self.interior_words[self.index])
                    self.index += 1
            if self.index >= len(self.interior_words):
                self.phase, self.index, self.budget = "infinity", 0, 0.0

        elif self.phase == "infinity":
            for _ in range(self.take(INFINITY_PER_FRAME)):
                if self.index < len(self.inf_words):
                    self.add_infinity_word(self.inf_words[self.index])
                    self.index += 1
            if self.index >= len(self.inf_words):
                self.phase, self.index, self.budget = "infill", 0, 0.0

        elif self.phase == "infill":
            for _ in range(self.take(INTERIOR_PER_FRAME)):
                if self.index < len(self.fill_words):
                    self.add_heart_word(self.fill_words[self.index])
                    self.index += 1
            if self.index >= len(self.fill_words):
                self.phase, self.index, self.budget = "background", 0, 0.0

        elif self.phase == "background":
            end = min(self.index + BACKGROUND_PER_FRAME, len(self.bg_items))
            for x, y in self.bg_items[self.index:end]:
                b = min(BG_BANDS - 1, int((x + 0.6 * y) / (self.W + 0.6 * self.H) * BG_BANDS))
                item = self.canvas.create_text(x, y, text=BACKGROUND_TEXT, font=self.bg_font,
                                               fill=BACKGROUND_COLOR, tags=("bg", "band%d" % b))
                self.bg_ids.append((item, b))
            self.index = end
            if self.index >= len(self.bg_items):
                self.phase, self.counter, self.budget = "signature", 0, 0.0

        elif self.phase == "signature":
            if not self.sig or self.type_signature():
                self.phase, self.counter = "hold", 0

        elif self.phase == "hold":
            self.counter += 1
            if LOOP and self.counter >= HOLD_SECONDS * FPS:
                self.phase, self.counter = "fadeout", 0

        if SHIMMER_ENABLED:
            if self.phase in ("background", "signature", "hold"):
                self.shimmer_sign()
            if self.phase in ("signature", "hold") and self.bg_ids:
                self.shimmer_bg()

        if self.phase == "fadeout":
            self.counter += 1
            f = max(0.0, 1 - self.counter / FADE_OUT_FRAMES)
            self.canvas.itemconfigure("bg", fill=rgb_to_hex(mix(BLACK, hex_to_rgb(BACKGROUND_COLOR), f)))
            for item, rgb in self.heart_items:
                self.canvas.itemconfigure(item, fill=rgb_to_hex(mix(BLACK, rgb, f)))
            if self.counter >= FADE_OUT_FRAMES:
                self.reset()                                    # play again


# =============================================================================
def main():
    root = tk.Tk()
    root.configure(bg=CANVAS_COLOR)
    root.attributes("-fullscreen", True)
    root.update()
    width, height = root.winfo_screenwidth(), root.winfo_screenheight()
    app = HeartApp(root, width, height)
    root.focus_force()
    app.start()
    root.mainloop()


if __name__ == "__main__":
    main()