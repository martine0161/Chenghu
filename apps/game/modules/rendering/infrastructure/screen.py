"""Where the fixed-size picture goes inside a window of any size."""

from __future__ import annotations


def fit_viewport(
    picture: tuple[int, int], screen: tuple[int, int]
) -> tuple[int, int, int, int]:
    """Scale the picture as large as possible, centred, keeping its shape."""
    scale = min(screen[0] / picture[0], screen[1] / picture[1])
    width, height = round(picture[0] * scale), round(picture[1] * scale)
    return (screen[0] - width) // 2, (screen[1] - height) // 2, width, height
