import os
import numpy as np
from PIL import Image, ImageEnhance

try:
    from numba import njit, prange
    HAS_NUMBA = True
except ImportError:
    HAS_NUMBA = False
    def njit(*args, **kwargs):
        def wrapper(func): return func
        return wrapper
    prange = range

ZX_PALETTE_NORMAL = np.array([
    0, 0, 0,
    0, 0, 205,
    205, 0, 0,
    205, 0, 205,
    0, 205, 0,
    0, 205, 205,
    205, 205, 0,
    205, 205, 205
], dtype=np.float32).reshape(8, 3)

ZX_PALETTE_BRIGHT = np.array([
    0, 0, 0,
    0, 0, 255,
    255, 0, 0,
    255, 0, 255,
    0, 255, 0,
    0, 255, 255,
    255, 255, 0,
    255, 255, 255
], dtype=np.float32).reshape(8, 3)

ZX_PALETTE_ALL = np.vstack([ZX_PALETTE_NORMAL, ZX_PALETTE_BRIGHT[1:]])

BAYER_4X4 = (np.array([
    0, 8, 2, 10,
    12, 4, 14, 6,
    3, 11, 1, 9,
    15, 7, 13, 5
], dtype=np.float32).reshape(4, 4) / 16.0 - 0.5) * 64.0
BAYER_192X256 = np.tile(BAYER_4X4, (48, 64))
BAYER_192X256_3D = BAYER_192X256[:, :, None]

AY_VOL_TABLE = np.array([
    0.0, 3.5, 5.2, 7.4, 10.8, 15.8, 21.6, 34.9,
    43.1, 67.5, 89.9, 114.7, 145.5, 175.3, 216.3, 255.0
], dtype=np.float32)

def build_zx_scr_addresses():
    addr = np.zeros((192, 32), dtype=np.int32)
    for y in range(192):
        zx_y = (y & 0xC0) | ((y & 0x07) << 3) | ((y & 0x38) >> 3)
        for x_byte in range(32):
            addr[y, x_byte] = zx_y * 32 + x_byte
    return addr

ZX_SCR_MAP = build_zx_scr_addresses()

def load_layout(base_dir):
    path = os.path.join(base_dir, "layout_7680.bin")
    role = np.fromfile(path, dtype=np.uint8)
    return np.where(role == 0)[0], np.where(role == 1)[0]

