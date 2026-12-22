pkgname=zmv-xmv-studio
pkgver=1.5.2612
pkgrel=1
pkgdesc="ZX Spectrum 128K ZMV/XMV Video Converter & Player (Numba JIT + FFmpeg)"
arch=('any')
url="https://github.com"
license=('MIT')
depends=('python' 'tk' 'python-numpy' 'python-numba' 'python-pillow' 'ffmpeg' 'shared-mime-info' 'desktop-file-utils')
source=(
  "zmv-xmv-studio"
  "zmv-xmv-studio.desktop"
  zmv-xmv-studio.xml
  "zmv-xmv-studio.png"
  "zmv_converter.py"
  "zmv_engine.py"
  "zx_player_ui.py"
  "vscode_theme.py"
  "vscode_file_dialog.py"
  "help_dialog.py"
  "layout_7680.bin"
)
sha256sums=('2e23048717ffa3e8a678cde56860a88a6844659ffcda24aacb2341d6e0e41e73'
            '409bfba55a14d8d61e8ea982a65828ed0d392bc459c23398c5c07c9278835a6b'
            '45bf7c03047f32abda65810bd849a7c9c32cb5b3d7dabec529ec3fb177f05e1f'
            '68f9fe069f1c58ee2940885a2b5e71c344b94cea0b96d304a3848845446a562a'
            'e70aa8fd0342d3ff1aaf4008662612f46987d93f9ed2c64408fe2d1111ccdec1'
            '76b3c9d95e33a9d0fb6071c237efedb40ce54c4e95a4eb502833b143ecef8dd8'
            'dfbeac03bde52491b289e0527b6c27c308456d62a2d3d62c1a40f1c0a558ba1a'
            '2666e44724e18103f346267daf4b94592cc107c14d8415327a75656aca298ef4'
            'adb55d3720c590b920d2ebc78b14f035a3b7dead376d173752a79982d1e3f4c2'
            '665a8fec180468f78b96922675f79a7a30f00a78dfe69498a2b2287ea7e03d34'
            '2461be771132657cb6d7c92acffcaec184b799710fb2bab43d8d8a1297589af9')

package() {
  install -dm755 "$pkgdir/usr/share/$pkgname"
  install -Dm644 "$srcdir"/*.py "$srcdir/layout_7680.bin" "$pkgdir/usr/share/$pkgname/"
  install -Dm755 "$srcdir/zmv-xmv-studio" "$pkgdir/usr/bin/zmv-xmv-studio"
  install -Dm644 "$srcdir/zmv-xmv-studio.desktop" "$pkgdir/usr/share/applications/zmv-xmv-studio.desktop"
  install -Dm644 "$srcdir/zmv-xmv-studio.xml" "$pkgdir/usr/share/mime/packages/zmv-xmv-studio.xml"
  install -Dm644 "$srcdir/zmv-xmv-studio.png" "$pkgdir/usr/share/icons/hicolor/256x256/apps/zmv-xmv-studio.png"
}
