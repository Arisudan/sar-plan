#!/usr/bin/env bash
# Build a Debian/Ubuntu package (.deb) of SweepSAR from this source tree.
# Usage: packaging/linux/build-deb.sh [output-dir]      (default output: ./dist)
# Needs: dpkg-deb. The package depends on python3 and python3-tk.
set -euo pipefail

root="$(cd "$(dirname "$0")/../.." && pwd)"
out="${1:-$root/dist}"
version="$(sed -n 's/^version = "\(.*\)"/\1/p' "$root/pyproject.toml" | head -n1)"
[ -n "$version" ] || { echo "cannot read version from pyproject.toml" >&2; exit 1; }

stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
pkg="$stage/sweepsar_${version}_all"

install -d "$pkg/DEBIAN" "$pkg/usr/bin" "$pkg/usr/lib/python3/dist-packages" \
  "$pkg/usr/share/applications" "$pkg/usr/share/doc/sweepsar" \
  "$pkg/usr/share/icons/hicolor/scalable/apps" "$pkg/usr/share/icons/hicolor/256x256/apps"

cp -r "$root/sweepsar" "$pkg/usr/lib/python3/dist-packages/sweepsar"
find "$pkg" -name __pycache__ -type d -prune -exec rm -rf {} +
find "$pkg" -type d -exec chmod 755 {} +
find "$pkg/usr/lib" -type f -exec chmod 644 {} +

for cmd in sweepsar:cli sweepsar-gui:gui; do
  name="${cmd%%:*}"; mod="${cmd##*:}"
  printf '#!/usr/bin/python3\nimport sys\nfrom sweepsar.%s import main\nsys.exit(main())\n' "$mod" > "$pkg/usr/bin/$name"
  chmod 755 "$pkg/usr/bin/$name"
done

install -m 644 "$root/packaging/linux/sweepsar.desktop" "$pkg/usr/share/applications/sweepsar.desktop"
install -m 644 "$root/packaging/linux/sweepsar.svg" "$pkg/usr/share/icons/hicolor/scalable/apps/sweepsar.svg"
install -m 644 "$root/sweepsar/assets/icon.png" "$pkg/usr/share/icons/hicolor/256x256/apps/sweepsar.png"
install -m 644 "$root/README.md" "$pkg/usr/share/doc/sweepsar/README.md"
install -m 644 "$root/CHANGELOG.md" "$pkg/usr/share/doc/sweepsar/changelog"
install -m 644 "$root/LICENSE" "$pkg/usr/share/doc/sweepsar/copyright"

size_kb="$(du -sk "$pkg/usr" | cut -f1)"
cat > "$pkg/DEBIAN/control" <<CONTROL
Package: sweepsar
Version: $version
Section: science
Priority: optional
Architecture: all
Depends: python3 (>= 3.9), python3-tk
Installed-Size: $size_kb
Maintainer: Arisudan <Arisudan@users.noreply.github.com>
Homepage: https://github.com/Arisudan/sweepsar
Description: search-and-rescue drone survey planner (planning only)
 SweepSAR plans lawn-mower survey flights over a GeoJSON or KML area, splits
 them into battery-sized sorties and exports GeoJSON, QGroundControl plans and
 an SVG preview. It includes a desktop app (sweepsar-gui) and a command line
 tool (sweepsar). It never connects to or controls a vehicle.
CONTROL

mkdir -p "$out"
dpkg-deb --build --root-owner-group "$pkg" "$out/sweepsar_${version}_all.deb" >/dev/null
echo "$out/sweepsar_${version}_all.deb"
