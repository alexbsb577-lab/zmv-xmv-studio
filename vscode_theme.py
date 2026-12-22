import os
import math
import tkinter as tk
from tkinter import ttk

def _create_wave_film_icon(size=24):
    img = tk.PhotoImage(width=size, height=size)
    img.put("#2d2d30", to=(0, 0, size, size))

    # Изогнутая волной киноплёнка с перфорацией
    for x in range(2, size - 2):
        wave = int(round((size * 0.09) * math.sin((x - 2) * 0.34)))
        y_top = int(size * 0.38) + wave
        y_bot = int(size * 0.82) + wave
        for y in range(y_top, y_bot):
            if 0 <= y < size:
                cut_depth = max(0, 6 - abs(x - int(size * 0.58)) * 2)
                if y < y_top + cut_depth:
                    continue
                img.put("#2b7bb9", (x, y))
        if x % 4 in (1, 2) and abs(x - int(size * 0.58)) > 2:
            if 0 <= y_top + 2 < size:
                img.put("#9a9a9e", (x, y_top + 2))
            if 0 <= y_bot - 3 < size:
                img.put("#9a9a9e", (x, y_bot - 3))

    # Ножницы сверху, надрезающие плёнку
    cx, cy = int(size * 0.58), int(size * 0.32)
    for dx in (-4, -3, 3, 4):
        for dy in (-5, -4):
            if 0 <= cx + dx < size and 0 <= cy + dy < size:
                img.put("#b5896b", (cx + dx, cy + dy))
    for step in range(-3, 5):
        for px, py in ((cx + step - 1, cy + step), (cx - step + 1, cy + step)):
            if 0 <= px < size and 0 <= py < size:
                img.put("#c8c8cc", (px, py))
    return img

def _setup_frameless_window(app, title_bar):
    if os.name == 'nt':
        app.root.overrideredirect(True)
    app._is_maximized = False
    app._normal_geom = None
    app._drag_x = 0
    app._drag_y = 0

    try:
        import ctypes
        app.root.update_idletasks()
        if os.name != 'nt': return
        hwnd = ctypes.windll.user32.GetParent(app.root.winfo_id())
        style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
        style = (style & ~0x00000080) | 0x00040000
        ctypes.windll.user32.SetWindowLongW(hwnd, -20, style)
        app.root.withdraw()
        app.root.after(10, app.root.deiconify)
    except Exception:
        pass

    def start_move(e):
        if not app._is_maximized:
            app._drag_x, app._drag_y = e.x, e.y

    def do_move(e):
        if not app._is_maximized:
            x = app.root.winfo_x() + (e.x - app._drag_x)
            y = app.root.winfo_y() + (e.y - app._drag_y)
            app.root.geometry(f"+{x}+{y}")

    def toggle_max():
        if not app._is_maximized:
            app._normal_geom = app.root.geometry()
            sw, sh = app.root.winfo_screenwidth(), app.root.winfo_screenheight() - 40
            app.root.geometry(f"{sw}x{sh}+0+0")
            app._is_maximized = True
            btn_max.configure(text="❐")
        else:
            if app._normal_geom:
                app.root.geometry(app._normal_geom)
            app._is_maximized = False
            btn_max.configure(text="□")

    def minimize_win():
        app.root.overrideredirect(False)
        app.root.iconify()
        def on_restore(ev):
            if app.root.state() == "normal":
                app.root.overrideredirect(True)
                app.root.unbind("<Map>")
        app.root.bind("<Map>", on_restore)

    title_bar.bind("<ButtonPress-1>", start_move)
    title_bar.bind("<B1-Motion>", do_move)
    title_bar.bind("<Double-Button-1>", lambda e: toggle_max())

    btn_close = tk.Label(title_bar, text="✕", bg=app.c_header, fg="#a8a8a8", width=4, font=("Segoe UI", 9))
    btn_close.pack(side="right", fill="y")
    btn_close.bind("<Enter>", lambda e: btn_close.configure(bg="#c42b1c", fg="#e0e0e0"))
    btn_close.bind("<Leave>", lambda e: btn_close.configure(bg=app.c_header, fg="#a8a8a8"))
    btn_close.bind("<Button-1>", lambda e: app.root.destroy())

    btn_max = tk.Label(title_bar, text="□", bg=app.c_header, fg="#a8a8a8", width=4, font=("Segoe UI", 9))
    btn_max.pack(side="right", fill="y")
    btn_max.bind("<Enter>", lambda e: btn_max.configure(bg="#3e3e42", fg="#d0d0d0"))
    btn_max.bind("<Leave>", lambda e: btn_max.configure(bg=app.c_header, fg="#a8a8a8"))
    btn_max.bind("<Button-1>", lambda e: toggle_max())

    btn_min = tk.Label(title_bar, text="—", bg=app.c_header, fg="#a8a8a8", width=4, font=("Segoe UI", 9))
    btn_min.pack(side="right", fill="y")
    btn_min.bind("<Enter>", lambda e: btn_min.configure(bg="#3e3e42", fg="#d0d0d0"))
    btn_min.bind("<Leave>", lambda e: btn_min.configure(bg=app.c_header, fg="#a8a8a8"))
    btn_min.bind("<Button-1>", lambda e: minimize_win())

