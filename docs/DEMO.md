# Five-minute demo script

Spoken lines are in Spanish, ready to read aloud.

## Before presenting

1. Run `uv run python apps/game/main.py` early: loading takes a few seconds.
2. Leave the game on the title screen. `Esc` pauses once the match starts.
3. **Press `Esc` before switching windows**: losing focus does not pause.
4. The match has a clock: 120 s without progress adds a rumor voice and 240 s
   releases the tiger. Pause while you explain.
5. Practise the chase a few times. Dodge only when «¡ESQUIVA!» appears.

## Script

| Time | Do | Say |
|------|----|-----|
| 0:00 | Title screen | "«Tres personas hacen un tigre» es un proverbio chino: si una persona dice que hay un tigre, no le crees; si lo dicen tres, sí." |
| 0:30 | `Space`, look at the friend, `E` | "Despiertas en un mercado nocturno donde corre el rumor de un tigre. Nuestra misión es desmentir a tres testigos." |
| 1:00 | `F` near the first stall, examine the clue with `E` | "La Vista del Miedo muestra las auras y hace brillar la prueba real." |
| 1:30 | Question the witness, answer both correctly | "Primero dudamos de la historia y después mostramos la prueba." |
| 2:10 | `Esc`, `Esc`, then `F1` | "Ahora la parte gráfica: cada técnica se puede apagar en vivo." |
| 2:20 | Toggle `F6`, `F4`, `F2` one at a time, looking at the ground and lanterns | See the table below. |
| 3:20 | Walk to the plaza and look at the wall | "La testigo cree ver las garras de la bestia. Es la sombra de un pino." |
| 3:50 | Examine that clue, then give two wrong answers | "Si alimentamos el rumor, el miedo le da cuerpo." |
| 4:10 | Sprint with `Shift`, dodge with `A`/`D`, reach the gate | "Ahora hay que escapar de lo que nosotros mismos creamos." |
| 4:30 | Ending screen | Read the «porque…» lines: the game explains the result. |

## What to say for each technique

| Key | Technique | One-sentence explanation |
|-----|-----------|--------------------------|
| `F2` | Shadow mapping + PCF (also hides contact shadows) | "La escena se dibuja primero desde la luz para saber qué puntos no ve; se promedian 9 comparaciones para suavizar el borde." |
| `F4` | Multi-pass bloom | "Lo brillante se copia, se reduce cinco veces y se vuelve a sumar, creando el halo." |
| `F5` | MSAA 4x (subtle on a projector) | "Cada píxel guarda cuatro muestras de cobertura y profundidad para suavizar los bordes, sin ejecutar el shader cuatro veces." |
| `F6` | Planar reflection | "El mundo se dibuja otra vez reflejado bajo el piso; el efecto Fresnel decide cuánto refleja." |
| `F7` | Point lights (Blinn-Phong) | "Tres faroles aportan luz difusa y especular que se atenúa con la distancia." |
| `F8` | Exponential fog (clearest during the chase) | "El color se mezcla con la niebla según la distancia." |
| `F9` | ACES tone mapping | "La imagen se calcula en alto rango dinámico y se comprime a la pantalla sin quemar las luces." |

## If something goes wrong

- Getting caught is fine for the demo: the ending screen explains why. `Esc` then `R` restarts.
- The recorded voices come from an earlier script and do not always match the
  subtitles. If asked, say the on-screen text is the current version.
- Have the screenshots in `docs/screenshots/` ready as a backup.
