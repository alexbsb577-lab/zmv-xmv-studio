import re
import os, sys, tempfile, uuid
APP_WORK_DIR = (os.path.dirname(os.path.abspath(sys.executable)) if getattr(sys, "frozen", False) else os.getcwd()) if os.name == "nt" else os.path.expanduser("~")
if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    os.environ["PATH"] = sys._MEIPASS + os.pathsep + os.environ.get("PATH", "")
import time
import threading
import subprocess
import concurrent.futures
import tkinter as tk
from tkinter import ttk, filedialog
import numpy as np
from PIL import Image, ImageTk

from zx_player_ui import ZxMoviePlayerWindow
from zmv_engine import (
    HAS_NUMBA, load_layout, resize_and_adjust,
    rgb_to_zx_screen, convert_audio_samples,
    build_xmv_header, pack_xmv_frame
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FFMPEG_BIN = os.path.join(BASE_DIR, "ffmpeg.exe")
if not os.path.exists(FFMPEG_BIN):
    FFMPEG_BIN = "ffmpeg"

NO_WIN = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0

class ZmvConverterApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        try: self.root.tk.call("encoding", "system", "utf-8")
        except Exception: pass
        cpu_cnt = os.cpu_count() or 4
        jit_tag = "Numba JIT + GPU CUDA" if HAS_NUMBA else "Multi-CPU + GPU CUDA"
        self.root.title(f"ZMV / XMV Video Converter — ZX Spectrum 128K [{jit_tag}, {cpu_cnt} потоков] | Разработка: Alex B5 & Gemini | 2026 | Build 1.5.2612")
        self.root.geometry("1120x715" if os.name == "nt" else f"1150x{min(840, self.root.winfo_screenheight() - 60)}")
        self.root.resizable(os.name == "nt", os.name == "nt")

        self.scr_idx, self.aud_idx = load_layout(BASE_DIR)
        self.video_path = tk.StringVar()
        self.output_path = tk.StringVar()

        self.container_fmt = tk.StringVar(value="xmv")
        self.fit_mode = tk.StringVar(value="letterbox")
        self.dither_mode = tk.StringVar(value="bayer")
        self.color_mode = tk.StringVar(value="color")
        self.audio_mode = tk.StringVar(value="mp3_128")
        self.target_fps = tk.StringVar(value="15")
        self.use_cuda = tk.BooleanVar(value=True)

        self.brightness = tk.DoubleVar(value=1.0)
        self.contrast = tk.DoubleVar(value=1.0)
        self.saturation = tk.DoubleVar(value=1.0)
        self.gamma = tk.DoubleVar(value=1.0)
        self.volume = tk.DoubleVar(value=1.0)
        self.preview_sec = tk.DoubleVar(value=2.0)
        self.start_time_str = tk.StringVar(value="00:00:00")
        self.end_time_str = tk.StringVar(value="00:00:10")

        self.duration_sec = 10.0
        self.raw_preview_img = None
        self.converting = False
        self.cancel_flag = False
        self._build_ui()
        self._on_fmt_change()
        self.video_path.set("")
        self.output_path.set("")
        self.start_time_str.set("00:00:00")
        self.end_time_str.set("00:00:00")
        self._init_empty_previews()

    def _init_empty_previews(self):
        blank = ImageTk.PhotoImage(Image.new("RGB", (346, 260), (17, 17, 17)))
        blank_zx = ImageTk.PhotoImage(Image.new("RGB", (346, 260), (0, 0, 0)))
        self._tk_orig = blank
        self._tk_zx = blank_zx
        self.lbl_orig.configure(image=self._tk_orig)
        self.lbl_zx.configure(image=self._tk_zx)

    def _build_ui(self):
        from vscode_theme import build_vscode_ui
        build_vscode_ui(self)

    def _add_slider(self, parent, label, var, frm, to, row, preview=True):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w")
        cmd = (lambda v: self.update_preview()) if preview else None
        ttk.Scale(parent, from_=frm, to=to, variable=var, command=cmd).grid(row=row, column=1, sticky="ew", pady=2)

    def _on_cuda_toggle(self):
        mode_txt = 'GPU CUDA + Multi-CPU' if self.use_cuda.get() else 'Только CPU (CUDA отключена)'
        self.lbl_status.configure(text=f'Режим декодирования: {mode_txt}')

    def _on_fmt_change(self):
        self.cb_fps.configure(values=["12.76", "15.31", "19.14"] if self.container_fmt.get() == "xmv" else ["12", "14", "15", "16", "18", "20", "25"])
        if self.container_fmt.get() == "xmv":
            self.cb_aud.configure(values=["mp3_96", "mp3_128"]); self.audio_mode.set("mp3_128")
            self.target_fps.set("19.14")
        else:
            self.cb_aud.configure(values=["covox", "ay"]); self.audio_mode.set("covox")
            self.target_fps.set("25")
        self._update_ext()

    def _update_ext(self):
        outp = self.output_path.get()
        if not outp: return
        base, _ = os.path.splitext(outp)
        if base.endswith("_ay"): base = base[:-3]
        base = re.sub(r"_[0-9.]+fps$", "", base)
        fps_tag = f"_{self.target_fps.get()}fps"
        ext_tag = ".xmv" if self.container_fmt.get() == "xmv" else ("_ay.zmv" if self.audio_mode.get() == "ay" else ".zmv")
        self.output_path.set(base + fps_tag + ext_tag)


    def reset_adjustments(self):
        self.brightness.set(1.0); self.contrast.set(1.0); self.saturation.set(1.0); self.gamma.set(1.0); self.volume.set(1.0)
        self.update_preview()

    def select_input(self):
        if getattr(self, '_dlg_open', False): return
        self._dlg_open = True
        try:
            self._select_input_impl()
        finally:
            self._dlg_open = False

    def _select_input_impl(self):
        from vscode_file_dialog import vscode_file_dialog
        init_d = getattr(self, "last_in_dir", None) or (os.path.dirname(self.video_path.get()) if self.video_path.get() else APP_WORK_DIR)
        exts = {".mp4", ".avi", ".mkv", ".mov", ".wmv", ".webm", ".gif", ".flv"}
        path = vscode_file_dialog(self, title="Выберите видеофайл", initialdir=init_d, extensions=exts, save_mode=False)
        if not path: return
        self.last_in_dir = os.path.dirname(path)
        self.video_path.set(path)
        base_out = os.path.splitext(path)[0]
        if getattr(self, "last_out_dir", None):
            base_out = os.path.join(self.last_out_dir, os.path.basename(base_out))
        self.output_path.set(base_out + ".xmv")
        self._update_ext(); self.probe_duration(path); self.grab_preview_frame()

    def select_output(self):
        if getattr(self, '_dlg_open', False): return
        self._dlg_open = True
        try:
            self._select_output_impl()
        finally:
            self._dlg_open = False

    def _select_output_impl(self):
        from vscode_file_dialog import vscode_file_dialog
        ext = ".xmv" if self.container_fmt.get() == "xmv" else ".zmv"
        cur_out = self.output_path.get()
        init_d = getattr(self, "last_out_dir", None) or (os.path.dirname(cur_out) if cur_out else getattr(self, "last_in_dir", APP_WORK_DIR))
        init_f = os.path.basename(cur_out) if cur_out else ("output" + ext)
        path = vscode_file_dialog(self, title="Сохранить файл", initialdir=init_d, initialfile=init_f,
                                  extensions={".xmv", ".zmv"}, save_mode=True)
        if path:
            if not os.path.splitext(path)[1]:
                path += ext
            self.last_out_dir = os.path.dirname(path)
            self.output_path.set(path)
    @staticmethod
    def _fmt_time(sec: float) -> str:
        sec = max(0.0, float(sec))
        h = int(sec // 3600)
        m = int((sec % 3600) // 60)
        s = sec - h * 3600 - m * 60
        return f"{h:02d}:{m:02d}:{s:05.2f}" if (s % 1) >= 0.01 else f"{h:02d}:{m:02d}:{int(round(s)):02d}"

    @staticmethod
    def _parse_time(val: str) -> float:
        parts = [p.strip() for p in str(val).strip().split(":") if p.strip() != ""]
        if not parts:
            return 0.0
        if len(parts) == 1:
            return max(0.0, float(parts[0]))
        if len(parts) == 2:
            return max(0.0, float(parts[0]) * 60.0 + float(parts[1]))
        return max(0.0, float(parts[0]) * 3600.0 + float(parts[1]) * 60.0 + float(parts[2]))

    def set_start_from_preview(self):
        self.start_time_str.set(self._fmt_time(self.preview_sec.get()))

    def set_end_from_preview(self):
        self.end_time_str.set(self._fmt_time(self.preview_sec.get()))

    def reset_trim(self):
        self.start_time_str.set("00:00:00")
        self.end_time_str.set(self._fmt_time(self.duration_sec))

    def probe_duration(self, path):
        def _probe_bg():
            dur = 30.0
            try:
                cmd = [FFMPEG_BIN, "-nostdin", "-probesize", "32768", "-analyzeduration", "100000", "-i", path]
                res = subprocess.run(cmd, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True, encoding="utf-8", errors="ignore", creationflags=NO_WIN)
                for line in res.stderr.splitlines():
                    if "Duration:" in line:
                        h, m, s = line.split("Duration:")[1].split(",")[0].strip().split(":")
                        dur = max(1.0, float(h) * 3600 + float(m) * 60 + float(s))
                        break
            except Exception:
                pass
            def _apply_dur():
                if not self.root.winfo_exists() or self.video_path.get() != path:
                    return
                self.duration_sec = dur
                self.seek_scale.configure(to=max(1.0, self.duration_sec - 0.2))
                self.preview_sec.set(min(2.0, self.duration_sec * 0.15))
                self.reset_trim()
                self.grab_preview_frame()
            self.root.after(0, _apply_dur)
        threading.Thread(target=_probe_bg, daemon=True).start()

    def _on_seek(self, _val):
        if hasattr(self, "_seek_job"):
            self.root.after_cancel(self._seek_job)
        self._seek_job = self.root.after(90, self.grab_preview_frame)

    def grab_preview_frame(self):
        path = self.video_path.get()
        if not path or not os.path.exists(path):
            return
        sec = self.preview_sec.get()
        seq = getattr(self, "_prev_seq", 0) + 1
        self._prev_seq = seq
        old_p = getattr(self, "_prev_proc", None)
        if old_p is not None and old_p.poll() is None:
            try:
                old_p.kill()
            except Exception:
                pass

        def _grab_bg():
            cmd = [
                FFMPEG_BIN, "-nostdin", "-loglevel", "error",
                "-probesize", "32768", "-analyzeduration", "100000",
                "-ss", f"{sec:.2f}", "-i", path,
                "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "384x288", "-"
            ]
            try:
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=NO_WIN)
                self._prev_proc = proc
                raw_bytes, _ = proc.communicate(timeout=5)
                if getattr(self, "_prev_seq", 0) != seq:
                    return
                if len(raw_bytes) == 384 * 288 * 3:
                    img = Image.frombytes("RGB", (384, 288), raw_bytes)
                    def _ui_upd():
                        if getattr(self, "_prev_seq", 0) == seq and self.root.winfo_exists():
                            self.raw_preview_img = img
                            self.update_preview()
                    self.root.after(0, _ui_upd)
            except Exception as e:
                if getattr(self, "_prev_seq", 0) == seq:
                    self.root.after(0, lambda err=e: self.lbl_status.configure(text=f"Ошибка предпросмотра: {err}"))

        threading.Thread(target=_grab_bg, daemon=True).start()

    def update_preview(self):
        if self.raw_preview_img is None:
            return
        adj = resize_and_adjust(self.raw_preview_img, self.fit_mode.get(), self.brightness.get(), self.contrast.get(), self.saturation.get(), self.gamma.get())
        _, zx_rgb = rgb_to_zx_screen(np.array(adj), dither_mode=self.dither_mode.get(), mono=(self.color_mode.get() == "mono"), make_preview=True)
        self.tk_orig = ImageTk.PhotoImage(adj.resize((346, 260), Image.Resampling.NEAREST))
        self.tk_zx = ImageTk.PhotoImage(Image.fromarray(zx_rgb).resize((346, 260), Image.Resampling.NEAREST))
        self.lbl_orig.configure(image=self.tk_orig)
        self.lbl_zx.configure(image=self.tk_zx)

    def start_conversion(self):
        inp, outp = self.video_path.get(), self.output_path.get()
        if not inp or not os.path.exists(inp) or not outp:
            self.lbl_status.configure(text="Ошибка: проверьте входной и выходной файлы.")
            return
        self.converting, self.cancel_flag = True, False
        self._active_proc = None
        self.btn_start.configure(state="disabled")
        self.btn_cancel.configure(state="normal")
        self.progress["value"] = 0
        threading.Thread(target=self._convert_worker, args=(inp, outp), daemon=True).start()

    def cancel_conversion(self):
        self.cancel_flag = True
        proc = getattr(self, "_active_proc", None)
        if proc is not None:
            try:
                proc.terminate()
            except Exception:
                pass
        self.progress["value"] = 0
        self.btn_start.configure(state="normal")
        self.btn_cancel.configure(state="disabled")
        self.lbl_status.configure(text="Конвертация отменена.")

    def _get_exact_fps_expr(self):
        s = self.target_fps.get().strip()
        mp3_map = {"19.14": ("44100/2304", 19.140625, 19), "15.31": ("44100/2880", 15.3125, 15), "12.76": ("44100/3456", 12.760417, 12)}
        if s in mp3_map:
            return mp3_map[s]
        v = float(s)
        return (s, v, int(round(v)))

    def _build_ffmpeg_vf(self):
        fps_expr, _, _ = self._get_exact_fps_expr()
        fit = self.fit_mode.get()
        if fit == "stretch":
            return f"fps={fps_expr},scale=256:192:flags=lanczos"
        if fit == "crop":
            return f"fps={fps_expr},scale=256:192:force_original_aspect_ratio=increase:flags=lanczos,crop=256:192"
        return f"fps={fps_expr},scale=256:192:force_original_aspect_ratio=decrease:flags=lanczos,pad=256:192:(ow-iw)/2:(oh-ih)/2:black"
    def _convert_worker(self, inp: str, outp: str):
        is_xmv = (self.container_fmt.get() == "xmv")
        temp_aud = os.path.join(tempfile.gettempdir(), f"zmv_studio_{uuid.uuid4().hex}" + (".mp3" if is_xmv else ".raw"))
        try:
            t_start = self._parse_time(self.start_time_str.get())
            t_end = self._parse_time(self.end_time_str.get())
            if t_end <= t_start:
                t_end = self.duration_sec
            clip_dur = max(0.2, t_end - t_start)
            trim_in = ["-ss", f"{t_start:.3f}"] if t_start > 0.001 else []
            trim_dur = ["-t", f"{clip_dur:.3f}"] if (t_start > 0.001 or t_end < self.duration_sec - 0.05) else []

            vol = self.volume.get()
            _, fps_val, fps_hdr = self._get_exact_fps_expr()
            FAT32_LIMIT = (4 * 1024 * 1024 * 1024) - (16 * 1024 * 1024)
            MAX_MP3_BYTES = 4 * 1024 * 1024
            TARGET_MP3_BYTES = MAX_MP3_BYTES - 32768

            if is_xmv:
                # Сохраняем выбранный пользователем битрейт (96k или 128k) и делим на vol1, vol2 при превышении 4 МБ
                split_kbps = 96 if self.audio_mode.get() == "mp3_96" else 128
                max_sec_by_mp3 = (TARGET_MP3_BYTES * 8) / (split_kbps * 1000.0)
                max_sec_by_fat32 = (FAT32_LIMIT - MAX_MP3_BYTES - 512) / max(1, fps_val * 7168)
                max_vol_sec = max(5.0, min(max_sec_by_mp3, max_sec_by_fat32))
            else:
                split_kbps = 0
                max_vol_sec = max(5.0, FAT32_LIMIT / max(1, fps_val * 7680))

            num_vols = max(1, int(np.ceil(clip_dur / max_vol_sec)))
            base_root, base_ext = os.path.splitext(outp)
            created_parts = []
            total_frames_all = 0
            start_t = time.time()
            workers = os.cpu_count() or 4
            accel_label = "GPU CUDA + Multi-CPU" if self.use_cuda.get() else "Multi-CPU"

            vf_str = self._build_ffmpeg_vf()
            hw_args = ["-hwaccel", "cuda"] if self.use_cuda.get() else []
            gpu_vf_str = vf_str
            fit_m, dith_m, is_mono = self.fit_mode.get(), self.dither_mode.get(), (self.color_mode.get() == "mono")
            br, co, sa, ga = self.brightness.get(), self.contrast.get(), self.saturation.get(), self.gamma.get()
            need_adj = (abs(br - 1.0) > 0.01 or abs(co - 1.0) > 0.01 or abs(sa - 1.0) > 0.01 or abs(ga - 1.0) > 0.01)
            need_sat = abs(sa - 1.0) > 0.01
            x_lut = np.arange(256, dtype=np.float32)
            if abs(br - 1.0) > 0.01:
                x_lut = x_lut * br
            if abs(co - 1.0) > 0.01:
                x_lut = (x_lut - 127.5) * co + 127.5
            x_lut = np.clip(x_lut, 0.0, 255.0)
            if abs(ga - 1.0) > 0.01:
                x_lut = ((x_lut / 255.0) ** (1.0 / max(0.1, ga))) * 255.0
            adj_lut = np.clip(np.rint(x_lut), 0, 255).astype(np.uint8)
            frame_bytes_len = 256 * 192 * 3

            for v_idx in range(num_vols):
                if self.cancel_flag:
                    break
                v_start = t_start + v_idx * max_vol_sec
                v_end = min(t_end, v_start + max_vol_sec)
                v_dur = max(0.2, v_end - v_start)
                if v_end <= v_start + 0.05:
                    break

                if num_vols == 1:
                    vol_out = outp
                else:
                    os.makedirs(base_root, exist_ok=True)
                    vol_out = os.path.join(base_root, f"{os.path.basename(base_root)}_vol_{v_idx + 1:02d}{base_ext}")
                created_parts.append(vol_out)
                vol_tag = f" [vol_{v_idx + 1:02d}/{num_vols:02d}]" if num_vols > 1 else ""

                v_trim_in = ["-ss", f"{v_start:.3f}"] if v_start > 0.001 else []
                v_trim_dur = ["-t", f"{v_dur:.3f}"]

                if is_xmv:
                    bitrate = f"{split_kbps}k"
                    af_args = ["-af", f"volume={vol:.2f}"] if abs(vol - 1.0) > 0.01 else []
                    self.root.after(0, lambda br=bitrate, vt=vol_tag, vd=v_dur: self.lbl_status.configure(
                        text=f"[1/2]{vt} Кодирование MP3 ({br} CBR, 44100 Гц, {vd:.1f} с)..."
                    ))
                    self._active_proc = subprocess.Popen(
                        [FFMPEG_BIN, "-y", *v_trim_in, "-i", inp, *v_trim_dur, "-vn", *af_args,
                         "-ac", "2", "-ar", "44100", "-b:a", bitrate, "-reservoir", "0",
                         "-write_id3v1", "0", "-id3v2_version", "0", temp_aud],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WIN
                    )
                    self._active_proc.wait()
                    if self.cancel_flag:
                        return
                    mp3_bytes = open(temp_aud, "rb").read() if os.path.exists(temp_aud) else b""
                    if len(mp3_bytes) > MAX_MP3_BYTES:
                        mp3_bytes = mp3_bytes[:MAX_MP3_BYTES]
                else:
                    zmv_sr = int(self.target_fps.get()) * 640
                    self.root.after(0, lambda sr=zmv_sr, vt=vol_tag, vd=v_dur: self.lbl_status.configure(
                        text=f"[1/2]{vt} Извлечение аудио {sr} Гц ({vd:.1f} с)..."
                    ))
                    nyq = max(3000, int(zmv_sr * 0.45))
                    af_zmv = f"highpass=f=75,lowpass=f={nyq},loudnorm=I=-14:TP=-1.0:LRA=7"
                    self._active_proc = subprocess.Popen(
                        [FFMPEG_BIN, "-y", *v_trim_in, "-i", inp, *v_trim_dur, "-vn", "-af", af_zmv, "-ac", "1", "-ar", str(zmv_sr), "-f", "u8", temp_aud],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WIN
                    )
                    self._active_proc.wait()
                    if self.cancel_flag:
                        return
                    raw_audio = np.fromfile(temp_aud, dtype=np.uint8) if os.path.exists(temp_aud) else np.zeros(0, dtype=np.uint8)
                    aud_mode = self.audio_mode.get()
                    aud_converted = convert_audio_samples(raw_audio, aud_mode, vol)

                proc = self._active_proc = subprocess.Popen(
                    [FFMPEG_BIN, *hw_args, *v_trim_in, "-i", inp, *v_trim_dur, "-vf", gpu_vf_str, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=NO_WIN
                )
                first_raw = proc.stdout.read(frame_bytes_len)
                if len(first_raw) < frame_bytes_len and self.use_cuda.get():
                    proc.terminate()
                    proc = self._active_proc = subprocess.Popen(
                        [FFMPEG_BIN, *v_trim_in, "-i", inp, *v_trim_dur, "-vf", vf_str, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=NO_WIN
                    )
                    first_raw = proc.stdout.read(frame_bytes_len)

                def process_one_frame(args):
                    f_idx, raw_buf = args
                    arr = np.frombuffer(raw_buf, dtype=np.uint8).reshape(192, 256, 3)
                    if need_adj:
                        arr = adj_lut[arr]
                        if need_sat:
                            af = arr.astype(np.float32)
                            lum = 0.299 * af[:, :, 0:1] + 0.587 * af[:, :, 1:2] + 0.114 * af[:, :, 2:3]
                            arr = np.clip(lum + (af - lum) * sa, 0, 255).astype(np.uint8)
                    scr_bytes, _ = rgb_to_zx_screen(arr, dither_mode=dith_m, mono=is_mono, make_preview=False)
                    if is_xmv:
                        return pack_xmv_frame(scr_bytes, f_idx, fps_val)
                    a_start, a_end, pad_val = f_idx * 640, (f_idx + 1) * 640, (0 if aud_mode == "ay" else 128)
                    aud_chunk = aud_converted[a_start:a_end] if a_end <= len(aud_converted) else (np.concatenate([aud_converted[a_start:], np.full(a_end - len(aud_converted), pad_val, dtype=np.uint8)]) if a_start < len(aud_converted) else np.full(640, pad_val, dtype=np.uint8))
                    zmv_frame = np.zeros(7680, dtype=np.uint8)
                    zmv_frame[self.scr_idx], zmv_frame[self.aud_idx] = scr_bytes, aud_chunk
                    return zmv_frame.tobytes()

                est_v_frames = max(1, int(v_dur * fps_val))
                v_frame_idx = 0
                with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
                    with open(vol_out, "wb") as fout:
                        if is_xmv:
                            fout.write(bytes(512))
                        pending = first_raw
                        while not self.cancel_flag:
                            batch = []
                            if pending is not None:
                                if len(pending) == frame_bytes_len:
                                    batch.append((v_frame_idx, pending))
                                    v_frame_idx += 1
                                pending = None
                            while len(batch) < workers * 4:
                                raw_frame = proc.stdout.read(frame_bytes_len)
                                if len(raw_frame) < frame_bytes_len:
                                    break
                                batch.append((v_frame_idx, raw_frame))
                                v_frame_idx += 1
                            if not batch:
                                break
                            for encoded_bytes in pool.map(process_one_frame, batch):
                                fout.write(encoded_bytes)
                            overall_pct = min(99.5, ((v_idx + (v_frame_idx / est_v_frames)) / num_vols) * 100.0)
                            fps_speed = (total_frames_all + v_frame_idx) / max(0.01, time.time() - start_t)
                            self.root.after(0, lambda p=overall_pct, f=v_frame_idx, tot=est_v_frames, s=fps_speed, vt=vol_tag: (
                                None if self.cancel_flag else (
                                    self.progress.configure(value=p),
                                    self.lbl_status.configure(text=f"[2/2]{vt} Кадр {f}/{tot} ({p:.1f}%) — {s:.1f} кадр/с [{accel_label}]")
                                )
                            ))
                        if is_xmv and not self.cancel_flag:
                            mp3_offset = fout.tell()
                            fout.write(mp3_bytes)
                            fout.seek(0)
                            fout.write(build_xmv_header(v_frame_idx, mp3_offset, len(mp3_bytes), fps_hdr))
                proc.wait()
                total_frames_all += v_frame_idx

            if os.path.exists(temp_aud):
                os.remove(temp_aud)
            if self.cancel_flag:
                self.root.after(0, lambda: (self.progress.configure(value=0), self.lbl_status.configure(text="Конвертация отменена.")))
            else:
                total_bytes = sum(os.path.getsize(p) for p in created_parts if os.path.exists(p))
                size_mb, total_t = total_bytes / (1024 * 1024), time.time() - start_t
                tag = "XMV1 (Видео + MP3)" if is_xmv else "ZMV"
                split_info = f" | Томов: {len(created_parts)} (vol_01..vol_{len(created_parts):02d}, MP3 <= 4 МБ @ {split_kbps}k)" if len(created_parts) > 1 else ""
                def _on_finish_ui():
                    self.progress.configure(value=100)
                    self.lbl_status.configure(text=f"Готово [{tag}]! {total_frames_all} кадров ({total_frames_all/max(1, fps_val):.1f} с @ {fps_val} fps) за {total_t:.1f} с | {size_mb:.2f} МБ{split_info}")
                    self._reset_prog_id = self.root.after(2500, lambda: self.progress.configure(value=0) if not self.converting else None)
                self.root.after(0, _on_finish_ui)
        except Exception as e:
            self.root.after(0, lambda: self.lbl_status.configure(text=f"Ошибка: {e}"))
        finally:
            self.converting = False
            self.root.after(0, lambda: (self.btn_start.configure(state="normal"), self.btn_cancel.configure(state="disabled")))

    def open_player_dialog(self):
        if getattr(self, '_dlg_open', False):
            return
        for w in self.root.winfo_children():
            if w.winfo_exists() and w.__class__.__name__ == "ZXPlayerWindow":
                w.lift(); w.focus_force(); return
        self._dlg_open = True
        try:
            init_dir = os.path.dirname(self.output_path.get()) if self.output_path.get() else APP_WORK_DIR
            from vscode_file_dialog import vscode_file_dialog
            init_dir = getattr(self, "last_play_dir", None) or init_dir
            path = vscode_file_dialog(self, title="Выберите файл .ZMV или .XMV", initialdir=init_dir, extensions={".xmv",".zmv"}, save_mode=False)
            self.last_play_dir = os.path.dirname(path) if path else getattr(self, "last_play_dir", None)
        finally:
            self._dlg_open = False
        if path and os.path.exists(path):
            ZxMoviePlayerWindow(self.root, path, self.scr_idx, self.aud_idx, FFMPEG_BIN)

def _try_send_to_running_instance(file_path: str) -> bool:
    import socket
    try:
        with socket.create_connection(("127.0.0.1", 49731), timeout=0.25) as s:
            s.sendall(file_path.encode("utf-8"))
            return True
    except Exception:
        return False

def _start_ipc_listener(root, app):
    import socket, threading
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        srv.bind(("127.0.0.1", 49731))
        srv.listen(5)
    except Exception:
        return

    def _open_or_switch(fpath: str):
        if not fpath or not os.path.exists(fpath):
            return
        for w in root.winfo_children():
            if w.winfo_exists() and w.__class__.__name__ == "ZxMoviePlayerWindow":
                w.load_file(fpath)
                return
        is_hidden = (root.state() == "withdrawn")
        ZxMoviePlayerWindow(root, fpath, app.scr_idx, app.aud_idx, FFMPEG_BIN, exit_on_close=is_hidden)

    def _loop():
        while True:
            try:
                conn, _ = srv.accept()
                with conn:
                    data = conn.recv(4096)
                    if data:
                        fpath = data.decode("utf-8", errors="ignore").strip()
                        if fpath:
                            root.after(0, lambda p=fpath: _open_or_switch(p))
            except Exception:
                break

    threading.Thread(target=_loop, daemon=True).start()

def _attach_studio_drop(root, app):
    if os.name != "nt":
        return
    try:
        import ctypes, ctypes.wintypes as wt
        hwnd = root.winfo_id()
        shell32 = ctypes.windll.shell32
        user32 = ctypes.windll.user32
        shell32.DragAcceptFiles(hwnd, True)
        GWL_WNDPROC = -4
        WM_DROPFILES = 0x0233
        WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
        user32.GetWindowLongPtrW.argtypes = [wt.HWND, ctypes.c_int]
        user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
        user32.SetWindowLongPtrW.argtypes = [wt.HWND, ctypes.c_int, ctypes.c_ssize_t]
        user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
        user32.CallWindowProcW.argtypes = [ctypes.c_ssize_t, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        user32.CallWindowProcW.restype = ctypes.c_ssize_t
        shell32.DragAcceptFiles.argtypes = [wt.HWND, wt.BOOL]
        shell32.DragQueryFileW.argtypes = [wt.HANDLE, wt.UINT, wt.LPWSTR, wt.UINT]
        shell32.DragQueryFileW.restype = wt.UINT
        shell32.DragFinish.argtypes = [wt.HANDLE]
        old_proc = user32.GetWindowLongPtrW(hwnd, GWL_WNDPROC)

        def _on_drop(fpath: str):
            if fpath.lower().endswith((".xmv", ".zmv")):
                for w in root.winfo_children():
                    if w.winfo_exists() and w.__class__.__name__ == "ZxMoviePlayerWindow":
                        w.load_file(fpath)
                        return
                ZxMoviePlayerWindow(root, fpath, app.scr_idx, app.aud_idx, FFMPEG_BIN, exit_on_close=False)
            else:
                app.video_path.set(fpath)
                if hasattr(app, "_on_input_selected"):
                    app._on_input_selected(fpath)

        def _wnd_proc(h, msg, wp, lp):
            if msg == WM_DROPFILES:
                cnt = shell32.DragQueryFileW(wp, 0xFFFFFFFF, None, 0)
                if cnt > 0:
                    buf = ctypes.create_unicode_buffer(1024)
                    shell32.DragQueryFileW(wp, 0, buf, 1024)
                    fpath = buf.value
                    if fpath and os.path.isfile(fpath):
                        root.after(10, lambda p=fpath: _on_drop(p))
                shell32.DragFinish(wp)
                return 0
            return user32.CallWindowProcW(old_proc, h, msg, wp, lp)

        cb_ref = WNDPROC(_wnd_proc)
        root._dnd_cb_ref = cb_ref
        user32.SetWindowLongPtrW(hwnd, GWL_WNDPROC, ctypes.cast(cb_ref, ctypes.c_void_p).value)
    except Exception:
        pass

if __name__ == "__main__":
    import sys
    open_arg = ""
    for arg in sys.argv[1:]:
        if os.path.isfile(arg) and arg.lower().endswith((".xmv", ".zmv")):
            open_arg = os.path.abspath(arg)
            break
    if open_arg and _try_send_to_running_instance(open_arg):
        sys.exit(0)
    root = tk.Tk()
    app = ZmvConverterApp(root)
    _start_ipc_listener(root, app)
    _attach_studio_drop(root, app)
    if open_arg:
        root.withdraw()
        ZxMoviePlayerWindow(root, open_arg, app.scr_idx, app.aud_idx, FFMPEG_BIN, exit_on_close=True)
    root.mainloop()





