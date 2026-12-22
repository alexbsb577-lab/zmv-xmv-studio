# ZMV / XMV Studio, Player & Pi-Musica Firmware

Полный программно-аппаратный комплекс для конвертации и воспроизведения видео форматов `.ZMV` и `.XMV` на **ZX Spectrum 128K** с сопроцессором **Pi-Musica (RP2350B)**.

## Состав репозитория

1. **Студия и проигрыватель для Arch Linux (`PKGBUILD` + `src/`)**
   - Конвертер видео (Numba JIT + Multi-CPU + FFmpeg) и плеер с полноэкранным режимом (`F` / двойной клик) и Drag-and-Drop.
   - Установка на Arch Linux / Manjaro / EndeavourOS:
     ```bash
     git clone https://github.com/alexbsb577-lab/zmv-xmv-studio.git
     cd zmv-xmv-studio
     makepkg -si
     ```

2. **Прошивка плеера для ZX Spectrum и тестовые ролики (`zx-spectrum/`)**
   - `zmv-player-next.sna` / `zmv-player-next.scl` — плеер ZMV/XMV с навигатором FAT32 и тестом скорости карты памяти.
   - `sync_test_1_10_*.xmv` — эталонные тестовые ролики синхронизации звука и видео на 12.76, 15.31 и 19.14 FPS.

3. **Прошивка Pi-Musica (`pi-musica/`)**
   - `soundsinth_firmware.uf2` — актуальная прошивка сопроцессора Pi-Musica (RP2350B) с поддержкой аппаратного MP3-стриминга и синхронизации.
