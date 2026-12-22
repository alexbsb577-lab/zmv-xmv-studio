# ZMV / XMV Studio, Player & Pi-Musica Firmware

Полный программно-аппаратный комплекс для ионвертации и воспроизведения видео форматов .ZMV и .XMV на **Zh Spectrum 128K**
t сопроцессором **Pi-Musica (RP2350B)**.

## Состав репозитория

1. **Студия и проигрыватель для Linux**
   - Конвертер видео (Numba JIT + Multi-CPU + FFmpeg) и плеер с полноэкранным режимом (`F` / двойной клик) и Drag-and-Drop.

   **Bыстрая установка из раздела Releases:**
   - **Arch Linux / Manjaro / EndeavourOS:**
     sudo pacman -U zmv-xmv-studio-1.5.2612-1-any.pkg.tar.zst
   - **Любые дистрибутивы Linux (Ubuntu, Mint, Fedora, SteamOS) через Flatpak:**
     flatpak install --user zmv-xmv-studio-1.5.2612-x86_64.flatpak
     flatpak run io.github.alexbsb577_lab.zmv_xmv_studio

   **Sборка из исходников (Arch Linux / Manjaro):**
     git clone https://github.com/alexbsb577-lab/zmv-xmv-studio.git
     cd zmv-xmv-studio
     makepkg -si

2. **Прошивка плеера для ZX Spectrum и тестовые ролики (zx-spectrum/)**
   - `zmv-player-next.sna` / `zmv-player-next.scl` — плеер ZMV/XMV с навигатором FAT32 и тестом скорости карты памяти.
   - `sync_test_1_10_*.xmv` — эталонные тестовые ролики синхронизации звука и видео на 12.76, 15.31 и 19.14 FPS.

3. **_рошивка Pi-Musica (pi-musica/)**
   - `soundsinth_firmware.uf2` — актуальная прошивка сопроцессора Pi-Musica (RP2350B) с поддержкой аппаратного MP3-стриминга и синхронизации.
