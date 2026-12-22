import tkinter as tk
from tkinter import ttk

HELP_SECTIONS = {
    "Лицензии и библиотеки": (
        "ИСПОЛЬЗУЕМЫЕ БИБЛИОТЕКИ И ЛИЦЕНЗИИ\n"
        "====================================================================\n\n"
        "В состав автономной сборки ZMV / XMV Studio включены следующие\n"
        "открытые библиотеки и компоненты:\n\n"
        "1. Python 3 & Tkinter GUI\n"
        "   • Лицензия: Python Software Foundation License (PSFL)\n\n"
        "2. NumPy (матричные вычисления и дизеринг кадров)\n"
        "   • Лицензия: BSD 3-Clause License\n\n"
        "3. Pillow / PIL (обработка изображений и предпросмотр)\n"
        "   • Лицензия: Historical Permission Notice and Disclaimer (HPND)\n\n"
        "4. OpenCV (opencv-python) (декодирование видеопотоков и CUDA)\n"
        "   • Лицензия: Apache License 2.0\n\n"
        "5. Numba (JIT-компиляция алгоритмов конвертации под CPU/GPU)\n"
        "   • Лицензия: BSD 2-Clause License\n\n"
        "6. Pygame (аудиодвижок встроенного ПК-плеерa .ZMV / .XMV)\n"
        "   • Лицензия: GNU Lesser General Public License v2.1 (LGPL-2.1)\n\n"
        "7. FFmpeg (кодирование аудио MP3 и ресемплинг PCM)\n"
        "   • Лицензия: GNU LGPL v2.1+ / GNU GPL v2+ (ffmpeg.org)"
    ),
    "О программе": (
        "ZMV / XMV STUDIO — КОНВЕРТЕР ВИДЕО ДЛЯ ZX SPECTRUM 128K\n"
        "====================================================================\n\n"
        "Программа предназначена для подготовки и просмотра видеороликов,\n"
        "адаптированных под аппаратные ограничения экрана ZX Spectrum 128K:\n"
        "• Разрешение экрана: 256 × 192 пикселя (6144 байт битовой плоскости).\n"
        "• Цветовая сетка: 32 × 24 знакоместа (768 байт атрибутов INK/PAPER/BRIGHT).\n"
        "• Алгоритм подбора палитры: учёт ограничения 2 цветов на блок 8×8\n"
        "  с поддержкой дизеринга (Bayer 4×4, Floyd-Steinberg, Atkinson, без дизеринга).\n\n"
        "ОСНОВНЫЕ ЭТАПЫ РАБОТЫ:\n"
        "1. Выберите исходный видеофайл (MP4, AVI, MKV, MOV и др.).\n"
        "2. При необходимости задайте отрезок (Начало / Конец) или выберите кадр\n"
        "   ползунком предпросмотра и нажмите «Начало = кадр» / «Конец = кадр».\n"
        "3. Настройте масштабирование (letterbox / crop / stretch), дизеринг,\n"
        "   яркость, контраст, насыщенность и гамму в правой панели.\n"
        "4. Выберите формат вывода (.XMV или .ZMV) и целевой FPS.\n"
        "5. Нажмите «КОНВЕРТИРОВАТЬ». Готовый файл можно сразу проверить через\n"
        "   кнопку «▶ Просмотр .ZMV / .XMV...» на ПК или записать на SD-карту."
    ),
    "Форматы .XMV и .ZMV": (
        "ОПИСАНИЕ ВИДЕОФОРМАТОВ\n"
        "====================================================================\n\n"
        "1. ФОРМАТ .XMV (ZX SPECTRUM 128K + PI-MUSICA RP2350B)\n"
        "• Назначение: максимальное качество звука (MP3) и высокая частота кадров.\n"
        "• Видеопоток: каждый кадр занимает ровно 14 секторов (7168 байт):\n"
        "  - 6144 байт пикселей + 768 байт атрибутов + 256 байт выравнивания.\n"
        "  - Выводится с двойной буферизацией экранов (Банк 5 <-> Банк 7).\n"
        "• Аудиопоток: стандартный MP3 (128 или 192 кбит/с), декодируется\n"
        "  аппаратно платой Pi-Musica (порт 0x63) без нагрузки на процессор Z80.\n"
        "• Синхронизация: по аппаратным меткам позиции воспроизведения MP3,\n"
        "  что полностью исключает рассинхронизацию звука и картинки.\n"
        "• Рекомендуемый FPS: 20–23 FPS (до 25 FPS на быстрых SD-картах).\n\n"
        "2. ФОРМАТ .ZMV (КЛАССИЧЕСКИЙ ПОТОКОВЫЙ ВИДЕО + PCM ЗВУК)\n"
        "• Назначение: воспроизведение на любом ZX Spectrum 128K без Pi-Musica.\n"
        "• Структура кадра: ровно 15 секторов (7680 байт на кадр):\n"
        "  - 6912 байт экрана перемежаются с 640 байтами звука (по 1 сэмплу\n"
        "    каждые 11–12 байт видеоданных).\n"
        "  - Частота дискретизации звука: Целевой_FPS × 640 Гц.\n"
        "• Режимы звука:\n"
        "  - covox (.zmv): 8-битный ИКМ-звук на порт Covox (#FB).\n"
        "  - ay (_ay.zmv): 4-битный звук (уровни 0..15) на канал B чипа AY-3-8910.\n"
        "• Рекомендуемый FPS: 15–17 FPS для реального Z80 3.5 МГц."
    ),
    "Протокол SD (CMD18)": (
        "ПРОТОКОЛ ПОТОКОВОГО ЧТЕНИЯ SD-КАРТЫ (CMD18 / 0x52)\n"
        "НА PENTAGON 128K + Z-CONTROLLER И DIVMMC\n"
        "====================================================================\n"
        "Проверено на реальном железе (XMV COMPLETE DIAGNOSTIC: 21.7 FPS)\n\n"
        "1. НАЗНАЧЕНИЕ И СКОРОСТЬ\n"
        "• CMD18 (READ_MULTIPLE_BLOCK, код 0x52) непрерывно читает сектор за\n"
        "  сектором внутри кластера FAT32 без повторной отправки 6-байтового\n"
        "  заголовка команды на каждый сектор.\n"
        "• Реальная скорость на Pentagon 128K + Z-Controller:\n"
        "  - CMD18 + INIR (14 секторов = 7168 байт): 23 тика на 10 кадров (~21.7 FPS).\n"
        "  - CMD17 sd_read_single (14 секторов)   : 24 тика на 10 кадров (~20.8 FPS).\n\n"
        "2. КРИТИЧЕСКИЕ АППАРАТНЫЕ ОСОБЕННОСТИ (ЗАЩИТА #7FFD)\n"
        "• Правило №1 (sd_release 0x61E2): процедура ядра поднимает CS (0x77 <- 0x03)\n"
        "  и выполняет LD A, 0xFF : OUT (C), A. Если в BC остался порт 0x7FFD\n"
        "  (или C = 0xFD при A15 = 0), произойдёт запись 0xFF в #7FFD (включится\n"
        "  2-й экран и заблокируется режим 48K). Перед CALL sd_release ВСЕГДА\n"
        "  загружать LD BC, 0x0057 (B = 0x00)!\n"
        "• Правило №2 (остановка CMD12): нельзя вызывать sd_cmd_lba для CMD12,\n"
        "  так как она сначала поднимает CS через sd_release. Команда CMD12 (0x4C)\n"
        "  отправляется напрямую в порт 0x0057 при ОПУЩЕННОМ CS сразу после\n"
        "  пропуска 2 байт CRC16 последнего сектора.\n"
        "• Правило №3: для чтения 512 байт сектора использовать штатный INIR\n"
        "  (2 раза по 256 байт при BC = 0x0057).\n\n"
        "3. ПОШАГОВЫЙ АЛГОРИТМ РАБОТЫ С CMD18\n"
        "• Шаг 1. Инициализация: CALL sd_init (0x623D, флаг в 0xAEB0).\n"
        "• Шаг 2. Открытие потока с LBA кластера:\n"
        "    LD BC, 0x0057 : CALL sd_release\n"
        "    LD HL, (FAT_LBA) : LD DE, (FAT_LBA + 2) : LD C, 0x52\n"
        "    CALL sd_cmd_lba   ; Carry=0 при успехе, CS остаётся опущен\n"
        "• Шаг 3. Чтение сектора внутри кластера:\n"
        "    LD BC, 0x0057 : CALL sd_wait_token (ожидание маркера 0xFE)\n"
        "    LD HL, dest_addr : LD B, 0 : INIR : LD B, 0 : INIR\n"
        "    IN A, (C) : IN A, (C)   ; пропуск 2 байт CRC16\n"
        "• Шаг 4. Закрытие потока на границе кластера или при выходе:\n"
        "    LD BC, 0x0057 : LD A, 0x4C : OUT (C), A\n"
        "    XOR A : OUT (C), A : OUT (C), A : OUT (C), A : OUT (C), A\n"
        "    LD A, 0x61 : OUT (C), A : IN A, (C)   ; CRC7 + stuff byte\n"
        "    Ожидание R1 (бит 7 == 0) и освобождения busy (0xFF), затем\n"
        "    контрольный CALL sd_read_single (LBA=1) и CALL sd_release.\n\n"
        "4. ПЕРЕХОД МЕЖДУ КЛАСТЕРАМИ FAT32\n"
        "• Внутри кластера (FAT_SEC_PER_CLUS, адрес 0xB2C6) поток CMD18 не\n"
        "  прерывается. По исчерпании секторов кластера: закрыть CMD18 (Шаг 4),\n"
        "  вызвать b1_enter_b0 (0x6060) -> _fat_next_clus (0x6665) ->\n"
        "  _fat_clus_to_lba (0x6643), восстановить банк #7FFD и открыть CMD18.\n\n"
        "5. СОВМЕСТИМОСТЬ С DIVMMC (ПОРТЫ 0xEB / 0xE7)\n"
        "• Z-Controller: порт данных 0x57 (BC=0x0057), CS 0x77 (0x01 / 0x03).\n"
        "• DivMMC / ZX-Uno / ZX Next / MB03+: данные 0xEB (BC=0x00EB),\n"
        "  CS 0xE7 (0xFE / 0xFF).\n"
        "• Универсально через системную переменную ядра (0xAEB1):\n"
        "    LD A, (0xAEB1) : LD C, A : LD B, 0x00 : CALL sd_release\n"
        "• При работе плеера в ОЗУ (0x8000..0x9FFF) с DI без входа в точки\n"
        "  ПЗУ (0x0000, 0x0008, 0x0038, 0x0066, 0x04C6, 0x0562, 0x3D00..0x3DFF)\n"
        "  автомаппинг DivMMC не срабатывает и порты 0xEB/0xE7 работают напрямую."
    ),
    "Плеер на ZX Spectrum": (
        "РАБОТА С ПЛЕЕРОМ И БЕНЧМАРКОМ НА ZX SPECTRUM 128K\n"
        "====================================================================\n\n"
        "1. ЗАПУСК И ВЫБОР НОСИТЕЛЯ\n"
        "• Загрузите образ zmv-player+test+.sna в эмулятор или на реальный\n"
        "  ZX Spectrum 128K (Pentagon / Scorpion / ATM / Evolution и др.).\n"
        "• В главном меню выберите контроллер SD-карты:\n"
        "  - 1. Z-Controller SD\n"
        "  - 2. DivMMC Card 0\n"
        "  - 3. DivMMC Card 1\n"
        "  - 4. Speed Test (FPS) — запуск теста скорости карты памяти.\n\n"
        "2. УПРАВЛЕНИЕ В НАВИГАТОРЕ ФАЙЛОВ\n"
        "• Стрелки Вверх/Вниз, Kempston-мышь или джойстик — выбор файла/папки.\n"
        "• Влево / Вправо — постраничная прокрутка списка (по 20 строк).\n"
        "• Enter или ЛКМ — открыть папку или запустить .ZMV / .XMV видео.\n"
        "• Клавиша S — переключить вывод звука для .ZMV (Covox #FB / AY Ch.B).\n"
        "• Клавиша T — запустить тест скорости (FPS Benchmark) текущего диска.\n"
        "• Backspace или ПКМ — вернуться в родительскую папку / меню устройств.\n\n"
        "3. УПРАВЛЕНИЕ ВО ВРЕМЯ ВОСПРОИЗВЕДЕНИЯ И ТЕСТА\n"
        "• SPACE (Пробел) — остановить видео или закрыть окно теста и вернуться\n"
        "  обратно в файловый навигатор.\n\n"
        "4. ТЕСТ СКОРОСТИ (SPEED TEST / FPS BENCHMARK)\n"
        "• Измеряет реальную скорость чтения SD-карты (КБ/с) и вычисляет\n"
        "  безопасное значение «Target FPS» для ZMV и XMV на вашем железе.\n"
        "• Укажите полученное значение Target FPS в конвертере — это гарантирует\n"
        "  плавное воспроизведение без отставания звука."
    )
}

