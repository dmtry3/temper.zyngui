#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""Temper Touch Widget for Zynthian (ZynthianTouchWidget)."""

import math
import re

from zyngui.zynthian_widget_touch import (
    TouchSection,
    TouchSubpage,
    ZynthianTouchWidget,
    mix_hex,
    set_zctrl_norm,
    zctrl_norm,
)

MULTI_INSTANCE = True


def _norm_key(name):
    return re.sub(r"[^a-z0-9]+", "_", str(name or "").strip().lower()).strip("_")


class zynthian_widget_temper(ZynthianTouchWidget):
    """Temper bespoke workstation widget built on ZynthianTouchWidget."""

    MULTI_INSTANCE = True
    SHOW_ENCODER_BADGES = False
    SLIDER_CAP_STYLE = "rect"
    short_bold_cuias = ("arrow_up", "arrow_down")

    PLUGIN_TITLE = 'Temper'
    VIZ_KIND = 'temper'
    ACCENT = '#f76707'
    HEADER_PILLS = []
    XY_SPEC = ('Tone', 'cutoff', 'resonance')
    SECTION_SPECS = [('Drive', '#f76707', [('Phase', ['drive', 'saturation', 'curve', 'feedback'])]), ('Tone', '#4dabf7', [('Filter', ['cutoff', 'resonance', 'level', 'drive'])])]
    WATCH_KEYS = ['drive', 'saturation', 'curve', 'feedback', 'cutoff', 'resonance']

    def __init__(self, parent):
        super().__init__(parent)
        self._ctrl_by_sym = {}
        self._ctrl_by_norm = {}
        self._drag_xy = None
        self.pal.update({
            "bg": "#13171e",
            "panel": "#1e2430",
            "panel_hi": "#2a3242",
            "bevel": "#3e485c",
            "lcd": "#0b0f15",
            "border": "#333d50",
            "border_hi": "#5a6882",
            "cap": "#3b4558",
            "cap_hi": "#9caac0",
            "grid": "#1d2430",
            "track": "#12161d",
            "accent": self.ACCENT,
            "text": "#eef3fa",
            "text_sub": "#c0cad8",
            "dim": "#8593a8",
        })
        try:
            self.widget_canvas.configure(bg=self.pal["bg"])
        except Exception:
            pass

    def font(self, size, bold=False):
        return self.fit_font("", 0, size, bold=bold)

    def on_processor_changed(self, processor):
        self._ctrl_by_sym = {}
        self._ctrl_by_norm = {}
        if not processor:
            return
        cdict = getattr(processor, "controllers_dict", None) or {}
        for sym, z in cdict.items():
            if z is None:
                continue
            self._ctrl_by_sym[sym] = z
            for raw in (sym, getattr(z, "symbol", None), getattr(z, "name", None), getattr(z, "short_name", None)):
                if raw:
                    nk = _norm_key(raw)
                    if nk:
                        self._ctrl_by_norm.setdefault(nk, z)

    def _get(self, key):
        if not self.processor:
            return None
        z = self._ctrl_by_sym.get(key)
        if z is not None:
            return z
        return self._ctrl_by_norm.get(_norm_key(key))

    def _norm(self, key, default=0.5):
        z = self._get(key)
        return zctrl_norm(z) if z is not None else default

    def build_sections(self):
        if not self._ctrl_by_sym and self.processor:
            self.on_processor_changed(self.processor)
        sections = []
        for sec_title, sec_accent, sub_specs in self.SECTION_SPECS:
            subpages = []
            for sub_title, keys in sub_specs:
                ctrls = [self._get(k) for k in keys if self._get(k) is not None]
                if ctrls:
                    subpages.append(TouchSubpage(sub_title, ctrls[:4]))
            if subpages:
                sections.append(TouchSection(sec_title, sec_accent, subpages))
        if not sections and self._ctrl_by_sym:
            all_c = list(self._ctrl_by_sym.values())[:12]
            sections.append(TouchSection("Main", self.ACCENT, [TouchSubpage("Main", all_c[:4])]))
        return sections

    def state_snapshot(self):
        sec_idx = self.active_section_idx
        sub_idx = self.active_subpage_idx
        watched = []
        if 0 <= sec_idx < len(self._sections):
            sec = self._sections[sec_idx]
            if 0 <= sub_idx < len(sec.subpages):
                for z in sec.subpages[sub_idx].controls:
                    watched.append((getattr(z, "symbol", ""), round(zctrl_norm(z), 4)))
        for k in self.WATCH_KEYS:
            z = self._get(k)
            if z is not None:
                watched.append((k, round(zctrl_norm(z), 4)))
        return (sec_idx, sub_idx, self.width, self.height, tuple(watched))

    def draw_custom_body(self, rx0, ry0, rx1, ry1):
        c = self.widget_canvas
        if not self._sections or self.active_section_idx >= len(self._sections):
            return
        section = self._sections[self.active_section_idx]
        if not section.subpages or self.active_subpage_idx >= len(section.subpages):
            return
        subpage = section.subpages[self.active_subpage_idx]
        w, h = rx1 - rx0, ry1 - ry0
        if w < 80 or h < 60:
            return
        accent = section.accent or self.ACCENT
        pad = max(4, int(min(w, h) * 0.02))
        body_y0 = ry0 + pad

        # Optional subpage bar + header LED toggle pills
        has_bar = (len(section.subpages) > 1) or bool(self.HEADER_PILLS)
        if has_bar and (ry1 - body_y0) > 90:
            sb_h = max(21, min(25, int(h * 0.09)))
            right_x = rx1 - pad
            pw = 48
            for lbl, sym, col in reversed(self.HEADER_PILLS):
                z = self._get(sym)
                if z is not None:
                    self.draw_led_pill(right_x - pw, body_y0, right_x, body_y0 + sb_h, lbl, zctrl_norm(z) >= 0.5, col, "toggle", z)
                    right_x -= pw + 4
            if len(section.subpages) > 1 and right_x - (rx0 + pad) > 56:
                self.draw_subpage_bar(rx0 + pad, body_y0, right_x - 2, body_y0 + sb_h)
            else:
                c.create_text(rx0 + pad + 4, body_y0 + sb_h * 0.5, text=f"{self.PLUGIN_TITLE} · {section.title}",
                              anchor="w", fill=self.pal["text_sub"], font=self.font(10, bold=True))
            body_y0 += sb_h + pad

        body_h = ry1 - pad - body_y0
        if body_h < 44:
            return
        viz_h = max(50, int(body_h * 0.46))
        vx0, vy0, vx1, vy1 = rx0 + pad, body_y0, rx1 - pad, body_y0 + viz_h
        self.draw_rounded_rect(vx0, vy0, vx1, vy1, radius=8, fill=self.pal["lcd"], outline=self.pal["border"])
        self._draw_viz(c, vx0 + 8, vy0 + 6, vx1 - 8, vy1 - 6, section.title, subpage.title, accent)

        cy0, cy1 = vy1 + pad, ry1 - pad
        if cy1 - cy0 >= 32 and subpage.controls:
            self.draw_control_grid(rx0 + pad, cy0, rx1 - pad, cy1, zctrls=subpage.controls, accent=accent)

    def _draw_viz(self, c, x0, y0, x1, y1, sec_title, sub_title, accent):
        w, h = x1 - x0, y1 - y0
        if w < 40 or h < 24:
            return
        mid_y = y0 + h * 0.52
        c.create_line(x0, mid_y, x1, mid_y, fill=self.pal["grid"], width=1)

        if self.XY_SPEC and sec_title == self.XY_SPEC[0]:
            _, kx, ky = self.XY_SPEC
            cut = self._norm(kx, 0.65)
            res = self._norm(ky, 0.25)
            pts = []
            for i in range(41):
                t = i / 40.0
                slope = 1.0 / (1.0 + math.exp((t - cut) * 14.0))
                peak = res * 0.65 * math.exp(-((t - cut) / 0.065) ** 2)
                pts.extend([x0 + t * w, y1 - 4 - max(0.04, min(1.0, slope * 0.68 + peak)) * (h - 10)])
            c.create_line(*pts, fill=accent, width=2, smooth=True)
            hx, hy = x0 + cut * w, y1 - 4 - min(1.0, 0.34 + res * 0.62) * (h - 10)
            c.create_oval(hx - 6, hy - 6, hx + 6, hy + 6, fill=accent, outline="#ffffff", width=1)
            self.add_hitbox(x0, y0, x1, y1, "fx_xy", (kx, ky, x0, y0, x1, y1))
            c.create_text(x0 + 4, y0 + 2, text=f"{self.PLUGIN_TITLE} Filter (Drag Cutoff × Q)", anchor="nw", fill=self.pal["dim"], font=self.font(9, bold=True))
            return

        if self.VIZ_KIND == "tape":
            if sec_title == "W&F":
                wr, wd = self._norm("wow_rate", 0.25), self._norm("wow_depth", 0.3)
                fr, fd = self._norm("flutter_rate", 0.5), self._norm("flutter_depth", 0.2)
                pts = []
                for i in range(61):
                    t = i / 60.0
                    y = wd * 0.6 * math.sin(t * (1.5 + wr * 3.0) * 2.0 * math.pi) + fd * 0.4 * math.sin(t * (6.0 + fr * 10.0) * 2.0 * math.pi)
                    pts.extend([x0 + t * w, mid_y - y * (h * 0.42)])
                c.create_line(*pts, fill=accent, width=2, smooth=True)
                c.create_text(x0 + 4, y0 + 2, text="Tape Wow & Flutter Pitch Drift", anchor="nw", fill=self.pal["dim"], font=self.font(9, bold=True))
                return
            drv = 1.0 + self._norm("tape_drive", 0.5) * 4.5
            sat = 0.2 + self._norm("tape_saturation", 0.5) * 0.8
            bias = (self._norm("tape_bias", 0.5) - 0.5) * 0.35
            upper, lower = [], []
            for i in range(37):
                t = (i / 18.0) - 1.0
                xx = x0 + (i / 36.0) * w
                yu = math.tanh((t + 0.14 * sat + bias) * drv) / max(0.01, math.tanh(drv))
                yl = math.tanh((t - 0.14 * sat + bias) * drv) / max(0.01, math.tanh(drv))
                upper.extend([xx, mid_y - yu * (h * 0.40)])
                lower.extend([xx, mid_y - yl * (h * 0.40)])
            c.create_line(*upper, fill=accent, width=2, smooth=True)
            c.create_line(*lower, fill=mix_hex(self.pal["lcd"], accent, 0.55), width=2, smooth=True)
            c.create_text(x0 + 4, y0 + 2, text="Analog Tape Hysteresis Loop", anchor="nw", fill=self.pal["dim"], font=self.font(9, bold=True))
        elif self.VIZ_KIND in ("aether", "shimmer"):
            dec = 0.2 + self._norm("late_delay_line_feedback", self._norm("decay", 0.55)) * 0.72
            pre = self._norm("predelay", 0.08) * 0.20
            px = x0 + w * (0.04 + pre)
            c.create_line(x0 + 2, y1 - 3, x0 + 2, y0 + 10, fill="#eef3fa", width=2)
            pts = [px, y1 - 3]
            for i in range(37):
                t = i / 36.0
                pts.extend([px + t * (x1 - px), y1 - 3 - math.exp(-t / max(0.1, dec)) * (h - 14)])
            pts.extend([x1, y1 - 3])
            c.create_polygon(*pts, fill=mix_hex(self.pal["lcd"], accent, 0.30), outline="")
            c.create_line(*pts[2:-2], fill=accent, width=2, smooth=True)
            c.create_text(x0 + 4, y0 + 2, text=f"{self.PLUGIN_TITLE} · {sec_title} IR", anchor="nw", fill=self.pal["dim"], font=self.font(9, bold=True))
        elif self.VIZ_KIND == "delay":
            fb = 0.25 + self._norm("feedback", 0.5) * 0.68
            dt = 0.08 + self._norm("delaytime", 0.35) * 0.14
            t = 0.06
            amp = 0.92
            while t < 0.96 and amp > 0.08:
                xx = x0 + t * w
                c.create_line(xx, y1 - 4, xx, y1 - 4 - amp * (h - 14), fill=accent, width=3)
                t += dt
                amp *= fb
            c.create_text(x0 + 4, y0 + 2, text="Dub Tape Delay Taps", anchor="nw", fill=self.pal["dim"], font=self.font(9, bold=True))
        elif self.VIZ_KIND == "granular":
            gr = int(4 + self._norm("grains", 0.5) * 14)
            dur = 0.06 + self._norm("dur", 0.4) * 0.16
            for i in range(gr):
                gx = x0 + ((i + 0.5) / gr) * (w - 16) + 8
                gh = (0.3 + 0.6 * abs(math.sin(i * 1.7 + 0.5))) * (h * 0.38)
                gw = max(4, dur * w * 0.35)
                c.create_oval(gx - gw, mid_y - gh, gx + gw, mid_y + gh, outline=accent, fill=mix_hex(self.pal["lcd"], accent, 0.22))
            c.create_text(x0 + 4, y0 + 2, text="Argotlunar2 Granular Cloud", anchor="nw", fill=self.pal["dim"], font=self.font(9, bold=True))
        elif self.VIZ_KIND == "temper":
            drv = 1.0 + self._norm("drive", 0.5) * 5.0
            crv = self._norm("curve", 0.5) * 3.0
            pts = []
            for i in range(49):
                t = (i / 24.0) - 1.0
                y = math.tanh(t * drv + crv * 0.35 * math.sin(t * math.pi))
                pts.extend([x0 + (i / 48.0) * w, mid_y - y * (h * 0.40)])
            c.create_line(*pts, fill=accent, width=2, smooth=True)
            c.create_text(x0 + 4, y0 + 2, text="Temper Phase-Distortion Transfer", anchor="nw", fill=self.pal["dim"], font=self.font(9, bold=True))
        else:
            # YK Chorus dual BBD LFO waves
            r1 = 1.5 + self._norm("chorus_1_lfo_rate", 0.35) * 3.5
            r2 = 1.5 + self._norm("chorus_2_lfo_rate", 0.55) * 4.5
            on1 = self._norm("chorus_1_enable", 1.0) >= 0.5
            on2 = self._norm("chorus_2_enable", 0.0) >= 0.5
            for rate, on, col in ((r1, on1, "#38c99a"), (r2, on2, "#4dabf7")):
                pts = [v for i in range(49) for v in (x0 + (i / 48.0) * w, mid_y - math.sin((i / 48.0) * rate * 2.0 * math.pi) * (h * 0.36))]
                c.create_line(*pts, fill=col if on else mix_hex(self.pal["lcd"], col, 0.28), width=2 if on else 1, smooth=True)
            c.create_text(x0 + 4, y0 + 2, text="Juno-60 Dual BBD Chorus LFOs", anchor="nw", fill=self.pal["dim"], font=self.font(9, bold=True))

    def on_custom_press(self, kind, payload, event):
        if kind == "fx_xy":
            self._drag_xy = payload
            self._apply_xy(payload, event.x, event.y)
            return True
        return False

    def on_custom_drag(self, event):
        if self._drag_xy is not None:
            self._apply_xy(self._drag_xy, event.x, event.y)
            return True
        return False

    def on_custom_release(self, event):
        self._drag_xy = None
        return False

    def _apply_xy(self, payload, x, y):
        kx, ky, x0, y0, x1, y1 = payload
        nx = max(0.0, min(1.0, (x - x0) / max(1.0, x1 - x0)))
        ny = max(0.0, min(1.0, 1.0 - (y - y0) / max(1.0, y1 - y0)))
        zx, zy = self._get(kx), self._get(ky)
        if zx is not None:
            set_zctrl_norm(zx, nx)
        if zy is not None:
            set_zctrl_norm(zy, ny)
