Name:           coords-to-csv
Version:        @VERSION@
Release:        1
Summary:        Convert a text file of coordinates into a CSV table
License:        MIT
URL:            https://github.com/PavlenkoEvgeniy/python-coords-to-csv
BuildArch:      %{_arch}

# The PyInstaller one-file payload follows the ELF image; stripping it could
# damage the archive, so skip the post-install strip and byte-compile steps.
%global __os_install_post %{nil}

%description
Coordinates TXT to CSV reads a text file of geographic coordinates and writes
a seven-column CSV table. The coordinate pattern, delimiter and first line to
parse are configurable. The application is a self-contained PyInstaller build.

%install
install -Dm755 %{_sourcedir}/CoordsToCsv %{buildroot}%{_bindir}/coords-to-csv
install -Dm644 %{_sourcedir}/coords-to-csv.desktop %{buildroot}%{_datadir}/applications/coords-to-csv.desktop
install -Dm644 %{_sourcedir}/coords-to-csv.png %{buildroot}%{_datadir}/icons/hicolor/256x256/apps/coords-to-csv.png

%files
%{_bindir}/coords-to-csv
%{_datadir}/applications/coords-to-csv.desktop
%{_datadir}/icons/hicolor/256x256/apps/coords-to-csv.png