from PIL import Image, ImageDraw, ImageTk

def _make_tech_badges(app):
    badges = []
    specs = [
        ("python", "Python 3.13", "Ядро студии"),
        ("numba", "Numba JIT", "LLVM 1000x"),
        ("cuda", "NVIDIA CUDA", "GPU декодер" if app.use_cuda.get() else "GPU (выкл)"),
        ("ffmpeg", "FFmpeg", "Видео / MP3"),
        ("numpy", "NumPy", "Матрицы 8x8"),
        ("zx", "ZX Spectrum", "128K / 7FFD"),
        ("pimusica", "Pi-Musica", "RP2350B MP3"),
    ]
    for key, title, sub in specs:
        img = Image.new("RGBA", (68, 40), (30, 30, 30, 255))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([1, 1, 66, 38], radius=7, fill=(38, 40, 44, 255), outline=(65, 68, 74, 255), width=1)
        if key == "python":
            d.rounded_rectangle([20, 7, 36, 21], radius=4, fill=(55, 118, 171, 255))
            d.rounded_rectangle([31, 18, 47, 32], radius=4, fill=(255, 211, 67, 255))
            d.ellipse([24, 10, 27, 13], fill=(255, 255, 255, 255))
            d.ellipse([40, 26, 43, 29], fill=(38, 40, 44, 255))
        elif key == "numba":
            d.polygon([(34, 6), (50, 15), (50, 25), (34, 34), (18, 25), (18, 15)], fill=(0, 163, 224, 255))
            d.polygon([(34, 11), (44, 17), (34, 23), (24, 17)], fill=(255, 255, 255, 230))
        elif key == "cuda":
            col = (118, 185, 0, 255) if app.use_cuda.get() else (95, 105, 90, 255)
            d.rounded_rectangle([16, 8, 52, 31], radius=5, fill=col)
            d.arc([20, 12, 48, 28], start=180, end=360, fill=(255, 255, 255, 255), width=2)
            d.ellipse([30, 17, 38, 25], fill=(255, 255, 255, 255))
        elif key == "ffmpeg":
            c = (76, 175, 80, 255)
            d.line([(18, 11), (28, 11), (18, 21), (36, 11), (22, 28), (48, 11), (34, 28), (50, 28)], fill=c, width=3)
        elif key == "numpy":
            d.polygon([(34, 6), (49, 13), (34, 20), (19, 13)], fill=(77, 171, 207, 255))
            d.polygon([(19, 13), (34, 20), (34, 34), (19, 27)], fill=(77, 119, 207, 255))
            d.polygon([(49, 13), (34, 20), (34, 34), (49, 27)], fill=(38, 72, 138, 255))
        elif key == "zx":
            cols = [(215, 25, 32, 255), (255, 221, 0, 255), (0, 166, 81, 255), (0, 174, 239, 255)]
            for idx, col in enumerate(cols):
                x0 = 16 + idx * 7
                d.polygon([(x0, 31), (x0 + 6, 31), (x0 + 15, 9), (x0 + 9, 9)], fill=col)
        elif key == "pimusica":
            d.rounded_rectangle([18, 8, 50, 31], radius=4, fill=(230, 126, 34, 255))
            d.ellipse([23, 14, 31, 25], fill=(30, 30, 30, 255))
            d.ellipse([37, 14, 45, 25], fill=(30, 30, 30, 255))
            d.rectangle([27, 12, 41, 15], fill=(255, 235, 180, 255))
        badges.append((ImageTk.PhotoImage(img), title, sub))
    return badges

