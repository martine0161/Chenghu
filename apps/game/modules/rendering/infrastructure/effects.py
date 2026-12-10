"""Graphics techniques that can be switched on and off during a live demo."""

from __future__ import annotations

from dataclasses import dataclass, field

# key name -> (effect attribute, on-screen label)
EFFECTS: tuple[tuple[str, str, str], ...] = (
    ("F2", "shadows", "Sombras (shadow mapping + PCF)"),
    ("F4", "bloom", "Resplandor (bloom multi-pasada)"),
    ("F5", "msaa", "Antialiasing (MSAA 4x)"),
    ("F6", "reflections", "Suelo mojado (reflexión planar)"),
    ("F7", "lights", "Luces de faroles (Blinn-Phong)"),
    ("F8", "fog", "Niebla exponencial al cuadrado"),
    ("F9", "tonemap", "Tone mapping (ACES)"),
)

ENDING_HOLD_SEC = 3.0
ENDING_FADE_SEC = 1.0
LEGEND_SEC = 6.0


@dataclass
class GraphicsSettings:
    shadows: bool = True
    bloom: bool = True
    msaa: bool = True
    reflections: bool = True
    lights: bool = True
    fog: bool = True
    tonemap: bool = True
    legend_until: float = field(default=0.0, compare=False)
    legend_pinned: bool = field(default=False, compare=False)

    def toggle(self, key: str, now: float) -> bool:
        """Apply a function key. F1 pins the legend; the others flip one effect."""
        if key == "F1":
            self.legend_pinned = not self.legend_pinned
            self.legend_until = 0.0
            return True
        for name, attribute, _ in EFFECTS:
            if name == key:
                setattr(self, attribute, not getattr(self, attribute))
                self.legend_until = now + LEGEND_SEC
                return True
        return False

    def legend(self, now: float) -> list[tuple[str, bool]]:
        """Lines to show, each with whether its effect is on. Empty when hidden."""
        if not self.legend_pinned and now >= self.legend_until:
            return []
        return [
            (f"{key}  {label}: {'SÍ' if getattr(self, attr) else 'NO'}", getattr(self, attr))
            for key, attr, label in EFFECTS
        ]


def ending_fade(elapsed: float) -> float:
    """Opacity of the results panel: the scene stays visible before it fades in."""
    return min(1.0, max(0.0, (elapsed - ENDING_HOLD_SEC) / ENDING_FADE_SEC))
