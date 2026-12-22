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
            '713a4ca22eec7302be674eb30d8f2931b44496162fffda09f927e723cba7750e'
            '68f9fe069f1c58ee2940885a2b5e71c344b94cea0b96d304a3848845446a562a'
            '9e118f9a5810a73133470b7091b1767dd9b9f4fdb7b9a90d63eb47c57d7ded1b'
            '76b3c9d95e33a9d0fb6071c237efedb40ce54c4e95a4eb502833b143ecef8dd8'
            'dfbeac03bde52491b289e0527b6c27c308456d62a2d3d62c1a40f1c0a558ba1a'
            '2666e44724e18103f346267daf4b94592cc107c14d8415327a75656aca298ef4'
            '3003eec5dc84763425113fcd150c90a155708484b42ff6fd64876996bead102f'
            'a21b1ec3538f853d89d6b365afea84c15b27d858df2c951d082372856732d281'
            '2461be771132657cb6d7c92acffcaec184b799710fb2bab43d8d8a1297589af9')

package() {
  install -dm755 "$pkgdir/usr/share/$pkgname"
  install -Dm644 "$srcdir"/*.py "$srcdir/layout_7680.bin" "$pkgdir/usr/share/$pkgname/"
  install -Dm755 "$srcdir/zmv-xmv-studio" "$pkgdir/usr/bin/zmv-xmv-studio"
  install -Dm644 "$srcdir/zmv-xmv-studio.desktop" "$pkgdir/usr/share/applications/zmv-xmv-studio.desktop"
  install -Dm644 "$srcdir/zmv-xmv-studio.xml" "$pkgdir/usr/share/mime/packages/zmv-xmv-studio.xml"
  install -Dm644 "$srcdir/zmv-xmv-studio.png" "$pkgdir/usr/share/icons/hicolor/256x256/apps/zmv-xmv-studio.png"
}
