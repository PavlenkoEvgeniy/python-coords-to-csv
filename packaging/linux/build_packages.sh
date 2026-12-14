#!/usr/bin/env bash
# Build the Debian and RPM installers from a PyInstaller one-file binary.
#
# Usage: build_packages.sh <version> <pyinstaller-binary> <output-dir>
set -euo pipefail

if [ "$#" -ne 3 ]; then
  echo "usage: $0 <version> <pyinstaller-binary> <output-dir>" >&2
  exit 2
fi

version=$1
binary=$2
outdir=$3
repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
workdir=$(mktemp -d)
trap 'rm -rf "$workdir"' EXIT

mkdir -p "$outdir"
architecture=$(dpkg --print-architecture)

# --- Debian package ---------------------------------------------------------
debroot="$workdir/deb"
install -Dm755 "$binary" "$debroot/usr/bin/coords-to-csv"
install -Dm644 "$repo_root/packaging/linux/coords-to-csv.desktop" \
  "$debroot/usr/share/applications/coords-to-csv.desktop"
install -Dm644 "$repo_root/packaging/linux/coords-to-csv.png" \
  "$debroot/usr/share/icons/hicolor/256x256/apps/coords-to-csv.png"

mkdir -p "$debroot/DEBIAN"
installed_size=$(du -sk "$debroot" | cut -f1)
cat > "$debroot/DEBIAN/control" <<EOF
Package: coords-to-csv
Version: $version
Section: utils
Priority: optional
Architecture: $architecture
Maintainer: Pavlenko Evgeniy <pavlenkoevgeniy85@gmail.com>
Installed-Size: $installed_size
Depends: libc6
Description: Convert a text file of coordinates into a CSV table
 Coordinates TXT to CSV reads a text file of geographic coordinates and writes
 a seven-column CSV table. The coordinate pattern, delimiter and first line to
 parse are configurable. The application is a self-contained PyInstaller build.
EOF
chmod 0644 "$debroot/DEBIAN/control"
dpkg-deb --build --root-owner-group "$debroot" \
  "$outdir/CoordsToCsv-$version-linux-$architecture.deb"

# --- RPM package ------------------------------------------------------------
topdir="$workdir/rpm"
mkdir -p "$topdir/BUILD" "$topdir/RPMS" "$topdir/SOURCES" \
  "$topdir/SPECS" "$topdir/SRPMS"
cp "$binary" "$topdir/SOURCES/CoordsToCsv"
cp "$repo_root/packaging/linux/coords-to-csv.desktop" "$topdir/SOURCES/"
cp "$repo_root/packaging/linux/coords-to-csv.png" "$topdir/SOURCES/"
sed "s/@VERSION@/$version/g" "$repo_root/packaging/linux/coords-to-csv.spec" \
  > "$topdir/SPECS/coords-to-csv.spec"
rpmbuild --define "_topdir $topdir" -bb "$topdir/SPECS/coords-to-csv.spec"

rpm_path=$(find "$topdir/RPMS" -name '*.rpm' -print -quit)
cp "$rpm_path" "$outdir/CoordsToCsv-$version-linux-$(uname -m).rpm"

echo "Packages written to $outdir:"
ls -1 "$outdir"
