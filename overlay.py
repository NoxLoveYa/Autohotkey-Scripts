#!/usr/bin/env python3
"""
Keyboard Overlay — topmost transparent HUD mirroring a real keyboard section.
• Keys light up only while being held down
• Position saved on drag-end, restored on next launch
• Snap-to-centre on X/Y axes with dashed guide line
• Press ESC while focused to quit

Install:  pip install pynput
Run:      python keyboard_overlay.py or double click on the python file
"""

import json
import platform
import tkinter as tk
from pathlib import Path
from pynput import keyboard as kb

# ── Layout ────────────────────────────────────────────────────────────────────
FILL = -1   # key stretches to fill remaining row width

ROWS = [
    [("TAB",   1.5), ("Q",1), ("W",1), ("E",1), ("R",1), ("T",1)],
    [("CAPS",  1.5), ("A",1), ("S",1), ("D",1), ("F",1), ("G",1)],
    [("SHIFT", 1.5), ("Z",1), ("X",1), ("C",1), ("V",1), ("B",1)],
    [("CTRL",  1.5), ("SPACE", FILL)],
]

# ── pynput key → display label ────────────────────────────────────────────────
# Multiple physical keys can share one label (e.g. left/right SHIFT).
# We track by physical key so both must be released before the label dims.
KEY_MAP: dict[kb.Key | kb.KeyCode, str] = {
    kb.Key.tab:       "TAB",
    kb.Key.caps_lock: "CAPS",
    kb.Key.shift_l:   "SHIFT",
    kb.Key.shift_r:   "SHIFT",
    kb.Key.ctrl_l:    "CTRL",
    kb.Key.ctrl_r:    "CTRL",
    kb.Key.space:     "SPACE",
    **{kb.KeyCode.from_char(c): c.upper() for c in "qwertyasdfgzxcvb"},
}

# ── Theming ───────────────────────────────────────────────────────────────────
CHROMA_KEY  = "#010101"
KEY_W       = 52
KEY_H       = 48
GAP         = 6
CORNER      = 10
SNAP_DIST   = 28
GUIDE_COLOR = "#00d4ff"

FONT_REG   = ("Courier New", 13, "bold")
FONT_SMALL = ("Courier New", 10, "bold")

C_BG, C_FG, C_BD, C_HI = "#1a1a2e", "#c8d6e5", "#2e2e50", "#2a2a4a"
A_BG, A_FG, A_BD, A_HI = "#0f3460", "#e94560", "#e94560", "#1a4a7a"

# ── Persistence ───────────────────────────────────────────────────────────────
SAVE_PATH = Path.home() / ".kb_overlay.json"

def load_position():
    try:
        d = json.loads(SAVE_PATH.read_text())
        return int(d["x"]), int(d["y"])
    except Exception:
        return None, None

def save_position(x, y):
    try:
        SAVE_PATH.write_text(json.dumps({"x": x, "y": y}))
    except Exception:
        pass

# ── Canvas helper ─────────────────────────────────────────────────────────────

def rrect(canvas, x1, y1, x2, y2, r, **kw):
    pts = [
        x1+r, y1,   x2-r, y1,
        x2,   y1,   x2,   y1+r,
        x2,   y2-r, x2,   y2,
        x2-r, y2,   x1+r, y2,
        x1,   y2,   x1,   y2-r,
        x1,   y1+r, x1,   y1,
    ]
    return canvas.create_polygon(pts, smooth=True, **kw)

# ── App ───────────────────────────────────────────────────────────────────────