def build_vscode_ui(app):
    app.c_bg        = "#1e1e1e"
    app.c_panel     = "#252526"
    app.c_header    = "#2d2d30"
    app.c_input     = "#333337"
    app.c_border    = "#3a3a3d"
    app.c_fg        = "#a6a6a6"
    app.c_fg_soft   = "#bdbdbd"
    app.c_muted     = "#787878"
    app.c_accent    = "#1f6fa8"
    app.c_accent_h  = "#2982c2"
    app.c_btn       = "#2d2d30"
    app.c_btn_h     = "#3a3a3e"

    app.root.configure(bg=app.c_border)
    app._win_icon = _create_wave_film_icon(32)
    app._bar_icon = _create_wave_film_icon(22)
    try:
        app.root.iconphoto(True, app._win_icon)
    except Exception:
        pass

    style = ttk.Style(app.root)
    try:
        style.theme_use("clam")
    except Exception:
        pass

    style.configure(".", background=app.c_bg, foreground=app.c_fg, font=("Segoe UI", 9))
    style.configure("TFrame", background=app.c_bg)
    style.configure("Panel.TFrame", background=app.c_panel)
    style.configure("Status.TFrame", background=app.c_accent)
    style.configure("TLabelframe", background=app.c_panel, bordercolor=app.c_border,
                    lightcolor=app.c_border, darkcolor=app.c_border, relief="solid", borderwidth=1)
    style.configure("TLabelframe.Label", background=app.c_panel, foreground="#9e9e9e", font=("Segoe UI", 8, "bold"))
    style.configure("TLabel", background=app.c_panel, foreground=app.c_fg, font=("Segoe UI", 9))
    style.configure("Status.TLabel", background=app.c_accent, foreground="#d4d4d4", font=("Segoe UI", 9, "bold"))
    style.configure("TEntry", fieldbackground=app.c_input, foreground=app.c_fg_soft, insertcolor=app.c_fg_soft,
                    bordercolor=app.c_border, lightcolor=app.c_border, darkcolor=app.c_border, padding=4)
    style.configure("Code.TEntry", fieldbackground=app.c_input, foreground="#8ab8d8", insertcolor=app.c_fg_soft,
                    bordercolor=app.c_border, lightcolor=app.c_border, darkcolor=app.c_border, font=("Consolas", 9), padding=4)
    style.configure("TCombobox", fieldbackground=app.c_input, background=app.c_header, foreground=app.c_fg_soft,
                    arrowcolor="#969696", bordercolor=app.c_border, lightcolor=app.c_border, darkcolor=app.c_border, padding=4)
    style.map("TCombobox", fieldbackground=[("readonly", app.c_input)], selectbackground=[("readonly", app.c_input)],
              selectforeground=[("readonly", app.c_fg_soft)], background=[("active", app.c_btn_h)])
    style.configure("TButton", background=app.c_btn, foreground=app.c_fg_soft,
                    bordercolor=app.c_border, lightcolor=app.c_border, darkcolor=app.c_border,
                    focusthickness=0, padding=(10, 4), font=("Segoe UI", 9))
    style.map("TButton", background=[("active", app.c_btn_h), ("disabled", "#252526")], foreground=[("disabled", "#5c5c5c")])
    style.configure("Accent.TButton", background=app.c_accent, foreground="#d8d8d8",
                    bordercolor=app.c_accent, lightcolor=app.c_accent, darkcolor=app.c_accent,
                    focusthickness=0, padding=(14, 5), font=("Segoe UI", 9, "bold"))
    style.map("Accent.TButton", background=[("active", app.c_accent_h), ("disabled", "#2d2d30")], foreground=[("disabled", "#666666")])
    style.configure("TCheckbutton", background=app.c_panel, foreground=app.c_fg, indicatorcolor="#333337",
                    indicatormargin=2, font=("Segoe UI", 9))
    style.map("TCheckbutton", background=[("active", app.c_panel)], foreground=[("active", app.c_fg_soft)],
              indicatorcolor=[("selected", app.c_accent)])
    style.configure("TSeparator", background=app.c_border)
    style.configure("TScale", background=app.c_panel, troughcolor="#2e2e32", sliderlength=14,
                    bordercolor=app.c_border, lightcolor="#55555a", darkcolor="#3a3a3f")
    style.configure("Horizontal.TProgressbar", background=app.c_accent, troughcolor="#2d2d30",
                    bordercolor=app.c_border, lightcolor=app.c_border, darkcolor=app.c_border, thickness=6)

    app.root.option_add("*TCombobox*Listbox.background", app.c_panel)
    app.root.option_add("*TCombobox*Listbox.foreground", app.c_fg_soft)
    app.root.option_add("*TCombobox*Listbox.selectBackground", app.c_accent)
    app.root.option_add("*TCombobox*Listbox.selectForeground", "#d8d8d8")

    outer = tk.Frame(app.root, bg=app.c_bg)
    outer.pack(fill="both", expand=True, padx=1, pady=1)

    title_bar = tk.Frame(outer, bg=app.c_header, height=30)
    title_bar.pack(fill="x")
    title_bar.pack_propagate(False)
    tk.Label(title_bar, image=app._bar_icon, bg=app.c_header).pack(side="left", padx=(8, 6), pady=4)
    lbl_t = tk.Label(title_bar, text="ZMV / XMV STUDIO  —  ZX SPECTRUM 128K & PI-MUSICA CONVERTER   |   Разработка: Alex B5 & Gemini  |  2026  |  Build 1.5.2612",
                     bg=app.c_header, fg="#b0b0b0", font=("Segoe UI", 8, "bold"))
    lbl_t.pack(side="left", pady=4)

    _setup_frameless_window(app, title_bar)

    def _open_help():
        from help_dialog import open_help_dialog
        open_help_dialog(app)

    btn_help = tk.Label(title_bar, text="  ? Справка  ", bg=app.c_header, fg="#9cdcfe", font=("Segoe UI", 8, "bold"), cursor="hand2")
    btn_help.pack(side="right", fill="y", padx=(0, 8))
    btn_help.bind("<Enter>", lambda e: btn_help.configure(bg="#3e3e42", fg="#d8d8d8"))
    btn_help.bind("<Leave>", lambda e: btn_help.configure(bg=app.c_header, fg="#9cdcfe"))
    btn_help.bind("<Button-1>", lambda e: _open_help())
    app.root.bind("<F1>", lambda e: _open_help())
    lbl_t.bind("<ButtonPress-1>", lambda e: title_bar.event_generate("<ButtonPress-1>", x=e.x, y=e.y))
    lbl_t.bind("<B1-Motion>", lambda e: title_bar.event_generate("<B1-Motion>", x=e.x, y=e.y))

    top = ttk.LabelFrame(outer, text="  ФАЙЛЫ ПРОЕКТА И ОТРЕЗОК  ", padding=10)
    top.pack(fill="x", padx=10, pady=(8, 4))
    ttk.Label(top, text="Исходное видео:").grid(row=0, column=0, sticky="w")
    ttk.Entry(top, textvariable=app.video_path, width=82, style="Code.TEntry").grid(row=0, column=1, padx=8, sticky="ew")
    ttk.Button(top, text="Выбрать видео...", command=app.select_input).grid(row=0, column=2)
    ttk.Label(top, text="Выходной файл:").grid(row=1, column=0, sticky="w", pady=(6, 0))
    ttk.Entry(top, textvariable=app.output_path, width=82, style="Code.TEntry").grid(row=1, column=1, padx=8, pady=(6, 0), sticky="ew")
    ttk.Button(top, text="Сохранить как...", command=app.select_output).grid(row=1, column=2, pady=(6, 0))
    top.columnconfigure(1, weight=1)

    trim_row = ttk.Frame(top, style="Panel.TFrame")
    trim_row.grid(row=2, column=0, columnspan=3, sticky="w", pady=(8, 0))
    ttk.Label(trim_row, text="Отрезок — Начало:").pack(side="left")
    ttk.Entry(trim_row, textvariable=app.start_time_str, width=11, style="Code.TEntry").pack(side="left", padx=(6, 14))
    ttk.Label(trim_row, text="Конец:").pack(side="left")
    ttk.Entry(trim_row, textvariable=app.end_time_str, width=11, style="Code.TEntry").pack(side="left", padx=(6, 14))
    ttk.Button(trim_row, text="Весь ролик", command=app.reset_trim).pack(side="left")

    mid = ttk.Frame(outer)
    mid.pack(fill="both", expand=True, padx=10, pady=4)
    prev_box = ttk.LabelFrame(mid, text="  ПРЕДПРОСМОТР (ОРИГИНАЛ VS ZX SPECTRUM 256×192)  ", padding=10)
    prev_box.pack(side="left", fill="both", expand=True)

    canv_row = ttk.Frame(prev_box, style="Panel.TFrame")
    canv_row.pack(pady=4)
    app.lbl_orig = tk.Label(canv_row, bg="#141414", width=346, height=260, bd=0, highlightthickness=1, highlightbackground=app.c_border)
    app.lbl_orig.pack(side="left", padx=6)
    app.lbl_zx = tk.Label(canv_row, bg="#0d0d0d", width=346, height=260, bd=0, highlightthickness=1, highlightbackground=app.c_border)
    app.lbl_zx.pack(side="left", padx=6)

    seek_row = ttk.Frame(prev_box, style="Panel.TFrame")
    seek_row.pack(fill="x", pady=(10, 0))
    ttk.Label(seek_row, text="Кадр:").pack(side="left")
    app.seek_scale = ttk.Scale(seek_row, from_=0.0, to=60.0, variable=app.preview_sec, command=app._on_seek)
    app.seek_scale.pack(side="left", fill="x", expand=True, padx=8)
    ttk.Button(seek_row, text="Конец = кадр", command=app.set_end_from_preview).pack(side="right", padx=(4, 0))
    ttk.Button(seek_row, text="Начало = кадр", command=app.set_start_from_preview).pack(side="right", padx=(4, 0))
    ttk.Button(seek_row, text="Обновить", command=app.grab_preview_frame).pack(side="right")

    ctrl = ttk.LabelFrame(mid, text="  ПАРАМЕТРЫ КОНВЕРТАЦИИ  ", padding=12)
    ctrl.pack(side="right", fill="y", padx=(8, 0))

    ttk.Label(ctrl, text="Формат вывода:").grid(row=0, column=0, sticky="w")
    cb_fmt = ttk.Combobox(ctrl, textvariable=app.container_fmt, state="readonly", width=20, values=["xmv", "zmv"])
    cb_fmt.grid(row=0, column=1, pady=3, padx=(8, 0))
    cb_fmt.bind("<<ComboboxSelected>>", lambda e: app._on_fmt_change())

    ttk.Label(ctrl, text="Масштабирование:").grid(row=1, column=0, sticky="w")
    cb_fit = ttk.Combobox(ctrl, textvariable=app.fit_mode, state="readonly", width=20, values=["letterbox", "crop", "stretch"])
    cb_fit.grid(row=1, column=1, pady=3, padx=(8, 0))
    cb_fit.bind("<<ComboboxSelected>>", lambda e: app.update_preview())

    ttk.Label(ctrl, text="Дизеринг:").grid(row=2, column=0, sticky="w")
    cb_dith = ttk.Combobox(ctrl, textvariable=app.dither_mode, state="readonly", width=20, values=["bayer", "floyd", "atkinson", "none"])
    cb_dith.grid(row=2, column=1, pady=3, padx=(8, 0))
    cb_dith.bind("<<ComboboxSelected>>", lambda e: app.update_preview())

    ttk.Label(ctrl, text="Режим цвета:").grid(row=3, column=0, sticky="w")
    cb_col = ttk.Combobox(ctrl, textvariable=app.color_mode, state="readonly", width=20, values=["color", "mono"])
    cb_col.grid(row=3, column=1, pady=3, padx=(8, 0))
    cb_col.bind("<<ComboboxSelected>>", lambda e: app.update_preview())

    ttk.Separator(ctrl, orient="horizontal").grid(row=4, column=0, columnspan=2, sticky="ew", pady=8)
    app._add_slider(ctrl, "Яркость:", app.brightness, 0.3, 2.0, 5)
    app._add_slider(ctrl, "Контраст:", app.contrast, 0.3, 2.5, 6)
    app._add_slider(ctrl, "Насыщенность:", app.saturation, 0.0, 2.5, 7)
    app._add_slider(ctrl, "Гамма:", app.gamma, 0.4, 2.2, 8)
    ttk.Separator(ctrl, orient="horizontal").grid(row=9, column=0, columnspan=2, sticky="ew", pady=8)

    ttk.Label(ctrl, text="Аудиопоток:").grid(row=10, column=0, sticky="w")
    app.cb_aud = ttk.Combobox(ctrl, textvariable=app.audio_mode, state="readonly", width=20, values=["mp3_128", "mp3_192"])
    app.cb_aud.grid(row=10, column=1, pady=3, padx=(8, 0))
    app.cb_aud.bind("<<ComboboxSelected>>", lambda e: app._update_ext())

    ttk.Label(ctrl, text="Целевой FPS:").grid(row=11, column=0, sticky="w")
    app.cb_fps = ttk.Combobox(ctrl, textvariable=app.target_fps, state="readonly", width=20, values=["12.76", "15.31", "19.14", "12", "15", "19", "20", "25"])
    app.cb_fps.grid(row=11, column=1, pady=3, padx=(8, 0))
    app.cb_fps.bind("<<ComboboxSelected>>", lambda e: app._update_ext())

    app._add_slider(ctrl, "Громкость звука:", app.volume, 0.5, 2.5, 12, preview=False)
    ttk.Checkbutton(ctrl, text="Аппаратное ускорение GPU (CUDA)", variable=app.use_cuda, command=app._on_cuda_toggle).grid(row=13, column=0, columnspan=2, sticky="w", pady=(8, 0))
    ttk.Button(ctrl, text="Сбросить коррекцию", command=app.reset_adjustments).grid(row=14, column=0, columnspan=2, pady=(8, 0), sticky="ew")

    act_bar = ttk.Frame(outer)
    act_bar.pack(fill="x", padx=10, pady=(4, 6))
    app.progress = ttk.Progressbar(act_bar, mode="determinate")
    app.progress.pack(fill="x", pady=(0, 6))
    app.btn_play = ttk.Button(act_bar, text="▶ Просмотр .ZMV / .XMV...", command=app.open_player_dialog)
    app.btn_play.pack(side="left")
    app.btn_cancel = ttk.Button(act_bar, text="Отмена", command=app.cancel_conversion, state="disabled")
    app.btn_cancel.pack(side="right", padx=(6, 0))
    app.btn_start = ttk.Button(act_bar, text="КОНВЕРТИРОВАТЬ", style="Accent.TButton", command=app.start_conversion)
    app.btn_start.pack(side="right")

    status_bar = ttk.Frame(outer, style="Status.TFrame", padding=(10, 3))
    status_bar.pack(fill="x", side="bottom")
    app.lbl_status = ttk.Label(status_bar, text="Готов к работе. Выберите исходный видеофайл (режим .XMV = Pi-Musica MP3).", style="Status.TLabel")
    app.lbl_status.pack(side="left")
    ttk.Label(status_bar, text="ZX 128K | 256×192 | UTF-8", style="Status.TLabel").pack(side="right")

