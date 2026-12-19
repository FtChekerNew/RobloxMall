"""
Lightweight AI motion-graphics edit generator for RobloxMall (Meridian 0.5).
Uses OpenCV + NumPy + Pillow + imageio-ffmpeg (no After Effects / CapCut bloat).

Features:
- Real Obsidian vault "neuron" graph visualizer (reads actual .md notes & [[wikilinks]])
- Beat-synced cuts, zoom punches, RGB chromatic aberration, VHS glitch slices, flash whips
- Kinetic Cyrillic typography (Bahnschrift)
- Synthesized 139 BPM Bb-major / G-minor backing track (matching LOVV66 - "Воскресну снова" tempo/key)
  mixed with real RobloxMall SFX from sounds/*.wav
- Optional --audio <file.mp3> flag to swap in any track with automatic onset beat-syncing!

Output: renders/meridian_edit_139bpm.mp4 (1920x1080 @ 30fps, H.264 + AAC)
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import tempfile
import wave
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\lovv66\Desktop\RobloxMall")
RENDERS = ROOT / "renders"
OBS_DIR = ROOT / "obsidian"
SOUNDS = ROOT / "sounds"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

W, H = 1920, 1080
FPS = 30
SR = 44100


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = [
        r"C:\Windows\Fonts\bahnschrift.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\consolab.ttf",
    ]
    for fp in candidates:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# 1. Real Obsidian Vault Graph Loader + Deterministic Force Layout
# ---------------------------------------------------------------------------
def build_obsidian_graph(vault_dir: Path):
    md_files = sorted(vault_dir.rglob("*.md"))
    notes = {}
    name_to_idx = {}
    for idx, fp in enumerate(md_files):
        rel = fp.relative_to(vault_dir)
        group = rel.parts[0] if len(rel.parts) > 1 else "Root"
        notes[idx] = {
            "id": fp.stem,
            "path": fp,
            "group": group,
            "degree": 0,
        }
        name_to_idx[fp.stem] = idx

    edges = set()
    for idx, info in notes.items():
        txt = info["path"].read_text(encoding="utf-8", errors="ignore")
        for target in re.findall(r"(?<!!)\[\[([^\]]+)\]\]", txt):
            t = target.split("|")[0].split("#")[0].strip()
            j = name_to_idx.get(t)
            if j is not None and j != idx:
                a, b = (idx, j) if idx < j else (j, idx)
                edges.add((a, b))
    edges = sorted(edges)
    for a, b in edges:
        notes[a]["degree"] += 1
        notes[b]["degree"] += 1

    # Color palette per top-level folder (vibrant Obsidian neuron aesthetic)
    palette = {
        "Root": (44, 224, 200),       # teal
        "Systems": (88, 184, 255),    # electric blue
        "World": (255, 172, 72),      # amber
        "References": (255, 108, 96), # coral
        "Assets": (180, 136, 255),    # violet
        "Docs": (110, 231, 183),      # mint
        "QA": (250, 214, 96),         # gold
        "Rooms": (255, 152, 82),      # warm orange
    }
    fallback_cols = [
        (44, 224, 200), (88, 184, 255), (255, 172, 72),
        (180, 136, 255), (255, 108, 96), (110, 231, 183),
    ]
    group_map = {}
    for idx, info in notes.items():
        g = info["group"]
        if g not in group_map:
            group_map[g] = palette.get(g, fallback_cols[len(group_map) % len(fallback_cols)])
        info["color"] = group_map[g]  # RGB

    n = len(notes)
    rng = np.random.default_rng(1986)
    pos = np.zeros((n, 2), dtype=np.float32)
    angles = np.linspace(0, 2 * math.pi, n, endpoint=False)
    radii = 0.25 + 0.55 * rng.random(n)
    pos[:, 0] = np.cos(angles) * radii * 1.45
    pos[:, 1] = np.sin(angles) * radii

    # Force-directed layout (Fruchterman-Reingold style)
    k = 0.28
    for step in range(130):
        temp = 0.08 * (1.0 - step / 140.0)
        disp = np.zeros_like(pos)
        for i in range(n):
            delta = pos[i] - pos
            dist = np.sqrt((delta ** 2).sum(axis=1)) + 1e-4
            dist[i] = 1e6
            rep = (k * k) / dist
            disp[i] += ((delta / dist[:, None]) * rep[:, None]).sum(axis=0)
        for a, b in edges:
            d = pos[a] - pos[b]
            dist = float(np.linalg.norm(d)) + 1e-4
            att = (dist * dist) / (k * 1.8)
            force = (d / dist) * att * 0.45
            disp[a] -= force
            disp[b] += force
        # Gentle gravity toward center so constellations stay tight
        disp -= pos * 0.045
        lens = np.sqrt((disp ** 2).sum(axis=1)) + 1e-5
        move = disp / lens[:, None] * np.minimum(lens, temp)[:, None]
        pos += move

    # Normalize nicely inside [-1, 1] x [-1, 1]
    pos -= pos.mean(axis=0)
    span = np.max(np.abs(pos), axis=0) + 1e-4
    pos[:, 0] /= span[0]
    pos[:, 1] /= span[1]

    print(f"[GRAPH] {n} Obsidian notes, {len(edges)} real wikilink synapses")
    return notes, edges, pos


def render_neuron_frame(
    notes, edges, pos, t: float, beat_phase: float, beat_idx: int,
    zoom: float = 1.0, rot: float = 0.0, reveal: float = 1.0, show_labels: bool = True,
    font_sm: ImageFont.FreeTypeFont = None,
) -> np.ndarray:
    """Returns BGR uint8 frame (H, W, 3) with glowing Obsidian neural network."""
    # Deep obsidian space gradient
    y_idx = np.linspace(-1, 1, H, dtype=np.float32)[:, None]
    x_idx = np.linspace(-1, 1, W, dtype=np.float32)[None, :]
    r2 = x_idx * x_idx + y_idx * y_idx
    bg = np.zeros((H, W, 3), dtype=np.float32)
    pulse = 0.5 + 0.5 * math.exp(-beat_phase * 5.0)
    bg[:, :, 0] = 16 + 18 * np.exp(-r2 * 2.2) * pulse   # B
    bg[:, :, 1] = 11 + 14 * np.exp(-r2 * 2.0)           # G
    bg[:, :, 2] = 8 + 8 * np.exp(-r2 * 2.5)             # R

    # Project 2D -> screen coords with subtle drift & rotation
    ca, sa = math.cos(rot), math.sin(rot)
    rx = pos[:, 0] * ca - pos[:, 1] * sa
    ry = pos[:, 0] * sa + pos[:, 1] * ca
    # Tiny organic float
    phase = np.arange(len(notes)) * 0.73
    rx += np.sin(t * 0.9 + phase) * 0.012
    ry += np.cos(t * 0.8 + phase * 1.1) * 0.012

    sx = (W * 0.5 + rx * (W * 0.39) * zoom).astype(np.int32)
    sy = (H * 0.5 + ry * (H * 0.39) * zoom).astype(np.int32)

    glow = np.zeros((H, W, 3), dtype=np.uint8)
    crisp = np.zeros((H, W, 3), dtype=np.uint8)

    # Reveal edges gradually during intro
    edge_limit = max(1, int(len(edges) * min(1.0, reveal)))
    # Draw edges (synapses)
    for ei in range(edge_limit):
        a, b = edges[ei]
        p1, p2 = (int(sx[a]), int(sy[a])), (int(sx[b]), int(sy[b]))
        col_rgb = notes[a]["color"]
        col_bgr = (col_rgb[2], col_rgb[1], col_rgb[0])
        dim_bgr = (int(col_bgr[0] * 0.38), int(col_bgr[1] * 0.38), int(col_bgr[2] * 0.38))
        cv2.line(crisp, p1, p2, dim_bgr, 1, cv2.LINE_AA)
        # Animated neuron firing signal dot traveling along edge
        if (ei + beat_idx) % 4 == 0:
            u = (t * 1.85 + ei * 0.37) % 1.0
            px = int(p1[0] + (p2[0] - p1[0]) * u)
            py = int(p1[1] + (p2[1] - p1[1]) * u)
            if 0 <= px < W and 0 <= py < H:
                hot = (min(255, col_bgr[0] + 90), min(255, col_bgr[1] + 90), min(255, col_bgr[2] + 90))
                cv2.circle(glow, (px, py), 5, hot, -1, cv2.LINE_AA)
                cv2.circle(crisp, (px, py), 2, (255, 255, 255), -1, cv2.LINE_AA)

    # Draw nodes (neurons)
    node_hit = math.exp(-beat_phase * 6.0)
    top_hubs = sorted(notes.keys(), key=lambda i: notes[i]["degree"], reverse=True)[:12]
    for i, info in notes.items():
        if i > int(len(notes) * min(1.0, reveal * 1.15)):
            continue
        x, y = int(sx[i]), int(sy[i])
        if not (-40 <= x < W + 40 and -40 <= y < H + 40):
            continue
        deg = info["degree"]
        r = int(np.clip(3 + deg * 0.85 + node_hit * (2.5 if i in top_hubs else 0.8), 3, 18))
        rgb = info["color"]
        bgr = (rgb[2], rgb[1], rgb[0])
        cv2.circle(glow, (x, y), int(r * 2.1), bgr, -1, cv2.LINE_AA)
        cv2.circle(crisp, (x, y), r, bgr, -1, cv2.LINE_AA)
        cv2.circle(crisp, (x, y), max(1, r // 2), (255, 255, 255), -1, cv2.LINE_AA)

    # Soft additive Gaussian bloom
    glow_small = cv2.resize(glow, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    glow_blur = cv2.GaussianBlur(glow_small, (0, 0), sigmaX=7.5, sigmaY=7.5)
    glow_big = cv2.resize(glow_blur, (W, H), interpolation=cv2.INTER_LINEAR)

    frame = np.clip(bg + crisp.astype(np.float32) + glow_big.astype(np.float32) * 0.92, 0, 255).astype(np.uint8)

    if show_labels and font_sm is not None and reveal > 0.4:
        pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil, "RGBA")
        alpha = int(min(1.0, (reveal - 0.4) / 0.4) * 215)
        for i in top_hubs:
            x, y = int(sx[i]), int(sy[i])
            if 60 < x < W - 180 and 50 < y < H - 50:
                label = notes[i]["id"]
                draw.text((x + 14, y - 11), label, font=font_sm, fill=(235, 245, 248, alpha))
        frame = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)

    return frame


# ---------------------------------------------------------------------------
# 2. Image Motion + After-Effects-Style VFX Helpers
# ---------------------------------------------------------------------------
def load_cover(path: Path) -> np.ndarray:
    """Loads image resized to cover 1920x1080 with slight zoom headroom."""
    im = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if im is None:
        raise FileNotFoundError(f"Missing render: {path}")
    ih, iw = im.shape[:2]
    scale = max((W * 1.18) / iw, (H * 1.18) / ih)
    nw, nh = int(iw * scale), int(ih * scale)
    im = cv2.resize(im, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
    return im


def ken_burns_crop(img: np.ndarray, zoom: float, pan_x: float = 0.0, pan_y: float = 0.0, roll_deg: float = 0.0) -> np.ndarray:
    ih, iw = img.shape[:2]
    cw = min(iw, int(W / zoom))
    ch = min(ih, int(H / zoom))
    cx = iw * 0.5 + pan_x * (iw - cw) * 0.5
    cy = ih * 0.5 + pan_y * (ih - ch) * 0.5
    x0 = int(np.clip(cx - cw * 0.5, 0, iw - cw))
    y0 = int(np.clip(cy - ch * 0.5, 0, ih - ch))
    crop = img[y0:y0 + ch, x0:x0 + cw]
    out = cv2.resize(crop, (W, H), interpolation=cv2.INTER_LINEAR)
    if abs(roll_deg) > 0.05:
        M = cv2.getRotationMatrix2D((W * 0.5, H * 0.5), roll_deg, 1.03)
        out = cv2.warpAffine(out, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    return out


def apply_vfx(frame: np.ndarray, rgb_split: int = 0, glitch: float = 0.0, flash: float = 0.0, grain: float = 0.0, vignette_mask: np.ndarray = None, rng=None) -> np.ndarray:
    out = frame
    # Chromatic aberration (RGB horizontal split)
    if rgb_split > 0:
        b, g, r = cv2.split(out)
        M_l = np.float32([[1, 0, -rgb_split], [0, 1, 0]])
        M_r = np.float32([[1, 0, rgb_split], [0, 1, 0]])
        b = cv2.warpAffine(b, M_l, (W, H), borderMode=cv2.BORDER_REFLECT)
        r = cv2.warpAffine(r, M_r, (W, H), borderMode=cv2.BORDER_REFLECT)
        out = cv2.merge([b, g, r])

    # Horizontal VHS / beat-drop slice displacement
    if glitch > 0.05 and rng is not None:
        out = out.copy()
        slices = int(4 + glitch * 10)
        for _ in range(slices):
            y0 = int(rng.integers(0, H - 40))
            sh = int(rng.integers(8, 52))
            dx = int(rng.integers(-int(glitch * 70), int(glitch * 70) + 1))
            out[y0:y0 + sh] = np.roll(out[y0:y0 + sh], dx, axis=1)

    # Vignette + subtle film grain + flash whip
    f = out.astype(np.float32)
    if vignette_mask is not None:
        f *= vignette_mask
    if grain > 0 and rng is not None:
        noise = rng.normal(0, grain, (H // 2, W // 2, 1)).astype(np.float32)
        noise = cv2.resize(noise, (W, H), interpolation=cv2.INTER_NEAREST)[:, :, None]
        f += noise
    if flash > 0.01:
        f = f * (1.0 - flash) + 255.0 * flash
    return np.clip(f, 0, 255).astype(np.uint8)


def draw_title(frame: np.ndarray, text: str, sub: str, font_big, font_sub, alpha: float = 1.0, scale: float = 1.0, accent=(255, 172, 72)) -> np.ndarray:
    if alpha <= 0.02 or not text:
        return frame
    pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).convert("RGBA")
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    a_main = int(np.clip(alpha, 0, 1) * 255)
    a_sh = int(a_main * 0.65)
    # Soft dark band behind text for crisp legibility
    band_h = 180
    cy = int(H * 0.50)
    bbox = draw.textbbox((0, 0), text, font=font_big)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx, ty = (W - tw) // 2, cy - th // 2 - (18 if sub else 0)
    # Shadow + main text
    draw.text((tx + 5, ty + 6), text, font=font_big, fill=(0, 0, 0, a_sh))
    draw.text((tx, ty), text, font=font_big, fill=(246, 248, 250, a_main))
    if sub:
        sb = draw.textbbox((0, 0), sub, font=font_sub)
        sw = sb[2] - sb[0]
        sx, sy = (W - sw) // 2, ty + th + 24
        draw.text((sx + 3, sy + 3), sub, font=font_sub, fill=(0, 0, 0, a_sh))
        draw.text((sx, sy), sub, font=font_sub, fill=(accent[0], accent[1], accent[2], a_main))
        # Subtle underline bar
        bar_w = int(min(W * 0.32, max(160, sw + 80)) * scale)
        draw.rectangle([(W - bar_w) // 2, ty + th + 12, (W + bar_w) // 2, ty + th + 15], fill=(accent[0], accent[1], accent[2], int(a_main * 0.85)))

    comp = Image.alpha_composite(pil, overlay).convert("RGB")
    return cv2.cvtColor(np.array(comp), cv2.COLOR_RGB2BGR)


def make_vignette() -> np.ndarray:
    y = np.linspace(-1, 1, H, dtype=np.float32)[:, None]
    x = np.linspace(-1, 1, W, dtype=np.float32)[None, :]
    d = x * x * 0.9 + y * y * 1.15
    v = np.clip(1.0 - 0.38 * d, 0.38, 1.0)
    return v[:, :, None]


# ---------------------------------------------------------------------------
# 3. Audio: 139 BPM Bb-Major / G-Minor Phonk-Trap Beat + Real Game SFX
# ---------------------------------------------------------------------------
def read_wav_mono(path: Path) -> np.ndarray:
    if not path.exists():
        return np.zeros(0, dtype=np.float32)
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        rate = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
    if sw == 2:
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sw == 1:
        data = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    else:
        return np.zeros(0, dtype=np.float32)
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    if rate != SR and len(data) > 1:
        new_len = int(len(data) * SR / rate)
        data = np.interp(np.linspace(0, len(data) - 1, new_len), np.arange(len(data)), data).astype(np.float32)
    return data


def mix_at(buf: np.ndarray, sample: np.ndarray, start_s: float, gain: float = 1.0):
    i0 = int(start_s * SR)
    if i0 >= len(buf) or i0 < 0 or len(sample) == 0:
        return
    n = min(len(sample), len(buf) - i0)
    buf[i0:i0 + n] += sample[:n] * gain


def synth_track_139bpm(duration: float, bpm: float, out_wav: Path):
    """Heavy dark 139 BPM Bb-Major / G-Minor beat layered with real RobloxMall WAVs."""
    beat = 60.0 / bpm
    n_samples = int(duration * SR)
    mix = np.zeros(n_samples, dtype=np.float32)
    rng = np.random.default_rng(42)

    # Pre-build drum one-shots
    t_kick = np.linspace(0, 0.36, int(0.36 * SR), endpoint=False)
    f_env = 165.0 * np.exp(-t_kick * 28.0) + 46.0
    kick = np.tanh(np.sin(2 * math.pi * np.cumsum(f_env) / SR) * np.exp(-t_kick * 9.5) * 2.2) * 0.88

    t_snare = np.linspace(0, 0.19, int(0.19 * SR), endpoint=False)
    snare = (
        rng.normal(0, 1, len(t_snare)) * np.exp(-t_snare * 24.0) * 0.65
        + np.sin(2 * math.pi * 195 * t_snare) * np.exp(-t_snare * 32.0) * 0.45
    ).astype(np.float32)

    t_hat = np.linspace(0, 0.055, int(0.055 * SR), endpoint=False)
    hat_raw = rng.normal(0, 1, len(t_hat)).astype(np.float32)
    hat = (hat_raw - np.roll(hat_raw, 1)) * np.exp(-t_hat * 85.0) * 0.24

    # Moody dark synth chord progression in G minor / Bb major (G2, Eb2, Bb1, F2)
    roots_hz = [98.00, 77.78, 58.27, 87.31]  # G2, Eb2, Bb1, F2
    t_all = np.linspace(0, duration, n_samples, endpoint=False)
    pad = np.zeros(n_samples, dtype=np.float32)
    chord_len = beat * 8.0
    for c_idx in range(int(duration / chord_len) + 1):
        i0 = int(c_idx * chord_len * SR)
        i1 = min(n_samples, int((c_idx + 1) * chord_len * SR))
        if i1 <= i0:
            continue
        f0 = roots_hz[c_idx % len(roots_hz)]
        tt = t_all[i0:i1] - t_all[i0]
        wave_c = (
            np.sin(2 * math.pi * f0 * tt) * 0.45
            + np.sin(2 * math.pi * (f0 * 1.5) * tt) * 0.25
            + np.sin(2 * math.pi * (f0 * 2.0 * 1.004) * tt) * 0.20
            + np.sin(2 * math.pi * (f0 * 2.0 * 0.996) * tt) * 0.20
        )
        env = np.minimum(1.0, tt / 0.25) * np.minimum(1.0, (chord_len - tt) / 0.35)
        pad[i0:i1] += (wave_c * env * 0.19).astype(np.float32)

    mix += pad

    # 808 Bass + Kick/Snare/Hat grid (drop hits at beat 16!)
    drop_beat = 16
    outro_beat = 44
    total_beats = int(duration / beat)
    for b in range(total_beats):
        tb = b * beat
        if b < 8:
            # Atmospheric intro: sparse pulse
            if b % 4 == 0:
                mix_at(mix, kick, tb, 0.38)
        elif b < 15:
            # Tension build-up: accelerating hats & kicks
            mix_at(mix, kick, tb, 0.55)
            mix_at(mix, hat, tb, 0.55)
            mix_at(mix, hat, tb + beat * 0.5, 0.5)
            if b >= 12:
                for sub in (0.25, 0.75):
                    mix_at(mix, hat, tb + beat * sub, 0.55)
        elif b == 15:
            # Pre-drop silence / breath (only crisp snare hit on downbeat)
            mix_at(mix, snare, tb, 0.85)
        elif b < outro_beat:
            # MAIN DROP! Punchy 139 BPM groove
            if b % 4 in (0, 2):
                mix_at(mix, kick, tb, 0.95)
            if b % 4 == 3:
                mix_at(mix, kick, tb + beat * 0.5, 0.65)
            if b % 4 in (1, 3):
                mix_at(mix, snare, tb, 0.72)
            # Rolling trap hi-hats
            mix_at(mix, hat, tb, 0.68)
            mix_at(mix, hat, tb + beat * 0.5, 0.65)
            if b % 2 == 1:
                mix_at(mix, hat, tb + beat * 0.25, 0.45)
                mix_at(mix, hat, tb + beat * 0.75, 0.45)
            # Sub bass 808 hit on every bar
            if b % 4 == 0:
                f_sub = roots_hz[(b // 4) % len(roots_hz)] * 0.5
                t_sub = np.linspace(0, beat * 2.4, int(beat * 2.4 * SR), endpoint=False)
                sub_w = np.tanh(np.sin(2 * math.pi * f_sub * t_sub) * 2.3) * np.exp(-t_sub * 1.45) * 0.40
                mix_at(mix, sub_w.astype(np.float32), tb, 1.0)
        else:
            # Outro decay
            if b % 4 == 0:
                mix_at(mix, kick, tb, 0.42)

    # White noise riser right into beat 16 drop
    i_r0, i_r1 = int(11.5 * beat * SR), int(15.5 * beat * SR)
    if i_r1 > i_r0:
        tt = np.linspace(0, 1, i_r1 - i_r0, endpoint=False)
        riser = rng.normal(0, 1, i_r1 - i_r0).astype(np.float32) * (tt ** 2.4) * 0.22
        mix[i_r0:i_r1] += riser

    # Real RobloxMall SFX hits!
    mix_at(mix, read_wav_mono(SOUNDS / "Radar.wav"), 0.5 * beat, 0.45)
    mix_at(mix, read_wav_mono(SOUNDS / "Lift.wav"), 8.0 * beat, 0.40)
    mix_at(mix, read_wav_mono(SOUNDS / "Pulse.wav"), 15.0 * beat, 0.55)
    mix_at(mix, read_wav_mono(SOUNDS / "Shutter.wav"), 16.0 * beat, 0.55)
    mix_at(mix, read_wav_mono(SOUNDS / "Shift.wav"), 28.0 * beat, 0.35)
    mix_at(mix, read_wav_mono(SOUNDS / "Radar.wav"), 44.0 * beat, 0.42)

    # Gentle fade-in & fade-out + soft limiter
    fade_in = int(0.35 * SR)
    fade_out = int(1.6 * SR)
    mix[:fade_in] *= np.linspace(0, 1, fade_in, dtype=np.float32)
    mix[-fade_out:] *= np.linspace(1, 0, fade_out, dtype=np.float32)
    mix = np.tanh(mix * 1.15) * 0.90

    pcm = (np.clip(mix, -1, 1) * 32767.0).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def detect_beats_from_audio(audio_path: Path, max_dur: float) -> tuple[list[float], float]:
    """Decode any audio file via ffmpeg and estimate BPM + onset beat positions."""
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        tmp = Path(tf.name)
    try:
        subprocess.run(
            [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(audio_path), "-t", str(max_dur), "-ar", "22050", "-ac", "1", str(tmp)],
            check=True,
        )
        with wave.open(str(tmp), "rb") as wf:
            raw = wf.readframes(wf.getnframes())
            sr = wf.getframerate()
        sig = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    finally:
        if tmp.exists():
            tmp.unlink()
    hop = 512
    n_frames = len(sig) // hop
    energy = np.array([float(np.mean(sig[i * hop:(i + 1) * hop] ** 2)) for i in range(n_frames)])
    flux = np.maximum(0.0, np.diff(energy, prepend=energy[0]))
    thresh = np.mean(flux) + 1.15 * np.std(flux)
    beats = []
    min_gap = int(0.32 * sr / hop)
    last = -min_gap
    for i, v in enumerate(flux):
        if v > thresh and (i - last) >= min_gap:
            beats.append(i * hop / sr)
            last = i
    if len(beats) > 4:
        diffs = np.diff(beats)
        est_bpm = float(60.0 / np.median(diffs))
    else:
        est_bpm = 139.0
    return beats, est_bpm


# ---------------------------------------------------------------------------
# 4. Main Edit Timeline Renderer
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bpm", type=float, default=139.0)
    parser.add_argument("--audio", type=str, default=None, help="Optional path to custom MP3/WAV (e.g. LOVV66 - Воскресну снова)")
    parser.add_argument("--out", type=str, default=str(RENDERS / "meridian_edit_139bpm.mp4"))
    args = parser.parse_args()

    bpm = args.bpm
    beat = 60.0 / bpm
    total_beats = 56
    duration = total_beats * beat
    n_frames = int(duration * FPS)

    print(f"[EDIT] Building {W}x{H} @ {FPS}fps, {duration:.2f}s ({total_beats} beats @ {bpm:.1f} BPM)")
    notes, edges, pos = build_obsidian_graph(OBS_DIR)
    vignette = make_vignette()
    rng = np.random.default_rng(777)

    font_big = load_font(124, bold=True)
    font_sub = load_font(42, bold=True)
    font_sm = load_font(20, bold=True)

    # Preload hero images
    assets = {
        "clock": load_cover(RENDERS / "v3_atrium_clock.jpg"),
        "atr_d": load_cover(RENDERS / "v2_atrium_day.jpg"),
        "atr_n": load_cover(RENDERS / "v2_atrium_night.jpg"),
        "hyp_d": load_cover(RENDERS / "v3_hypermarket_day.jpg"),
        "hyp_n": load_cover(RENDERS / "v3_hypermarket_night.jpg"),
        "food_d": load_cover(RENDERS / "v3_foodcourt_day.jpg"),
        "food_n": load_cover(RENDERS / "v3_foodcourt_night.jpg"),
        "cin_d": load_cover(RENDERS / "v3_cinema_day.jpg"),
        "gr_d": load_cover(RENDERS / "v3_grandhall_day.jpg"),
        "gr_n": load_cover(RENDERS / "v3_grandhall_night.jpg"),
        "anc_d": load_cover(RENDERS / "v2_anchor_day.jpg"),
        "anc_n": load_cover(RENDERS / "v2_anchor_night.jpg"),
        "gal_d": load_cover(RENDERS / "v2_gallery_day.jpg"),
        "gal_n": load_cover(RENDERS / "v2_gallery_night.jpg"),
        "srv_d": load_cover(RENDERS / "v3_service_day.jpg"),
        "conc_n": load_cover(RENDERS / "v2_concourse_night.jpg"),
        "bl1": load_cover(RENDERS / "abandoned_pack_hero.png"),
        "bl2": load_cover(RENDERS / "abandoned_v2_hero.png"),
        "pbr": load_cover(RENDERS / "abandoned_baked_sheet.jpg"),
    }

    # Cut list: (start_beat, end_beat, kind, title, sub, flash_on_enter, glitch_on_enter, pan_dir)
    cuts = [
        (0, 8, "NEURONS_INTRO", "MERIDIAN · 0.5", f"{len(notes)} НЕЙРОНОВ  ·  {len(edges)} СВЯЗЕЙ", False, False, 0),
        (8, 12, "clock", "1 9 8 6", "ТЦ КОТОРЫЙ НЕ ОТПУСКАЕТ", True, False, 1),
        (12, 13, "atr_d", "", "", True, False, -1),
        (13, 14, "atr_n", "", "", True, True, 1),
        (14, 15, "gr_d", "", "", False, False, -1),
        (15, 16, "BLACK_BREATH", "НОЧЬ", "НЕ ЖДЁТ", False, True, 0),
        # --- MAIN DROP (beats 16..44) ---
        (16, 18, "hyp_d", "20 ЗАЛОВ", "ГРАФ БЕЗ ТЕЛЕПОРТА", True, True, 1),
        (18, 20, "food_d", "ФУД-КОРТ", "", False, False, -1),
        (20, 22, "food_n", "ТЬМА", "ОСТАЁТСЯ ТОЛЬКО ФОНАРЬ", True, True, 1),
        (22, 24, "cin_d", "КИНОЗАЛ", "", False, False, -1),
        (24, 26, "gr_d", "СЕВЕРНЫЙ ХОЛЛ", "", True, False, 1),
        (26, 28, "gr_n", "", "", True, True, -1),
        (28, 30, "anc_d", "ЯКОРНЫЙ", "ТЁПЛЫЙ ОРЕХ / ШАЛФЕЙ", False, False, 1),
        (30, 32, "anc_n", "СВЕТ", "ТОЛЬКО 1 ИЗ 3 ЛАМП", True, True, -1),
        (32, 34, "bl1", "BLENDER 4.5", "14 ЗАБРОШЕННЫХ МОДЕЛЕЙ", True, False, 1),
        (34, 36, "bl2", "СВОИ ПРОПЫ", "PBR РЖАВЧИНА И ГРЯЗЬ", False, True, -1),
        (36, 38, "pbr", "56 PBR КАРТ", "ALBEDO · ROUGHNESS · NORMAL", True, False, 1),
        (38, 40, "srv_d", "ПРИЁМКА", "ПЕШКОМ С ДОБЫЧЕЙ", False, False, -1),
        # Strobe finale into neuron brain
        (40, 41, "NEURONS_DROP", "СВЯЗИ", "", True, True, 0),
        (41, 42, "gal_d", "", "", True, False, 1),
        (42, 43, "conc_n", "", "", True, True, -1),
        (43, 44, "hyp_n", "", "", True, True, 1),
        # --- OUTRO (beats 44..56) ---
        (44, 56, "NEURONS_OUTRO", "MERIDIAN · 0.5", "ROBLOX  ·  OBSIDIAN  ·  BLENDER", True, False, 0),
    ]

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        tmp_wav = Path(tf.name)
    if args.audio:
        audio_in = Path(args.audio)
        print(f"[AUDIO] Using custom track: {audio_in}")
        beats_det, est_bpm = detect_beats_from_audio(audio_in, duration)
        print(f"[AUDIO] Detected {len(beats_det)} onsets (est ~{est_bpm:.1f} BPM)")
        audio_src = audio_in
    else:
        print(f"[AUDIO] Synthesizing 139 BPM Bb-major backing + RobloxMall SFX...")
        synth_track_139bpm(duration, bpm, tmp_wav)
        audio_src = tmp_wav

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-i", str(audio_src),
        "-t", f"{duration:.3f}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest",
        str(out_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    cut_ptr = 0
    for fi in range(n_frames):
        t = fi / FPS
        cur_beat = t / beat
        beat_idx = int(cur_beat)
        beat_phase = cur_beat - beat_idx
        kick_punch = math.exp(-beat_phase * 7.5)

        while cut_ptr < len(cuts) - 1 and cur_beat >= cuts[cut_ptr][1]:
            cut_ptr += 1
        sb, eb, kind, title, sub, do_flash, do_glitch, pdir = cuts[cut_ptr]
        local_u = (cur_beat - sb) / max(0.01, (eb - sb))
        enter_e = math.exp(-(cur_beat - sb) * 6.5)

        is_drop = 16 <= cur_beat < 44
        rgb_split = int((9 * enter_e if is_drop else 0) + (5 * kick_punch if is_drop and beat_idx % 2 == 0 else 0))
        glitch = (0.78 * enter_e if do_glitch else 0.0)
        flash = (0.58 * math.exp(-(cur_beat - sb) * 11.0) if do_flash else 0.0)
        grain = 7.0 if is_drop else 4.5

        if kind == "NEURONS_INTRO":
            reveal = 0.2 + 0.8 * min(1.0, local_u * 1.15)
            frame = render_neuron_frame(
                notes, edges, pos, t, beat_phase, beat_idx,
                zoom=0.82 + 0.24 * local_u + 0.03 * kick_punch,
                rot=-0.08 + 0.16 * local_u,
                reveal=reveal,
                show_labels=True, font_sm=font_sm,
            )
            accent = (44, 224, 200)
        elif kind == "NEURONS_DROP":
            frame = render_neuron_frame(
                notes, edges, pos, t * 2.0, beat_phase, beat_idx,
                zoom=1.35 + 0.18 * kick_punch,
                rot=0.28 + 0.2 * local_u,
                reveal=1.0,
                show_labels=True, font_sm=font_sm,
            )
            accent = (255, 172, 72)
        elif kind == "NEURONS_OUTRO":
            frame = render_neuron_frame(
                notes, edges, pos, t * 0.8, beat_phase, beat_idx,
                zoom=1.22 - 0.34 * local_u + 0.02 * kick_punch,
                rot=0.12 - 0.16 * local_u,
                reveal=1.0,
                show_labels=True, font_sm=font_sm,
            )
            # Soft dark dim at very end for title clarity
            dim = 0.72 if local_u < 0.75 else 0.72 * (1.0 - (local_u - 0.75) / 0.25)
            frame = (frame.astype(np.float32) * max(0.0, dim)).astype(np.uint8)
            accent = (44, 224, 200)
        elif kind == "BLACK_BREATH":
            frame = np.full((H, W, 3), 8, dtype=np.uint8)
            accent = (255, 118, 86)
        else:
            base_z = 1.0 + 0.08 * local_u + (0.095 * kick_punch if is_drop else 0.03 * kick_punch)
            pan_x = pdir * (local_u * 0.65 - 0.32)
            roll = pdir * (1.6 * enter_e - 0.4 * local_u) if is_drop else 0.0
            frame = ken_burns_crop(assets[kind], zoom=base_z, pan_x=pan_x, pan_y=0.0, roll_deg=roll)
            accent = (255, 172, 72) if "_n" not in kind else (88, 198, 255)

        frame = apply_vfx(frame, rgb_split=rgb_split, glitch=glitch, flash=flash, grain=grain, vignette_mask=vignette, rng=rng)

        if title:
            t_alpha = min(1.0, (cur_beat - sb) / 0.25)
            if kind == "NEURONS_OUTRO" and local_u > 0.86:
                t_alpha *= max(0.0, (1.0 - local_u) / 0.14)
            elif kind == "NEURONS_INTRO":
                t_alpha = min(1.0, local_u * 2.2) * (1.0 - max(0.0, (local_u - 0.82) / 0.18))
            frame = draw_title(frame, title, sub, font_big, font_sub, alpha=t_alpha, scale=0.92 + 0.08 * kick_punch, accent=accent)

        proc.stdin.write(frame.tobytes())
        if fi % 120 == 0:
            print(f"  frame {fi}/{n_frames} ({100*fi//n_frames}%)")

    proc.stdin.close()
    proc.wait()
    if tmp_wav.exists():
        tmp_wav.unlink()
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed with code {proc.returncode}")
    print(f"[DONE] {out_path} ({out_path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