class KeyboardOverlay:
    def __init__(self):
        # Track by physical key object so left+right modifier pairs
        # each need their own release before the label dims.
        self._held: set = set()          # physical pynput key objects
        self.items: dict = {}            # label → {body, stripe, text}
        self._snapping_x = False
        self._snapping_y = False

        self._build_window()
        self._build_guide_window()
        self._draw_all_keys()
        self._start_listener()
        self.root.mainloop()

    # ── Window ────────────────────────────────────────────────────────────────

    def _build_window(self):
        self.root = tk.Tk()
        self.root.title("KB Overlay")
        self.root.resizable(False, False)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)

        self.os = platform.system()
        if self.os == "Windows":
            self.root.config(bg=CHROMA_KEY)
            self.root.attributes("-transparentcolor", CHROMA_KEY)
            self._cbg = CHROMA_KEY
            self._make_click_through(self.root)
        elif self.os == "Darwin":
            self.root.config(bg="systemTransparent")
            self.root.attributes("-transparent", True)
            self._cbg = "systemTransparent"
        else:
            self.root.attributes("-alpha", 0.88)
            self.root.config(bg="#0d0d1a")
            self._cbg = "#0d0d1a"

        cw, ch = self._canvas_size()
        self.canvas = tk.Canvas(
            self.root, width=cw, height=ch,
            bg=self._cbg, highlightthickness=0, bd=0,
        )
        self.canvas.pack()

        self._dx = self._dy = 0
        self.root.bind("<ButtonPress-1>",   self._drag_start)
        self.root.bind("<B1-Motion>",       self._drag_move)
        self.root.bind("<ButtonRelease-1>", self._drag_end)
        self.root.bind("<Button-2>",        lambda e: self._quit())
        self.root.bind("<Escape>",          lambda e: self._quit())

        sx, sy = load_position()
        if sx is None:
            sh = self.root.winfo_screenheight()
            _, ch = self._canvas_size()
            sx, sy = 40, sh - ch - 60
        self.root.geometry(f"+{sx}+{sy}")

    # ── Guide window ──────────────────────────────────────────────────────────

    def _build_guide_window(self):
        self._gw = tk.Toplevel(self.root)
        self._gw.overrideredirect(True)
        self._gw.attributes("-topmost", True)

        self._sw = self.root.winfo_screenwidth()
        self._sh = self.root.winfo_screenheight()
        self._gw.geometry(f"{self._sw}x{self._sh}+0+0")

        if self.os == "Windows":
            self._gw.config(bg=CHROMA_KEY)
            self._gw.attributes("-transparentcolor", CHROMA_KEY)
            self._gw.attributes("-alpha", 0.65)
            self._make_click_through(self._gw)
            gbg = CHROMA_KEY
        elif self.os == "Darwin":
            self._gw.config(bg="black")
            self._gw.attributes("-transparent", True)
            self._gw.attributes("-alpha", 0.45)
            gbg = "black"
        else:
            self._gw.config(bg="black")
            self._gw.attributes("-alpha", 0.40)
            gbg = "black"

        self._gc = tk.Canvas(
            self._gw, width=self._sw, height=self._sh,
            bg=gbg, highlightthickness=0, bd=0,
        )
        self._gc.pack()
        self._guide_h = self._guide_v = None
        self._gw.withdraw()

    def _make_click_through(self, win):
        try:
            import ctypes
            GWL_EXSTYLE       = -20
            WS_EX_TRANSPARENT = 0x00000020
            WS_EX_LAYERED     = 0x00080000
            hwnd  = ctypes.windll.user32.GetParent(win.winfo_id())
            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            ctypes.windll.user32.SetWindowLongW(
                hwnd, GWL_EXSTYLE, style | WS_EX_TRANSPARENT | WS_EX_LAYERED)
        except Exception:
            pass

    # ── Guide lines ───────────────────────────────────────────────────────────

    def _update_guides(self, snap_x: bool, snap_y: bool):
        self._snapping_x = snap_x
        self._snapping_y = snap_y

        if not snap_x and not snap_y:
            self._gw.withdraw()
            return

        self._gw.deiconify()
        self._gw.lift()
        self.root.lift()

        self._gc.delete("guide")
        cx, cy = self._sw // 2, self._sh // 2
        dash = (8, 6)

        if snap_y:
            self._gc.create_line(
                0, cy, self._sw, cy,
                fill=GUIDE_COLOR, width=2, dash=dash, tags="guide")
        if snap_x:
            self._gc.create_line(
                cx, 0, cx, self._sh,
                fill=GUIDE_COLOR, width=2, dash=dash, tags="guide")

    def _hide_guides(self):
        self._snapping_x = self._snapping_y = False
        self._gw.withdraw()

    # ── Layout ───────────────────────────────────────────────────────────────

    def _canvas_size(self):
        pad     = GAP * 2
        ref_w   = int(6.5 * KEY_W) + 5 * GAP   # TAB row width = 368 px
        total_h = len(ROWS) * KEY_H + (len(ROWS) - 1) * GAP
        return ref_w + pad * 2, total_h + pad * 2

    def _key_widths(self, row):
        cw, _      = self._canvas_size()
        inner_w    = cw - GAP * 4
        fixed_px   = sum(int(u * KEY_W) for _, u in row if u != FILL) + (len(row) - 1) * GAP
        fill_count = sum(1 for _, u in row if u == FILL)
        fill_px    = (inner_w - fixed_px) // fill_count if fill_count else 0
        return [fill_px if u == FILL else int(u * KEY_W) for _, u in row]

    # ── Drawing ───────────────────────────────────────────────────────────────

    def _draw_all_keys(self):
        pad = GAP * 2
        cw, ch = self._canvas_size()

        if self.os != "Windows":
            rrect(self.canvas, 2, 2, cw-2, ch-2, 14,
                  fill="#121220", outline="#2e2e50", width=1)

        y = pad
        for row in ROWS:
            x   = pad
            kws = self._key_widths(row)
            for (label, _), kw in zip(row, kws):
                self._draw_key(label, x, y, kw, active=False)
                x += kw + GAP
            y += KEY_H + GAP

    def _draw_key(self, label, x, y, kw, active):
        bg, fg, bd, hi = (A_BG,A_FG,A_BD,A_HI) if active else (C_BG,C_FG,C_BD,C_HI)
        cx   = x + kw // 2
        cy   = y + KEY_H // 2
        font = FONT_SMALL if len(label) > 3 else FONT_REG
        rrect(self.canvas, x+2, y+2, x+kw+2, y+KEY_H+2, CORNER,
              fill="#000000", outline="")
        body   = rrect(self.canvas, x, y, x+kw, y+KEY_H, CORNER,
                       fill=bg, outline=bd, width=2 if active else 1)
        stripe = rrect(self.canvas, x+3, y+3, x+kw-3, y+12, 5,
                       fill=hi, outline="")
        text   = self.canvas.create_text(cx, cy, text=label, fill=fg, font=font)
        self.items[label] = {"body": body, "stripe": stripe, "text": text}

    # ── Key state ────────────────────────────────────────────────────────────

    def _set_state(self, label: str, active: bool):
        if label not in self.items:
            return
        ids = self.items[label]
        bg, fg, bd, hi = (A_BG,A_FG,A_BD,A_HI) if active else (C_BG,C_FG,C_BD,C_HI)
        self.canvas.itemconfig(ids["body"],   fill=bg, outline=bd, width=2 if active else 1)
        self.canvas.itemconfig(ids["stripe"], fill=hi)
        self.canvas.itemconfig(ids["text"],   fill=fg)

    # ── pynput ───────────────────────────────────────────────────────────────

    def _label_active(self, label: str) -> bool:
        """True if at least one physical key mapped to this label is held."""
        return any(KEY_MAP.get(k) == label for k in self._held)

    def _normalize(self, key):
        """
        Normalize a pynput key for KEY_MAP lookup.

        When modifiers (Shift, Ctrl, etc.) are held, pynput changes the
        reported KeyCode: Shift turns 'w' into 'W', Ctrl turns it into a
        control character (vk only). We always want the plain lowercase char.
        """
        if isinstance(key, kb.KeyCode):
            # Try the key as-is first (handles special / dead keys)
            if key in KEY_MAP:
                return key
            # Fall back to a plain lowercase char code
            if key.char is not None:
                normalized = kb.KeyCode.from_char(key.char.lower())
                if normalized in KEY_MAP:
                    return normalized
            # Ctrl-modified keys have vk but no printable char — rebuild from vk
            if key.vk is not None:
                # vk for a-z is 65-90; map to lowercase char
                if 65 <= key.vk <= 90:
                    return kb.KeyCode.from_char(chr(key.vk + 32))
        return key

    def _on_press(self, key):
        resolved = self._normalize(key)
        label = KEY_MAP.get(resolved)
        if label is None:
            return

        was_active = self._label_active(label)
        self._held.add(resolved)
        if not was_active:
            self.root.after(0, self._set_state, label, True)

    def _on_release(self, key):
        resolved = self._normalize(key)
        if resolved not in self._held:
            return

        label = KEY_MAP.get(resolved)
        self._held.discard(resolved)

        if label is None:
            return

        if not self._label_active(label):
            self.root.after(0, self._set_state, label, False)

    def _start_listener(self):
        l = kb.Listener(on_press=self._on_press, on_release=self._on_release)
        l.daemon = True
        l.start()

    # ── Drag ─────────────────────────────────────────────────────────────────

    def _drag_start(self, event):
        self._dx = event.x_root - self.root.winfo_x()
        self._dy = event.y_root - self.root.winfo_y()

    def _drag_move(self, event):
        cw, ch  = self._canvas_size()
        nx      = event.x_root - self._dx
        ny      = event.y_root - self._dy
        cx_snap = (self._sw - cw) // 2
        cy_snap = (self._sh - ch) // 2
        snap_x  = abs(nx - cx_snap) < SNAP_DIST
        snap_y  = abs(ny - cy_snap) < SNAP_DIST
        if snap_x: nx = cx_snap
        if snap_y: ny = cy_snap
        self._update_guides(snap_x, snap_y)
        self.root.geometry(f"+{nx}+{ny}")

    def _drag_end(self, event):
        self._hide_guides()
        save_position(self.root.winfo_x(), self.root.winfo_y())

    # ── Quit ─────────────────────────────────────────────────────────────────

    def _quit(self):
        save_position(self.root.winfo_x(), self.root.winfo_y())
        self.root.destroy()


if __name__ == "__main__":
    KeyboardOverlay()