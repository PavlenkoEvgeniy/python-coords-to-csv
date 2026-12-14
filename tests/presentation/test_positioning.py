"""Tests for dialog positioning."""

from __future__ import annotations

from coords_to_csv.presentation.positioning import center_over_parent, centered_origin


class FakeWindow:
    def __init__(self) -> None:
        self.geometry_calls: list[str] = []

    def update_idletasks(self) -> None:
        pass

    def update(self) -> None:
        pass

    def winfo_reqwidth(self) -> int:
        return 200

    def winfo_reqheight(self) -> int:
        return 100

    def geometry(self, spec: str) -> None:
        self.geometry_calls.append(spec)


class FakeParent:
    def winfo_width(self) -> int:
        return 800

    def winfo_height(self) -> int:
        return 600

    def winfo_rootx(self) -> int:
        return 100

    def winfo_rooty(self) -> int:
        return 50


def test_centered_origin() -> None:
    assert centered_origin((800, 600), (200, 100)) == (300, 250)
    assert centered_origin((100, 100), (200, 200)) == (-50, -50)


def test_center_over_parent() -> None:
    window = FakeWindow()

    center_over_parent(window=window, parent=FakeParent())

    assert window.geometry_calls == ["200x100+400+300"]


def test_center_over_parent_with_explicit_size() -> None:
    window = FakeWindow()

    center_over_parent(
        window=window,
        parent=FakeParent(),
        width=300,
        height=200,
    )

    assert window.geometry_calls == ["300x200+350+250"]
