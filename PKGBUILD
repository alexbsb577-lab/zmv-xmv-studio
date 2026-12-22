# Maintainer: Alex B5 <alexb5@https://github.com>
pkgname=zmv-xmv-studio
pkgver=1.5.2612
pkgrel=1
pkgdesc="ZX Spectrum 128K ZMV/XMV Video Converter & Player (Numba JIT + FFmpeg)"
arch=('any')
url="https://github.com"
license=('MIT')
depends=(
  'python'
  'tk'
  'python-numpy'
  'python-numba'
  'python-pillow'
  'ffmpeg'
  'shared-mime-info'
  'desktop-file-utils'
)
source=(
  "zmv-xmv-studio"
  "zmv-xmv-studio.desktop"
  "zmv-xmv-studio.xml"
  "zmv-xmv-studio.png"
  "src/zmv_converter.py"
  "src/zx_player_ui.py"
  "src/vscode_theme.py"
  "src/vscode_file_dialog.py"
  "src/help_dialog.py"
  "src/layout_7680.bin"
)
sha256sums=(
  '2e23048717ffa3e8a678cde56860a88a6844659ffcda24aacb2341d6e0e41e73'
  '409bfba55a14d8d61e8ea982a65828ed0d392bc459c23398c5c07c9278835a6b'
  '713a4ca22eec7302be674eb30d8f2931b44496162fffda09f927e723cba7750e'
  '68f9fe069f1c58ee2940885a2b5e71c344b94cea0b96d304a3848845446a562a'
  'c7231c600658f5b203dacee1bc3518f1250394a635043719f4458443fcdf6720'
  'e2667440ad8ca0208ae95673aaff42924794f1608aeae8a9d2b915d2941f861c'
  '2cc533537656bded1ea2cfd58f3d073f2f15b4d831c8817e29ba65357b8a7b0d'
  'adb55d3720c590b920d2ebc78b14f035a3b7dead376d173752a79982d1e3f4c2'
  '665a8fec180468f78b96922675f79a7a30f00a78dfe69498a2b2287ea7e03d34'
  '2461be771132657cb6d7c92acffcaec184b799710fb2bab43d8d8a1297589af9'
)

package() {
  install -dm755 "$pkgdir/usr/share/$pkgname"
  install -Dm644 "$srcdir"/*.py "$srcdir/layout_7680.bin" "$pkgdir/usr/share/$pkgname/"
  install -Dm755 "$srcdir/zmv-xmv-studio" "$pkgdir/usr/bin/zmv-xmv-studio"
  install -Dm644 "$srcdir/zmv-xmv-studio.desktop" "$pkgdir/usr/share/applications/zmv-xmv-studio.desktop"
  install -Dm644 "$srcdir/zmv-xmv-studio.xml" "$pkgdir/usr/share/mime/packages/zmv-xmv-studio.xml"
  install -Dm644 "$srcdir/zmv-xmv-studio.png" "$pkgdir/usr/share/icons/hicolor/256x256/apps/zmv-xmv-studio.png"
}
