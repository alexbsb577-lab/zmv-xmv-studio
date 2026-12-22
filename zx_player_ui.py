import ctypes
import io
import os
import time
import struct
import wave
import subprocess
import tkinter as tk
from tkinter import ttk
import numpy as np
from PIL import Image, ImageTk

NO_WIN = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0

ZX_PALETTE = np.array([(
    (255 if (i & 8) else 205) if (i & 2) else 0,
    (255 if (i & 8) else 205) if (i & 4) else 0,
    (255 if (i & 8) else 205) if (i & 1) else 0
) for i in range(16)], dtype=np.uint8)

AY_VOL_TO_PCM = np.array([0, 3, 5, 7, 10, 15, 21, 30, 42, 60, 85, 118, 155, 195, 230, 255], dtype=np.uint8)

def zx_scr_to_rgb(scr_6912: bytes) -> np.ndarray:
    buf = np.frombuffer(scr_6912[:6912], dtype=np.uint8)
    pix = buf[:6144]
    attr = buf[6144:].reshape(24, 32)
    out = np.zeros((192, 256, 3), dtype=np.uint8)
    for y in range(192):
        row_off = ((y & 0xC0) << 5) | ((y & 0x07) << 8) | ((y & 0x38) << 2)
        bits = np.unpackbits(pix[row_off:row_off + 32])
        a_row = attr[y >> 3]
        bright = (a_row >> 3) & 0x08
        ink = ZX_PALETTE[(a_row & 0x07) | bright]
        paper = ZX_PALETTE[((a_row >> 3) & 0x07) | bright]
        out[y] = np.where(bits[:, None] == 1, np.repeat(ink, 8, axis=0), np.repeat(paper, 8, axis=0))
    return out