def open_help_dialog(app):
    old_h = getattr(app, '_help_win', None)
    if old_h is not None and old_h.winfo_exists():
        old_h.lift(); old_h.focus_force(); return
    win = tk.Toplevel(app.root)
    app._help_win = win
    win.overrideredirect(True)
    w, h = 760, 520
    x = app.root.winfo_x() + max(20, (app.root.winfo_width() - w) // 2)
    y = app.root.winfo_y() + max(20, (app.root.winfo_height() - h) // 2)
    win.geometry(f"{w}x{h}+{x}+{y}")
    win.configure(bg=app.c_border)
    win.attributes("-topmost", True)
    win.focus_force()

    box = tk.Frame(win, bg=app.c_bg)
    box.pack(fill="both", expand=True, padx=1, pady=1)

    hdr = tk.Frame(box, bg=app.c_header, height=30)
    hdr.pack(fill="x")
    hdr.pack_propagate(False)

    if hasattr(app, "_bar_icon"):
        tk.Label(hdr, image=app._bar_icon, bg=app.c_header).pack(side="left", padx=(8, 6), pady=4)
    lbl_h = tk.Label(hdr, text="СПРАВКА И РУКОВОДСТВО ПОЛЬЗОВАТЕЛЯ  —  ZMV / XMV STUDIO",
                     bg=app.c_header, fg="#b0b0b0", font=("Segoe UI", 8, "bold"))
    lbl_h.pack(side="left", pady=5)

    drag = {"x": 0, "y": 0}
    def start_drag(e):
        drag["x"], drag["y"] = e.x, e.y
    def on_drag(e):
        win.geometry(f"+{win.winfo_x() + e.x - drag['x']}+{win.winfo_y() + e.y - drag['y']}")

    hdr.bind("<ButtonPress-1>", start_drag)
    hdr.bind("<B1-Motion>", on_drag)
    lbl_h.bind("<ButtonPress-1>", start_drag)
    lbl_h.bind("<B1-Motion>", on_drag)

    btn_x = tk.Label(hdr, text="✕", bg=app.c_header, fg="#a8a8a8", width=4, font=("Segoe UI", 9))
    btn_x.pack(side="right", fill="y")
    btn_x.bind("<Enter>", lambda e: btn_x.configure(bg="#c42b1c", fg="#e0e0e0"))
    btn_x.bind("<Leave>", lambda e: btn_x.configure(bg=app.c_header, fg="#a8a8a8"))
    btn_x.bind("<Button-1>", lambda e: win.destroy())

    body = tk.Frame(box, bg=app.c_bg)
    body.pack(fill="both", expand=True, padx=10, pady=10)

    nav = tk.Frame(body, bg=app.c_panel, width=190, bd=0, highlightthickness=1, highlightbackground=app.c_border)
    nav.pack(side="left", fill="y", padx=(0, 8))
    nav.pack_propagate(False)
    tk.Label(nav, text="  РАЗДЕЛЫ СПРАВКИ", bg=app.c_panel, fg="#858585", font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(8, 6))

    txt_wrap = tk.Frame(body, bg=app.c_panel, bd=0, highlightthickness=1, highlightbackground=app.c_border)
    txt_wrap.pack(side="right", fill="both", expand=True)

    tech_bar = tk.Frame(txt_wrap, bg="#1e1e1e", bd=0, highlightthickness=1, highlightbackground=app.c_border)
    tk.Label(tech_bar, text="ТЕХНОЛОГИЧЕСКИЙ СТЕК ПРИЛОЖЕНИЯ", bg="#1e1e1e", fg="#858585", font=("Segoe UI", 7, "bold")).pack(anchor="w", padx=10, pady=(5, 2))
    badges_row = tk.Frame(tech_bar, bg="#1e1e1e")
    badges_row.pack(fill="x", padx=6, pady=(0, 6))
    win._tech_imgs = _make_tech_badges(app)
    for ph, b_title, b_sub in win._tech_imgs:
        card = tk.Frame(badges_row, bg="#1e1e1e")
        card.pack(side="left", expand=True, padx=2)
        tk.Label(card, image=ph, bg="#1e1e1e").pack()
        tk.Label(card, text=b_title, bg="#1e1e1e", fg="#d4d4d4", font=("Segoe UI", 7, "bold")).pack()
        tk.Label(card, text=b_sub, bg="#1e1e1e", fg="#808080", font=("Segoe UI", 6)).pack()

    txt = tk.Text(txt_wrap, bg=app.c_panel, fg="#c4c4c4", font=("Consolas", 10), wrap="word",
                  bd=0, padx=14, pady=12, insertbackground="#c4c4c4", selectbackground=app.c_accent)
    sb = ttk.Scrollbar(txt_wrap, orient="vertical", command=txt.yview)
    txt.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    txt.pack(side="left", fill="both", expand=True)

    nav_btns = {}
    def show_sec(name):
        for k, b in nav_btns.items():
            b.configure(bg=app.c_accent if k == name else app.c_panel, fg="#e0e0e0" if k == name else "#a6a6a6")
        if name == "О программе":
            tech_bar.pack(side="top", fill="x", padx=8, pady=(8, 0), before=txt)
        else:
            tech_bar.pack_forget()
        txt.configure(state="normal")
        txt.delete("1.0", "end")
        txt.insert("1.0", HELP_SECTIONS[name])
        txt.configure(state="disabled")

    for sec_name in HELP_SECTIONS:
        b = tk.Label(nav, text="  " + sec_name, bg=app.c_panel, fg="#a6a6a6", anchor="w", pady=7, font=("Segoe UI", 9))
        b.pack(fill="x", padx=4, pady=1)
        b.bind("<Button-1>", lambda e, n=sec_name: show_sec(n))
        nav_btns[sec_name] = b

    foot = tk.Frame(box, bg=app.c_bg)
    foot.pack(fill="x", padx=10, pady=(0, 8))
    ttk.Button(foot, text="Закрыть справку", command=win.destroy).pack(side="right")

    show_sec("О программе")
    win.bind("<Escape>", lambda e: win.destroy())



