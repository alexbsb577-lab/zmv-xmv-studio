import os
import tkinter as tk
from tkinter import ttk

def vscode_file_dialog(app, title="Выбор файла", initialdir=None, initialfile="",
                       extensions=None, save_mode=False):
    cur_dir = initialdir if (initialdir and os.path.isdir(initialdir)) else os.getcwd()
    res = {"path": ""}

    win = tk.Toplevel(app.root)
    win.overrideredirect(True)
    w, h = 720, 480
    x = app.root.winfo_x() + max(20, (app.root.winfo_width() - w) // 2)
    y = app.root.winfo_y() + max(20, (app.root.winfo_height() - h) // 2)
    win.geometry(f"{w}x{h}+{x}+{y}")
    win.configure(bg=app.c_border)
    win.attributes("-topmost", True)

    box = tk.Frame(win, bg=app.c_bg)
    box.pack(fill="both", expand=True, padx=1, pady=1)

    hdr = tk.Frame(box, bg=app.c_header, height=30)
    hdr.pack(fill="x")
    hdr.pack_propagate(False)
    if hasattr(app, "_bar_icon"):
        tk.Label(hdr, image=app._bar_icon, bg=app.c_header).pack(side="left", padx=(8, 6), pady=4)
    lbl_t = tk.Label(hdr, text=f"  {title.upper()}", bg=app.c_header, fg="#b0b0b0", font=("Segoe UI", 8, "bold"))
    lbl_t.pack(side="left", pady=5)

    drag = {"x": 0, "y": 0}
    def s_drag(e): drag["x"], drag["y"] = e.x, e.y
    def m_drag(e): win.geometry(f"+{win.winfo_x() + e.x - drag['x']}+{win.winfo_y() + e.y - drag['y']}")
    hdr.bind("<ButtonPress-1>", s_drag); hdr.bind("<B1-Motion>", m_drag)
    lbl_t.bind("<ButtonPress-1>", s_drag); lbl_t.bind("<B1-Motion>", m_drag)

    btn_x = tk.Label(hdr, text="✕", bg=app.c_header, fg="#a8a8a8", width=4, font=("Segoe UI", 9))
    btn_x.pack(side="right", fill="y")
    btn_x.bind("<Enter>", lambda e: btn_x.configure(bg="#c42b1c", fg="#e0e0e0"))
    btn_x.bind("<Leave>", lambda e: btn_x.configure(bg=app.c_header, fg="#a8a8a8"))
    btn_x.bind("<Button-1>", lambda e: win.destroy())

    # Панель пути и дисков
    nav_bar = tk.Frame(box, bg=app.c_panel)
    nav_bar.pack(fill="x", padx=10, pady=(8, 4))

    dir_var = tk.StringVar(value=cur_dir)
    name_var = tk.StringVar(value=initialfile)

    def go_up():
        parent = os.path.dirname(dir_var.get().rstrip("\\/"))
        if parent and os.path.isdir(parent):
            load_dir(parent)

    ttk.Button(nav_bar, text="⬆ Вверх", width=9, command=go_up).pack(side="left", padx=(4, 6), pady=4)
    ent_dir = ttk.Entry(nav_bar, textvariable=dir_var, style="Code.TEntry")
    ent_dir.pack(side="left", fill="x", expand=True, padx=(0, 6), pady=4)

    # Быстрый выбор дисков Windows (C:\, D:\, ...)
    drives = [f"{d}:\\" for d in "CDEFGHIJKLMNOPQRSTUVWXYZ" if os.path.exists(f"{d}:\\")]
    if drives:
        drv_var = tk.StringVar(value=os.path.splitdrive(cur_dir)[0] + "\\")
        cb_drv = ttk.Combobox(nav_bar, textvariable=drv_var, values=drives, state="readonly", width=5)
        cb_drv.pack(side="right", padx=(0, 4), pady=4)
        cb_drv.bind("<<ComboboxSelected>>", lambda e: load_dir(drv_var.get()))

    # Список папок и файлов
    list_wrap = tk.Frame(box, bg=app.c_panel, bd=0, highlightthickness=1, highlightbackground=app.c_border)
    list_wrap.pack(fill="both", expand=True, padx=10, pady=4)

    lb = tk.Listbox(list_wrap, bg=app.c_panel, fg="#c4c4c4", selectbackground=app.c_accent,
                    selectforeground="#ffffff", font=("Consolas", 10), bd=0, highlightthickness=0, activestyle="none")
    sb = ttk.Scrollbar(list_wrap, orient="vertical", command=lb.yview)
    lb.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    lb.pack(side="left", fill="both", expand=True, padx=6, pady=4)

    items_map = []

    def load_dir(path):
        if not os.path.isdir(path):
            return
        path = os.path.abspath(path)
        dir_var.set(path)
        lb.delete(0, "end")
        items_map.clear()
        try:
            entries = sorted(os.listdir(path), key=lambda s: (not os.path.isdir(os.path.join(path, s)), s.lower()))
        except Exception:
            entries = []
        for entry in entries:
            full = os.path.join(path, entry)
            if os.path.isdir(full):
                lb.insert("end", f" 📁  {entry}")
                items_map.append((True, entry, full))
            else:
                if extensions:
                    ext = os.path.splitext(entry)[1].lower()
                    if ext not in extensions:
                        continue
                lb.insert("end", f" 📄  {entry}")
                items_map.append((False, entry, full))

    def confirm():
        fname = name_var.get().strip()
        if not fname:
            return
        full = fname if os.path.isabs(fname) else os.path.join(dir_var.get(), fname)
        if not save_mode and not os.path.isfile(full):
            return
        res["path"] = os.path.abspath(full)
        win.destroy()

    def on_select(e):
        sel = lb.curselection()
        if not sel:
            return
        is_dir, entry, _ = items_map[sel[0]]
        if not is_dir:
            name_var.set(entry)

    def on_dbl(e):
        sel = lb.curselection()
        if not sel:
            return
        is_dir, entry, full = items_map[sel[0]]
        if is_dir:
            load_dir(full)
        else:
            name_var.set(entry)
            confirm()

    lb.bind("<<ListboxSelect>>", on_select)
    lb.bind("<Double-Button-1>", on_dbl)
    lb.bind("<Return>", on_dbl)
    ent_dir.bind("<Return>", lambda e: load_dir(dir_var.get()))

    # Нижняя панель имени файла и кнопок
    foot = tk.Frame(box, bg=app.c_bg)
    foot.pack(fill="x", padx=10, pady=(4, 10))
    ttk.Label(foot, text="Имя файла:", style="TLabel").pack(side="left")
    ent_name = ttk.Entry(foot, textvariable=name_var, style="Code.TEntry")
    ent_name.pack(side="left", fill="x", expand=True, padx=8)
    ent_name.bind("<Return>", lambda e: confirm())

    ttk.Button(foot, text="Отмена", command=win.destroy).pack(side="right", padx=(6, 0))
    ttk.Button(foot, text=("Сохранить" if save_mode else "Открыть"), style="Accent.TButton", command=confirm).pack(side="right")

    win.bind("<Escape>", lambda e: win.destroy())
    load_dir(cur_dir)
    win.focus_force()
    win.wait_window()
    return res["path"]