class _WinMMStreamer:
    def __init__(self):
        self.is_win = (os.name == "nt")
        self.winmm = ctypes.windll.winmm if self.is_win else None
        self.hwo = ctypes.c_void_p() if self.is_win else None
        self.hdr = None
        self.buf = None
        self.opened = False
        self._linux_proc = None

    def stop(self):
        if self.is_win:
            if self.opened and self.hwo:
                try:
                    self.winmm.waveOutReset(self.hwo)
                    if self.hdr is not None:
                        self.winmm.waveOutUnprepareHeader(self.hwo, ctypes.byref(self.hdr), ctypes.sizeof(self.hdr))
                    self.winmm.waveOutClose(self.hwo)
                except Exception:
                    pass
            self.hwo = ctypes.c_void_p()
            self.hdr = None
            self.buf = None
            self.opened = False
        else:
            if self._linux_proc is not None:
                try:
                    self._linux_proc.terminate()
                    self._linux_proc.wait(timeout=0.2)
                except Exception:
                    try: self._linux_proc.kill()
                    except Exception: pass
                self._linux_proc = None

    def play(self, pcm_bytes: bytes, sample_rate: int, channels: int = 1, bits: int = 8):
        self.stop()
        if not pcm_bytes:
            return
        if not self.is_win:
            import threading
            import shutil
            if shutil.which("paplay"):
                fmt = "u8" if bits == 8 else "s16le"
                cmd = ["paplay", "--raw", f"--format={fmt}", f"--rate={int(sample_rate)}", f"--channels={int(channels)}"]
            else:
                fmt = "u8" if bits == 8 else "s16le"
                ch = "mono" if int(channels) == 1 else "stereo"
                cmd = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "error",
                       "-f", fmt, "-ar", str(int(sample_rate)), "-ch_layout", ch, "-i", "pipe:0"]
            try:
                proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                self._linux_proc = proc
                def _feed():
                    try:
                        proc.stdin.write(pcm_bytes)
                        proc.stdin.close()
                    except Exception:
                        pass
                threading.Thread(target=_feed, daemon=True).start()
            except Exception:
                pass
            return

        class WAVEFORMATEX(ctypes.Structure):
            _fields_ = [
                ("wFormatTag", ctypes.c_ushort),
                ("nChannels", ctypes.c_ushort),
                ("nSamplesPerSec", ctypes.c_uint),
                ("nAvgBytesPerSec", ctypes.c_uint),
                ("nBlockAlign", ctypes.c_ushort),
                ("wBitsPerSample", ctypes.c_ushort),
                ("cbSize", ctypes.c_ushort),
            ]
        class WAVEHDR(ctypes.Structure):
            _fields_ = [
                ("lpData", ctypes.c_char_p),
                ("dwBufferLength", ctypes.c_uint),
                ("dwBytesRecorded", ctypes.c_uint),
                ("dwUser", ctypes.c_void_p),
                ("dwFlags", ctypes.c_uint),
                ("dwLoops", ctypes.c_uint),
                ("lpNext", ctypes.c_void_p),
                ("reserved", ctypes.c_void_p),
            ]
        block_align = channels * (bits // 8)
        wfx = WAVEFORMATEX(1, channels, sample_rate, sample_rate * block_align, block_align, bits, 0)
        hwo = ctypes.c_void_p()
        res = self.winmm.waveOutOpen(ctypes.byref(hwo), 0xFFFFFFFF, ctypes.byref(wfx), 0, 0, 0)
        if res != 0:
            return
        self.buf = ctypes.create_string_buffer(pcm_bytes, len(pcm_bytes))
        self.hdr = WAVEHDR(ctypes.cast(self.buf, ctypes.c_char_p), len(pcm_bytes), 0, None, 0, 0, None, None)
        self.hwo = hwo
        self.opened = True
        self.winmm.waveOutPrepareHeader(self.hwo, ctypes.byref(self.hdr), ctypes.sizeof(self.hdr))
        self.winmm.waveOutWrite(self.hwo, ctypes.byref(self.hdr), ctypes.sizeof(self.hdr))

def _attach_win32_drop(widget, callback):
    if os.name != "nt":
        return
    try:
        import ctypes.wintypes as wt
        hwnd = widget.winfo_id()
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

        def _wnd_proc(h, msg, wp, lp):
            if msg == WM_DROPFILES:
                cnt = shell32.DragQueryFileW(wp, 0xFFFFFFFF, None, 0)
                if cnt > 0:
                    buf = ctypes.create_unicode_buffer(1024)
                    shell32.DragQueryFileW(wp, 0, buf, 1024)
                    fpath = buf.value
                    if fpath and fpath.lower().endswith((".xmv", ".zmv")):
                        widget.after(10, lambda p=fpath: callback(p))
                shell32.DragFinish(wp)
                return 0
            return user32.CallWindowProcW(old_proc, h, msg, wp, lp)

        cb_ref = WNDPROC(_wnd_proc)
        widget._dnd_cb_ref = cb_ref
        user32.SetWindowLongPtrW(hwnd, GWL_WNDPROC, ctypes.cast(cb_ref, ctypes.c_void_p).value)
    except Exception:
        pass

class ZxMoviePlayerWindow(tk.Toplevel):
    def __init__(self, master, file_path: str, scr_idx, aud_idx, ffmpeg_bin: str, exit_on_close: bool = False):
        super().__init__(master)
        self.exit_on_close = exit_on_close
        self.is_fullscreen = False
        self._disp_w = 512
        self._disp_h = 384
        self.title(f"Плеер ZX Movie — {os.path.basename(file_path)}")
        self.resizable(False, False)
        self.file_path = file_path
        self.scr_idx = scr_idx
        self.aud_idx = aud_idx
        self.ffmpeg_bin = ffmpeg_bin

        self.f = open(file_path, "rb")
        self.file_size = os.path.getsize(file_path)
        hdr = self.f.read(18)
        self.is_xmv = (len(hdr) >= 18 and hdr[:4] == b"XMV1")

        self.wav_tmp = None
        self.playing = False
        self.paused = False
        self.cur_frame = 0
        self.start_wall = 0.0
        self.base_frame = 0
        self.after_id = None
        self.zmv_ay_mode = tk.BooleanVar(value=file_path.lower().endswith("_ay.zmv"))

        if self.is_xmv:
            self.fps = {19: 19.140625, 15: 15.3125, 12: 12.760417}.get(hdr[4], max(1, hdr[4]))
            self.total_frames, self.mp3_off, self.mp3_size = struct.unpack("<III", hdr[6:18])
            self._prepare_xmv_audio()
        else:
            self.fps = 25
            self.total_frames = max(1, self.file_size // 7680)
            self._prepare_zmv_audio()

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.play_from(0)

    def _prepare_xmv_audio(self):
        if self.mp3_size == 0 or self.mp3_off >= self.file_size:
            return
        self.wav_tmp = self.file_path + ".xmv_mem"
        self._cached_wav_path = "__mem_xmv__"
        try:
            with open(self.file_path, "rb") as fx:
                fx.seek(self.mp3_off)
                head_mp3 = fx.read(min(self.mp3_size, 65536))
            cmd_fast = [
                self.ffmpeg_bin, "-nostdin", "-loglevel", "error",
                "-i", "pipe:0", "-t", "2.5", "-f", "s16le", "-acodec", "pcm_s16le",
                "-ac", "2", "-ar", "22050", "pipe:1"
            ]
            p0 = subprocess.Popen(cmd_fast, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=NO_WIN)
            head_pcm, _ = p0.communicate(input=head_mp3, timeout=3)
            if head_pcm:
                self._wav_pcm = head_pcm
                self._wav_params = wave._wave_params(2, 2, 22050, len(head_pcm) // 4, "NONE", "not compressed")
        except Exception:
            self._wav_pcm = None

        import threading
        def _decode_xmv_bg():
            try:
                with open(self.file_path, "rb") as fx:
                    fx.seek(self.mp3_off)
                    mp3_data = fx.read(self.mp3_size)
                cmd = [
                    self.ffmpeg_bin, "-nostdin", "-loglevel", "error",
                    "-i", "pipe:0", "-f", "s16le", "-acodec", "pcm_s16le",
                    "-ac", "2", "-ar", "22050", "pipe:1"
                ]
                proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=NO_WIN)
                pcm_bytes, _ = proc.communicate(input=mp3_data, timeout=15)
                if pcm_bytes and self.winfo_exists():
                    had_head = (self._wav_pcm is not None)
                    self._wav_pcm = pcm_bytes
                    self._wav_params = wave._wave_params(2, 2, 22050, len(pcm_bytes) // 4, "NONE", "not compressed")
                    if self.playing and not self.paused:
                        self.after(0, lambda: self._start_audio_at(self.cur_frame) if (self.playing and not self.paused) else None)
            except Exception:
                pass
        threading.Thread(target=_decode_xmv_bg, daemon=True).start()

    def _prepare_zmv_audio(self):
        try:
            if getattr(self, "_zmv_pcm_8", None) is None:
                mm = np.memmap(self.file_path, dtype=np.uint8, mode="r", shape=(self.total_frames, 7680))
                raw_aud = np.array(mm[:, self.aud_idx].reshape(-1), copy=True)
                del mm
                is_ay_auto = bool(raw_aud.max() <= 15)
                if not self.file_path.lower().endswith("_ay.zmv") and is_ay_auto:
                    self.zmv_ay_mode.set(True)
                self._zmv_pcm_8 = (raw_aud * 17).astype(np.uint8).tobytes() if is_ay_auto else raw_aud.tobytes()
                self._zmv_pcm_ay = AY_VOL_TO_PCM[raw_aud & 0x0F].tobytes()
            self._wav_pcm = self._zmv_pcm_ay if self.zmv_ay_mode.get() else self._zmv_pcm_8
            self._wav_params = wave._wave_params(1, 1, self.fps * 640, len(self._wav_pcm), "NONE", "not compressed")
            self._cached_wav_path = "__mem_zmv__"
            self.wav_tmp = self.file_path + ".zmv_mem"
        except Exception:
            self.wav_tmp = None
            self._wav_pcm = None

    def _build_ui(self):
        c_bg, c_panel, c_hdr, c_brd = "#1e1e1e", "#252526", "#2d2d30", "#3a3a3d"
        self.overrideredirect(True)
        self.configure(bg=c_brd)
        self.attributes("-topmost", True)

        self._box = tk.Frame(self, bg=c_bg)
        self._box.pack(fill="both", expand=True, padx=1, pady=1)
        box = self._box

        self._hdr = tk.Frame(box, bg=c_hdr, height=30)
        self._hdr.pack(fill="x")
        self._hdr.pack_propagate(False)
        hdr = self._hdr

        try:
            from vscode_theme import _create_wave_film_icon
            self._p_icon = _create_wave_film_icon(22)
            tk.Label(hdr, image=self._p_icon, bg=c_hdr).pack(side="left", padx=(8, 6), pady=4)
        except Exception:
            pass

        btn_x = tk.Label(hdr, text="✕", bg=c_hdr, fg="#a8a8a8", width=4, font=("Segoe UI", 9))
        btn_x.pack(side="right", fill="y")

        self._lbl_t = tk.Label(hdr, text=f"ZX MOVIE PLAYER  —  {(os.path.basename(self.file_path)[:37] + "...") if len(os.path.basename(self.file_path)) > 40 else os.path.basename(self.file_path)}",
                         bg=c_hdr, fg="#b0b0b0", font=("Segoe UI", 8, "bold"))
        self._lbl_t.pack(side="left", pady=5)

        drag = {"x": 0, "y": 0}
        def s_drag(e): drag["x"], drag["y"] = e.x, e.y
        def m_drag(e): self.geometry(f"+{self.winfo_x() + e.x - drag['x']}+{self.winfo_y() + e.y - drag['y']}")
        hdr.bind("<ButtonPress-1>", s_drag); hdr.bind("<B1-Motion>", m_drag)
        self._lbl_t.bind("<ButtonPress-1>", s_drag); self._lbl_t.bind("<B1-Motion>", m_drag)
        btn_x.bind("<Enter>", lambda e: btn_x.configure(bg="#c42b1c", fg="#e0e0e0"))
        btn_x.bind("<Leave>", lambda e: btn_x.configure(bg=c_hdr, fg="#a8a8a8"))
        btn_x.bind("<Button-1>", lambda e: self._on_close())

        self._scr_wrap = tk.Frame(box, bg=c_panel, bd=0, highlightthickness=1, highlightbackground=c_brd)
        self._scr_wrap.pack(padx=10, pady=(10, 6))
        self.lbl_screen = tk.Label(self._scr_wrap, bg="#000000", width=512, height=384, bd=0)
        self.lbl_screen.pack(padx=4, pady=4)
        self.lbl_screen.bind("<Double-Button-1>", lambda e: self.toggle_fullscreen())

        self._ctrl_box = tk.Frame(box, bg=c_panel, bd=0, highlightthickness=1, highlightbackground=c_brd)
        self._ctrl_box.pack(fill="x", padx=10, pady=(0, 8))
        ctrl_box = self._ctrl_box

        bar = ttk.Frame(ctrl_box, style="Panel.TFrame")
        bar.pack(fill="x", padx=8, pady=6)
        self.btn_pause = ttk.Button(bar, text="Пауза", width=10, command=self.toggle_pause)
        self.btn_pause.pack(side="left")
        self.seek_var = tk.DoubleVar(value=0.0)
        self.scale = ttk.Scale(bar, from_=0, to=max(1, self.total_frames - 1), variable=self.seek_var, command=self._on_user_seek)
        self.scale.bind("<ButtonRelease-1>", lambda e: self.play_from(self.cur_frame, delay_audio=False))
        self.scale.pack(side="left", fill="x", expand=True, padx=10)
        self.btn_fs = ttk.Button(bar, text="⛶ Полный экран", width=15, command=self.toggle_fullscreen)
        self.btn_fs.pack(side="right", padx=(6, 0))
        self.lbl_info = tk.Label(bar, text="00:00 / 00:00", bg=c_panel, fg="#9cdcfe", font=("Consolas", 9), width=22, anchor="e")
        self.lbl_info.pack(side="right")

        if not self.is_xmv:
            self._bar2 = ttk.Frame(ctrl_box, style="Panel.TFrame")
            bar2 = self._bar2
            bar2.pack(fill="x", padx=8, pady=(0, 6))
            ttk.Label(bar2, text="FPS .ZMV:").pack(side="left")
            self.fps_var = tk.StringVar(value="25")
            cb = ttk.Combobox(bar2, textvariable=self.fps_var, state="readonly", width=6,
                              values=["12", "14", "15", "16", "17", "18", "20", "23", "25"])
            cb.pack(side="left", padx=6)
            cb.bind("<<ComboboxSelected>>", lambda e: (self.focus_set(), self._on_zmv_params_change()))
            ttk.Checkbutton(bar2, text="Режим звука AY Ch.B (4-bit)", variable=self.zmv_ay_mode,
                            command=self._on_zmv_params_change).pack(side="left", padx=10)

        self.bind("<Escape>", lambda e: self.toggle_fullscreen() if self.is_fullscreen else self._on_close())
        self.bind("<f>", lambda e: self.toggle_fullscreen())
        self.bind("<F>", lambda e: self.toggle_fullscreen())
        self.bind("<Alt-Return>", lambda e: self.toggle_fullscreen())
        self.bind("<space>", lambda e: self.toggle_pause())
        self.update_idletasks()
        px = self.master.winfo_x() + max(20, (self.master.winfo_width() - self.winfo_width()) // 2)
        py = self.master.winfo_y() + max(20, (self.master.winfo_height() - self.winfo_height()) // 2)
        self.geometry(f"+{px}+{py}")
        _attach_win32_drop(self, self.load_file)

    def _on_zmv_params_change(self):
        if getattr(self, "_param_pause_id", None):
            self.after_cancel(self._param_pause_id)
            self._param_pause_id = None
        if self.after_id:
            self.after_cancel(self.after_id)
            self.after_id = None
        self._seek_seq = getattr(self, "_seek_seq", 0) + 1
        if getattr(self, "_aud_chunk_id", None):
            self.after_cancel(self._aud_chunk_id)
            self._aud_chunk_id = None
        self.fps = int(self.fps_var.get())
        def _resume_after_recalc():
            self._param_pause_id = None
            if not self.winfo_exists():
                return
            self._prepare_zmv_audio()
            if self.playing and not self.paused:
                self.play_from(self.cur_frame, delay_audio=False)
            else:
                self._show_frame(self.cur_frame)
        self._param_pause_id = self.after(35, _resume_after_recalc)

    def _ensure_wav_cache(self):
        if getattr(self, "_cached_wav_path", None) in ("__mem_zmv__", "__mem_xmv__"):
            return
        if not self.wav_tmp or not os.path.exists(self.wav_tmp):
            self._wav_pcm = None
            return
        if getattr(self, "_cached_wav_path", None) == self.wav_tmp and getattr(self, "_wav_pcm", None) is not None:
            return
        try:
            with wave.open(self.wav_tmp, "rb") as wr:
                self._wav_params = wr.getparams()
                self._wav_pcm = wr.readframes(wr.getnframes())
            self._cached_wav_path = self.wav_tmp
        except Exception:
            self._wav_pcm = None

    def _get_exact_sec_for_frame(self, frame_idx: int) -> float:
        if self.is_xmv and 0 <= frame_idx < self.total_frames:
            try:
                self.f.seek(512 + frame_idx * 7168 + 6916)
                raw_ms = self.f.read(4)
                if len(raw_ms) == 4:
                    ms_val = struct.unpack("<I", raw_ms)[0]
                    if ms_val > 0 or frame_idx == 0:
                        return ms_val / 1000.0
            except Exception:
                pass
        return frame_idx / max(1.0, float(self.fps))

    def _start_audio_at(self, frame_idx: int):
        if getattr(self, "_aud_debounce_id", None):
            self.after_cancel(self._aud_debounce_id)
            self._aud_debounce_id = None
        if getattr(self, "_aud_chunk_id", None):
            self.after_cancel(self._aud_chunk_id)
            self._aud_chunk_id = None
        self._ensure_wav_cache()
        if not getattr(self, "_wav_pcm", None):
            self._stop_audio()
            return

        p = self._wav_params
        sec_off = self._get_exact_sec_for_frame(frame_idx)
        byte_off = min(int(round(sec_off * p.framerate)) * p.nchannels * p.sampwidth, len(self._wav_pcm))
        if byte_off >= len(self._wav_pcm):
            self._stop_audio()
            return

        if not hasattr(self, "_winmm"):
            self._winmm = _WinMMStreamer()
        if self.playing and not self.paused:
            self._winmm.play(self._wav_pcm[byte_off:], p.framerate, p.nchannels, p.sampwidth * 8)
            self.base_frame = frame_idx
            self.cur_frame = frame_idx
            self.start_wall = time.perf_counter()

    def _stop_audio(self):
        if hasattr(self, "_winmm"):
            self._winmm.stop()

    def toggle_fullscreen(self):
        self.is_fullscreen = not self.is_fullscreen
        if self.is_fullscreen:
            self._win_geom = self.geometry()
            sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
            target_h = sh
            target_w = int(round(target_h * 4.0 / 3.0))
            if target_w > sw:
                target_w = sw
                target_h = int(round(target_w * 3.0 / 4.0))
            self._disp_w, self._disp_h = target_w, target_h
            self._hdr.pack_forget()
            self._ctrl_box.pack_forget()
            self._box.pack_configure(padx=0, pady=0)
            self._box.configure(bg="#000000")
            self._scr_wrap.pack_configure(padx=0, pady=0, fill="both", expand=True)
            self._scr_wrap.configure(bg="#000000", highlightthickness=0)
            self.lbl_screen.configure(width=sw, height=sh, bg="#000000")
            self.lbl_screen.pack_configure(padx=0, pady=0, expand=True)
            self.geometry(f"{sw}x{sh}+0+0")
        else:
            self._disp_w, self._disp_h = 512, 384
            self._box.configure(bg="#1e1e1e")
            self._box.pack_configure(padx=1, pady=1)
            self._scr_wrap.pack_forget()
            self._hdr.pack(fill="x")
            self._scr_wrap.configure(bg="#252526", highlightthickness=1)
            self._scr_wrap.pack(padx=10, pady=(10, 6), fill="none", expand=False)
            self.lbl_screen.configure(width=512, height=384, bg="#000000")
            self.lbl_screen.pack_configure(padx=4, pady=4, expand=False)
            self._ctrl_box.pack(fill="x", padx=10, pady=(0, 8))
            if getattr(self, "_win_geom", None):
                self.geometry(self._win_geom)
        self._show_frame(self.cur_frame)

    def _show_frame(self, idx: int):
        idx = max(0, min(self.total_frames - 1, idx))
        if self.is_xmv:
            self.f.seek(512 + idx * 7168)
            scr = self.f.read(6912)
        else:
            self.f.seek(idx * 7680)
            blk = np.frombuffer(self.f.read(7680), dtype=np.uint8)
            if len(blk) < 7680: return
            scr = blk[self.scr_idx].tobytes()
        if len(scr) == 6912:
            img = Image.fromarray(zx_scr_to_rgb(scr), "RGB").resize((self._disp_w, self._disp_h), Image.NEAREST)
            self._tk_img = ImageTk.PhotoImage(img)
            self.lbl_screen.configure(image=self._tk_img)
        cur_s, tot_s = idx / max(1, self.fps), self.total_frames / max(1, self.fps)
        fmt = "XMV1" if self.is_xmv else "ZMV"
        self.lbl_info.configure(text=f"[{fmt} {self.fps}fps] {int(cur_s)//60:02d}:{int(cur_s)%60:02d} / {int(tot_s)//60:02d}:{int(tot_s)%60:02d}")

    def load_file(self, new_path: str):
        if not new_path or not os.path.exists(new_path):
            return
        self.playing = False
        if self.after_id:
            try: self.after_cancel(self.after_id)
            except Exception: pass
            self.after_id = None
        self._stop_audio()
        try: self.f.close()
        except Exception: pass

        self.file_path = new_path
        self.title(f"Плеер ZX Movie — {os.path.basename(new_path)}")
        if hasattr(self, "_lbl_t"):
            bn = os.path.basename(new_path)
            self._lbl_t.configure(text=f"ZX MOVIE PLAYER  —  {(bn[:37] + '...') if len(bn) > 40 else bn}")

        self.f = open(new_path, "rb")
        self.file_size = os.path.getsize(new_path)
        hdr = self.f.read(18)
        self.is_xmv = (len(hdr) >= 18 and hdr[:4] == b"XMV1")
        self._wav_pcm = None
        self._cached_wav_path = None
        self._zmv_pcm_8 = None
        self.zmv_ay_mode.set(new_path.lower().endswith("_ay.zmv"))

        if self.is_xmv:
            self.fps = {19: 19.140625, 15: 15.3125, 12: 12.760417}.get(hdr[4], max(1, hdr[4]))
            self.total_frames, self.mp3_off, self.mp3_size = struct.unpack("<III", hdr[6:18])
            if hasattr(self, "_bar2"):
                self._bar2.pack_forget()
            self._prepare_xmv_audio()
        else:
            self.fps = 25
            self.total_frames = max(1, self.file_size // 7680)
            if hasattr(self, "_bar2") and not self.is_fullscreen:
                self._bar2.pack(fill="x", padx=8, pady=(0, 6))
            self._prepare_zmv_audio()

        self.scale.configure(to=max(1, self.total_frames - 1))
        self.lift()
        self.focus_force()
        self.play_from(0)

    def play_from(self, frame_idx: int, delay_audio: bool = False):
        self._is_first_chunk = True
        if self.after_id: self.after_cancel(self.after_id); self.after_id = None
        if getattr(self, "_aud_debounce_id", None):
            self.after_cancel(self._aud_debounce_id)
            self._aud_debounce_id = None
        self.cur_frame = max(0, min(self.total_frames - 1, frame_idx))
        self.base_frame = self.cur_frame; self.paused = False; self.playing = True
        self.btn_pause.configure(text="Пауза")
        self._show_frame(self.cur_frame)
        self._internal_seek = True
        self.seek_var.set(self.cur_frame)
        self._internal_seek = False
        if delay_audio:
            self._seek_seq = getattr(self, "_seek_seq", 0) + 1
            if getattr(self, "_aud_chunk_id", None):
                self.after_cancel(self._aud_chunk_id)
                self._aud_chunk_id = None
            self._aud_debounce_id = self.after(45, lambda f=self.cur_frame: self._start_audio_at(f))
        else:
            self._start_audio_at(self.cur_frame)
        self.start_wall = time.perf_counter()
        self._tick()

    def _tick(self):
        self.after_id = None
        if not self.playing or self.paused or not self.winfo_exists(): return
        elapsed = time.perf_counter() - self.start_wall
        target = self.base_frame + int(elapsed * self.fps)
        if target >= self.total_frames:
            self.playing = False; self._stop_audio(); self.btn_pause.configure(text="Повтор"); return
        if target != self.cur_frame:
            self.cur_frame = target
            self._show_frame(self.cur_frame)
            self._internal_seek = True
            self.seek_var.set(self.cur_frame)
            self._internal_seek = False
        next_frame_t = (self.cur_frame + 1 - self.base_frame) / max(1, self.fps)
        wait_ms = max(15, int((next_frame_t - elapsed) * 1000))
        self.after_id = self.after(wait_ms, self._tick)

    def toggle_pause(self):
        if not self.playing: self.play_from(0); return
        if not self.paused:
            self.paused = True
            if self.after_id: self.after_cancel(self.after_id); self.after_id = None
            if getattr(self, "_aud_debounce_id", None): self.after_cancel(self._aud_debounce_id); self._aud_debounce_id = None
            self._stop_audio()
            self.btn_pause.configure(text="Продолжить")
        else:
            self.play_from(self.cur_frame)

    def _on_user_seek(self, val):
        if getattr(self, "_internal_seek", False):
            return
        if self.winfo_exists():
            f_idx = int(float(val))
            if abs(f_idx - self.cur_frame) >= 1:
                self.play_from(f_idx, delay_audio=True)

    def _on_close(self):
        self.playing = False
        self._seek_seq = getattr(self, "_seek_seq", 0) + 1
        if self.after_id:
            try: self.after_cancel(self.after_id)
            except Exception: pass
        if getattr(self, "_aud_debounce_id", None):
            try: self.after_cancel(self._aud_debounce_id)
            except Exception: pass
        if getattr(self, "_aud_chunk_id", None):
            try: self.after_cancel(self._aud_chunk_id)
            except Exception: pass
        try:
            self.withdraw()
            self.update_idletasks()
        except Exception:
            pass
        try: self.f.close()
        except Exception: pass
        all_tmp = set(getattr(self, "_tmp_files", set()))
        if self.wav_tmp:
            all_tmp.update([self.wav_tmp, self.wav_tmp + ".part.wav", self.wav_tmp + ".part_0.wav", self.wav_tmp + ".part_1.wav"])
        import threading
        if hasattr(self, "_winmm"):
            try: self._winmm.stop()
            except Exception: pass
        def _cleanup_bg():
            for p in all_tmp:
                if p and os.path.exists(p):
                    try: os.remove(p)
                    except Exception: pass
        threading.Thread(target=_cleanup_bg, daemon=True).start()
        self.destroy()
        if getattr(self, 'exit_on_close', False):
            try: self.master.destroy()
            except Exception: pass



