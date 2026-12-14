"""Capture an English-language screenshot of the main window on Linux/X11.

The screenshot is used by README.md. Run from the repository root with an
X11 display available:

    python tools/capture_screenshot.py
"""

from __future__ import annotations

import ctypes
import ctypes.util
import tempfile
import time
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "assets" / "screenshot.png"
TMP = Path(tempfile.gettempdir())
SOURCE = TMP / "coordinates.txt"
TARGET = TMP / "coordinates.csv"


class XImage(ctypes.Structure):
    """The leading fields of Xlib's ``XImage`` structure."""

    _fields_ = [
        ("width", ctypes.c_int),
        ("height", ctypes.c_int),
        ("xoffset", ctypes.c_int),
        ("format", ctypes.c_int),
        ("data", ctypes.POINTER(ctypes.c_char)),
        ("byte_order", ctypes.c_int),
        ("bitmap_unit", ctypes.c_int),
        ("bitmap_bit_order", ctypes.c_int),
        ("bitmap_pad", ctypes.c_int),
        ("depth", ctypes.c_int),
        ("bytes_per_line", ctypes.c_int),
        ("bits_per_pixel", ctypes.c_int),
        ("red_mask", ctypes.c_ulong),
        ("green_mask", ctypes.c_ulong),
        ("blue_mask", ctypes.c_ulong),
    ]


def _channel_shift(mask: int) -> int:
    return (mask & -mask).bit_length() - 1 if mask else 0


def _frame_window(
    lib,
    display: int,
    window_id: int,
) -> tuple[int, int, int]:
    """Return the outer frame window and its size.

    Tk may place the menu bar in a window above the client area, so capturing
    the parent frame produces a screenshot that includes the menus.
    """
    lib.XQueryTree.argtypes = [
        ctypes.c_void_p,
        ctypes.c_ulong,
        ctypes.POINTER(ctypes.c_ulong),
        ctypes.POINTER(ctypes.c_ulong),
        ctypes.POINTER(ctypes.POINTER(ctypes.c_ulong)),
        ctypes.POINTER(ctypes.c_uint),
    ]
    lib.XGetGeometry.argtypes = [
        ctypes.c_void_p,
        ctypes.c_ulong,
        ctypes.POINTER(ctypes.c_ulong),
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint),
        ctypes.POINTER(ctypes.c_uint),
        ctypes.POINTER(ctypes.c_uint),
        ctypes.POINTER(ctypes.c_uint),
    ]

    root = ctypes.c_ulong()
    parent = ctypes.c_ulong()
    children = ctypes.POINTER(ctypes.c_ulong)()
    count = ctypes.c_uint()
    lib.XQueryTree(
        display,
        window_id,
        ctypes.byref(root),
        ctypes.byref(parent),
        ctypes.byref(children),
        ctypes.byref(count),
    )
    if children:
        lib.XFree(children)

    drawable = parent.value if parent.value and parent.value != root.value else window_id
    root_return = ctypes.c_ulong()
    x = ctypes.c_int()
    y = ctypes.c_int()
    width = ctypes.c_uint()
    height = ctypes.c_uint()
    border = ctypes.c_uint()
    depth = ctypes.c_uint()
    lib.XGetGeometry(
        display,
        drawable,
        ctypes.byref(root_return),
        ctypes.byref(x),
        ctypes.byref(y),
        ctypes.byref(width),
        ctypes.byref(height),
        ctypes.byref(border),
        ctypes.byref(depth),
    )
    return drawable, width.value, height.value


def capture_window(window_id: int, width: int, height: int, output: Path) -> None:
    """Read the X11 window pixels and write them as a PNG file."""
    lib = ctypes.CDLL(ctypes.util.find_library("X11"))
    lib.XOpenDisplay.restype = ctypes.c_void_p
    lib.XOpenDisplay.argtypes = [ctypes.c_char_p]
    lib.XGetImage.restype = ctypes.POINTER(XImage)
    lib.XGetImage.argtypes = [
        ctypes.c_void_p,
        ctypes.c_ulong,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_uint,
        ctypes.c_uint,
        ctypes.c_ulong,
        ctypes.c_int,
    ]

    display = lib.XOpenDisplay(None)
    if not display:
        raise RuntimeError("cannot open the X11 display")
    drawable, width, height = _frame_window(lib, display, window_id)
    image = lib.XGetImage(display, drawable, 0, 0, width, height, ~0, 2)
    if not image:
        raise RuntimeError("XGetImage failed")

    data = image.contents
    raw = ctypes.string_at(data.data, data.bytes_per_line * data.height)
    red_shift = _channel_shift(data.red_mask)
    green_shift = _channel_shift(data.green_mask)
    blue_shift = _channel_shift(data.blue_mask)
    pixels = bytearray(data.width * data.height * 3)
    byte_order = "little" if data.byte_order == 0 else "big"

    for y in range(data.height):
        row = y * data.bytes_per_line
        for x in range(data.width):
            offset = row + x * 4
            value = int.from_bytes(raw[offset : offset + 4], byte_order)
            index = (y * data.width + x) * 3
            pixels[index] = (value & data.red_mask) >> red_shift
            pixels[index + 1] = (value & data.green_mask) >> green_shift
            pixels[index + 2] = (value & data.blue_mask) >> blue_shift

    image_bytes = Image.frombytes("RGB", (data.width, data.height), bytes(pixels))
    image_bytes.save(output)


def main() -> None:
    """Launch the app, run one conversion and capture the result."""
    import sys

    sys.path.insert(0, str(ROOT / "src"))

    from coords_to_csv.infrastructure.settings_store import Settings, SettingsStore
    from coords_to_csv.presentation import ui as ui_module
    from coords_to_csv.presentation.ui import App

    # The screenshot must not wait for a human to dismiss the completion box.
    ui_module.messagebox.showinfo = lambda *args, **kwargs: None
    ui_module.messagebox.showwarning = lambda *args, **kwargs: None
    ui_module.messagebox.showerror = lambda *args, **kwargs: None

    SOURCE.write_text(
        "NAME\n"
        "Point Alpha  55 45.317 N  37 37.207 E\n"
        "Point Bravo  59 56.123 N  30 18.456 E\n"
        "Point Charlie  48 51.204 N  2 17.394 E\n",
        encoding="utf-8",
    )

    app = App(
        store=SettingsStore(TMP / "coords-to-csv-screenshot-settings.json"),
        settings=Settings(
            language="en",
            delimiter=";",
            start_line=1,
            check_updates=False,
            window_geometry="940x760+60+60",
        ),
    )
    app.txt_path.set(str(SOURCE))
    app.csv_path.set(str(TARGET))
    app.deiconify()
    app.lift()
    app.attributes("-topmost", True)
    app.update()
    app.run()

    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        app.update()
        if "disabled" not in app.run_button.state() and TARGET.exists():
            break
        time.sleep(0.05)

    app.update()
    app.lift()
    time.sleep(0.4)
    app.update()

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    capture_window(
        app.winfo_id(),
        app.winfo_width(),
        app.winfo_height(),
        OUTPUT,
    )
    app.destroy()
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
