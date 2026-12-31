#!/bin/sh
# From native, run sh mac.sh [path/to/hobby/assets] [new-output-folder].
# Requires native Blood 0.0.26 and Apple's command line tools.
set -eu
cd "$(dirname "$0")"
assets=${1:-../hobby/assets}
out=${2:-out/kestrel-mac}
test "$(uname -m)" = arm64
test -f "$assets/fonts/Manrope-700.ttf"
test -f "$assets/icons/folder-open.svg"
mkdir -p "$(dirname "$out")"
mkdir "$out"
out=$(cd "$out" && pwd)
bird=../assets/app.svg
test -f "$bird" || bird=bird.svg
app="$out/Kestrel.app"
res="$app/Contents/Resources"
mkdir -p "$res/assets" "$app/Contents/MacOS"
test -f package.lock || blood pkg lock
blood build kestrel --release -o "$app/Contents/MacOS/Kestrel"
ditto "$assets/fonts" "$res/assets/fonts"
ditto "$assets/icons" "$res/assets/icons"
cp "$bird" "$res/assets/icons/bird.svg"

# Render the supplied mark with Blood's own SVG and PNG packages.
# The little build tool has its own temporary package outside the workspace.
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/Kestrel.iconset"
cat > "$work/package.blood" <<'PKG'
Package {
    name: "art"
    entry: "art.main"
    deps: [Dep { name: "svg", source: .Blood }, Dep { name: "image", source: .Blood }]
}
PKG
cat > "$work/main.blood" <<'BLOOD'
namespace art

pub fn main() needs { std.sys.Fs } {
    try {
        let doc = std.sys.Fs.read("art.svg")?
        let p = svg.render(doc.view_of(), 1024, 1024)?
        let data = image.png_encode(image.Image { w: 1024u32, h: 1024u32, pixels: move p.pixels })?
        std.sys.Fs.write_atomic("icon.png", data.view_of())?
    } catch { _ => assert false }
}
BLOOD
cat > "$work/art.svg" <<'SVG'
<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">
<defs>
<linearGradient id="ink" x1="0" y1="0" x2="0.25" y2="1"><stop stop-color="#484651"/><stop offset="0.65" stop-color="#242630"/><stop offset="1" stop-color="#16181e"/></linearGradient>
<linearGradient id="rim" x1="0" y1="0" x2="0.2" y2="1"><stop stop-color="#66646b"/><stop offset="1" stop-color="#191920"/></linearGradient>
</defs>
<rect x="100" y="113" width="824" height="824" rx="190" fill="#07070b" opacity=".18"/>
<rect x="100" y="100" width="824" height="824" rx="190" fill="url(#ink)" stroke="url(#rim)" stroke-width="5"/>
<g transform="translate(162,156) scale(5.5)">
SVG
sed '1d;$d' "$bird" >> "$work/art.svg"
echo '</g></svg>' >> "$work/art.svg"
(
    cd "$work"
    blood pkg lock --offline
    blood build art --offline -o make-icon
    ./make-icon
    for size in 16 32 128 256 512
    do
        sips -z "$size" "$size" icon.png --out "Kestrel.iconset/icon_${size}x${size}.png" >/dev/null
        px=$((size*2))
        sips -z "$px" "$px" icon.png --out "Kestrel.iconset/icon_${size}x${size}@2x.png" >/dev/null
    done
    iconutil -c icns Kestrel.iconset -o "$res/Kestrel.icns"
)
cat > "$app/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
    <key>CFBundleExecutable</key><string>Kestrel</string>
    <key>CFBundleName</key><string>Kestrel</string>
    <key>CFBundleDisplayName</key><string>Kestrel</string>
    <key>CFBundleIdentifier</key><string>studio.hobby.kestrel.blood</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleVersion</key><string>2</string>
    <key>CFBundleShortVersionString</key><string>2.0.0</string>
    <key>CFBundleIconFile</key><string>Kestrel.icns</string>
    <key>CFBundleInfoDictionaryVersion</key><string>6.0</string>
    <key>NSHighResolutionCapable</key><true/>
    <key>LSApplicationCategoryType</key><string>public.app-category.photography</string>
</dict></plist>
PLIST
plutil -lint "$app/Contents/Info.plist"
codesign --force --sign - --timestamp=none "$app"
codesign --verify --deep --strict "$app"
ditto -c -k --sequesterRsrc --keepParent "$app" "$out/Kestrel-Blood-arm64.zip"
(cd "$out" && shasum -a 256 Kestrel-Blood-arm64.zip > SHA256SUMS.txt)