def resize_and_adjust(img, fit_mode, brightness, contrast, saturation, gamma):
    target_w, target_h = 256, 192
    src_w, src_h = img.size

    if (src_w, src_h) == (target_w, target_h):
        res = img
    elif fit_mode == "stretch":
        res = img.resize((target_w, target_h), Image.Resampling.BILINEAR)
    elif fit_mode == "crop":
        scale = max(target_w / src_w, target_h / src_h)
        nw, nh = int(round(src_w * scale)), int(round(src_h * scale))
        tmp = img.resize((nw, nh), Image.Resampling.BILINEAR)
        left, top = (nw - target_w) // 2, (nh - target_h) // 2
        res = tmp.crop((left, top, left + target_w, top + target_h))
    else:
        scale = min(target_w / src_w, target_h / src_h)
        nw, nh = int(round(src_w * scale)), int(round(src_h * scale))
        tmp = img.resize((nw, nh), Image.Resampling.BILINEAR)
        res = Image.new("RGB", (target_w, target_h), (0, 0, 0))
        res.paste(tmp, ((target_w - nw) // 2, (target_h - nh) // 2))

    if abs(brightness - 1.0) > 0.01:
        res = ImageEnhance.Brightness(res).enhance(brightness)
    if abs(contrast - 1.0) > 0.01:
        res = ImageEnhance.Contrast(res).enhance(contrast)
    if abs(saturation - 1.0) > 0.01:
        res = ImageEnhance.Color(res).enhance(saturation)
    if abs(gamma - 1.0) > 0.01:
        inv_g = 1.0 / max(0.1, gamma)
        lut = [int(round(((i / 255.0) ** inv_g) * 255.0)) for i in range(256)]
        res = res.point(lut * 3)
    return res
@njit(fastmath=True)
def _jit_error_diffusion(work, pal, mode_id):
    h, w, _ = work.shape
    for y in range(h):
        for x in range(w):
            r = min(255.0, max(0.0, work[y, x, 0]))
            g = min(255.0, max(0.0, work[y, x, 1]))
            b = min(255.0, max(0.0, work[y, x, 2]))

            best_idx = 0
            best_dist = 1e12
            for p in range(pal.shape[0]):
                dr = r - pal[p, 0]
                dg = g - pal[p, 1]
                db = b - pal[p, 2]
                d = dr * dr + dg * dg + db * db
                if d < best_dist:
                    best_dist = d
                    best_idx = p

            nr, ng, nb = pal[best_idx, 0], pal[best_idx, 1], pal[best_idx, 2]
            work[y, x, 0] = nr
            work[y, x, 1] = ng
            work[y, x, 2] = nb

            er, eg, eb = r - nr, g - ng, b - nb
            if mode_id == 1:
                if x + 1 < w:
                    work[y, x + 1, 0] += er * 0.4375; work[y, x + 1, 1] += eg * 0.4375; work[y, x + 1, 2] += eb * 0.4375
                if y + 1 < h:
                    if x > 0:
                        work[y + 1, x - 1, 0] += er * 0.1875; work[y + 1, x - 1, 1] += eg * 0.1875; work[y + 1, x - 1, 2] += eb * 0.1875
                    work[y + 1, x, 0] += er * 0.3125; work[y + 1, x, 1] += eg * 0.3125; work[y + 1, x, 2] += eb * 0.3125
                    if x + 1 < w:
                        work[y + 1, x + 1, 0] += er * 0.0625; work[y + 1, x + 1, 1] += eg * 0.0625; work[y + 1, x + 1, 2] += eb * 0.0625
            elif mode_id == 2:
                er8, eg8, eb8 = er * 0.125, eg * 0.125, eb * 0.125
                if x + 1 < w:
                    work[y, x + 1, 0] += er8; work[y, x + 1, 1] += eg8; work[y, x + 1, 2] += eb8
                if x + 2 < w:
                    work[y, x + 2, 0] += er8; work[y, x + 2, 1] += eg8; work[y, x + 2, 2] += eb8
                if y + 1 < h:
                    if x > 0:
                        work[y + 1, x - 1, 0] += er8; work[y + 1, x - 1, 1] += eg8; work[y + 1, x - 1, 2] += eb8
                    work[y + 1, x, 0] += er8; work[y + 1, x, 1] += eg8; work[y + 1, x, 2] += eb8
                    if x + 1 < w:
                        work[y + 1, x + 1, 0] += er8; work[y + 1, x + 1, 1] += eg8; work[y + 1, x + 1, 2] += eb8
                if y + 2 < h:
                    work[y + 2, x, 0] += er8; work[y + 2, x, 1] += eg8; work[y + 2, x, 2] += eb8
    return work

@njit(parallel=True, fastmath=True)
def _jit_quantize_cells(dithered, orig_work, pal_norm, pal_bright, scr_map, make_preview):
    pix_bytes = np.zeros(6144, dtype=np.uint8)
    attr_bytes = np.zeros(768, dtype=np.uint8)
    prev_rgb = np.zeros((192, 256, 3), dtype=np.uint8)

    for c in prange(768):
        cy = c // 32
        cx = c % 32
        y0 = cy * 8
        x0 = cx * 8

        max_v = 0.0
        for dy in range(8):
            for dx in range(8):
                for ch in range(3):
                    v = orig_work[y0 + dy, x0 + dx, ch]
                    if v > max_v:
                        max_v = v
        is_bright = max_v > 215.0
        pal = pal_bright if is_bright else pal_norm

        counts = np.zeros(8, dtype=np.int32)
        for dy in range(8):
            for dx in range(8):
                r = dithered[y0 + dy, x0 + dx, 0]
                g = dithered[y0 + dy, x0 + dx, 1]
                b = dithered[y0 + dy, x0 + dx, 2]
                best_i = 0
                best_d = 1e12
                for k in range(8):
                    dr = r - pal[k, 0]
                    dg = g - pal[k, 1]
                    db = b - pal[k, 2]
                    d = dr * dr + dg * dg + db * db
                    if d < best_d:
                        best_d = d
                        best_i = k
                counts[best_i] += 1

        c1, c2 = 0, 0
        cnt1, cnt2 = -1, -1
        for k in range(8):
            if counts[k] > cnt1:
                cnt2, c2 = cnt1, c1
                cnt1, c1 = counts[k], k
            elif counts[k] > cnt2:
                cnt2, c2 = counts[k], k
        if cnt2 <= 0:
            c2 = c1

        l1 = pal[c1, 0] + pal[c1, 1] + pal[c1, 2]
        l2 = pal[c2, 0] + pal[c2, 1] + pal[c2, 2]
        if l1 > l2:
            ink, paper = c1, c2
        else:
            paper, ink = c1, c2

        attr_bytes[c] = (0x40 if is_bright else 0x00) | (paper << 3) | ink

        ir, ig, ib = pal[ink, 0], pal[ink, 1], pal[ink, 2]
        pr, pg, pb = pal[paper, 0], pal[paper, 1], pal[paper, 2]

        for dy in range(8):
            byte_val = 0
            for dx in range(8):
                r = dithered[y0 + dy, x0 + dx, 0]
                g = dithered[y0 + dy, x0 + dx, 1]
                b = dithered[y0 + dy, x0 + dx, 2]
                d_ink = (r - ir) * (r - ir) + (g - ig) * (g - ig) + (b - ib) * (b - ib)
                d_pap = (r - pr) * (r - pr) + (g - pg) * (g - pg) + (b - pb) * (b - pb)
                if d_ink < d_pap:
                    byte_val |= (1 << (7 - dx))
                    if make_preview:
                        prev_rgb[y0 + dy, x0 + dx, 0] = np.uint8(ir)
                        prev_rgb[y0 + dy, x0 + dx, 1] = np.uint8(ig)
                        prev_rgb[y0 + dy, x0 + dx, 2] = np.uint8(ib)
                else:
                    if make_preview:
                        prev_rgb[y0 + dy, x0 + dx, 0] = np.uint8(pr)
                        prev_rgb[y0 + dy, x0 + dx, 1] = np.uint8(pg)
                        prev_rgb[y0 + dy, x0 + dx, 2] = np.uint8(pb)
            pix_bytes[scr_map[y0 + dy, cx]] = np.uint8(byte_val)

    return pix_bytes, attr_bytes, prev_rgb

def rgb_to_zx_screen(rgb_arr, dither_mode="bayer", mono=False, make_preview=True):
    work = rgb_arr.astype(np.float32)

    if mono:
        luma = 0.299 * work[:, :, 0] + 0.587 * work[:, :, 1] + 0.114 * work[:, :, 2]
        if dither_mode == "bayer":
            bits = (luma + BAYER_192X256) >= 128.0
        elif dither_mode in ("floyd", "atkinson"):
            mono_pal = np.array([0, 0, 0, 255, 255, 255], dtype=np.float32).reshape(2, 3)
            m_work = np.stack([luma, luma, luma], axis=-1).copy()
            diff = _jit_error_diffusion(m_work, mono_pal, 1 if dither_mode == "floyd" else 2)
            bits = diff[:, :, 0] >= 128.0
        else:
            bits = luma >= 128.0

        bits_u8 = bits.astype(np.uint8)
        packed = np.packbits(bits_u8.reshape(192, 32, 8), axis=-1).reshape(192, 32)
        pix_bytes = np.zeros(6144, dtype=np.uint8)
        pix_bytes[ZX_SCR_MAP] = packed
        attr_bytes = np.full(768, 0x47, dtype=np.uint8)
        prev = np.repeat(bits_u8[:, :, None] * 255, 3, axis=2) if make_preview else None
        return np.concatenate([pix_bytes, attr_bytes]), prev

    if dither_mode == "bayer":
        dithered = np.clip(work + BAYER_192X256_3D, 0, 255)
    elif dither_mode in ("floyd", "atkinson"):
        dithered = _jit_error_diffusion(work.copy(), ZX_PALETTE_ALL, 1 if dither_mode == "floyd" else 2)
    else:
        dithered = work

    pix_bytes, attr_bytes, prev_rgb = _jit_quantize_cells(
        dithered, work, ZX_PALETTE_NORMAL, ZX_PALETTE_BRIGHT, ZX_SCR_MAP, make_preview
    )
    return np.concatenate([pix_bytes, attr_bytes]), prev_rgb

def convert_audio_samples(pcm_u8, audio_mode, volume):
    if len(pcm_u8) == 0:
        return np.zeros(0, dtype=np.uint8)
    sig = pcm_u8.astype(np.float32) - 128.0
    sig -= np.mean(sig)
    peak = float(np.max(np.abs(sig)))
    if peak > 1e-3:
        sig = sig * (124.0 / peak)
    sig = np.clip(sig * float(volume), -127.0, 127.0)
    if audio_mode == "covox":
        return np.clip(np.round(sig + 128.0), 0, 255).astype(np.uint8)
    rng = np.random.default_rng(42)
    dither = (rng.random(len(sig), dtype=np.float32) - rng.random(len(sig), dtype=np.float32)) * 8.0
    target = np.clip(sig + 128.0 + dither, 0.0, 255.0)
    diffs = np.abs(target[:, None] - AY_VOL_TABLE[None, :])
    return np.argmin(diffs, axis=1).astype(np.uint8)

import struct

def build_xmv_header(video_frames: int, mp3_offset: int, mp3_size: int, fps: int = 25) -> bytes:
    """Формирует 512-байтный заголовок XMV1 (Сектор 0)."""
    hdr = bytearray(512)
    hdr[0:4] = b"XMV1"
    struct.pack_into("<HIII", hdr, 4, fps, video_frames, mp3_offset, mp3_size)
    return bytes(hdr)

def pack_xmv_frame(scr_bytes: np.ndarray, frame_idx: int, fps: int = 25) -> bytes:
    """Упаковывает 6912 байт экрана в 14-секторный (7168 байт) кадр .XMV."""
    frame = bytearray(7168)
    frame[0:6912] = scr_bytes.tobytes()
    ms = int(round((frame_idx * 1000.0) / fps))
    struct.pack_into("<II", frame, 6912, frame_idx, ms)
    return bytes(frame)
