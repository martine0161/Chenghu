# Five-minute demo script

Spoken lines are in Spanish, ready to read aloud.

## Before presenting

1. Run `uv run python apps/game/main.py` early: loading takes a few seconds.
2. Leave the game on the title screen. `Esc` pauses once the match starts.
3. The match has a clock: 120 s without progress adds a rumor voice and 240 s
   releases the tiger. Pause while you explain.

## Script

| Time | Do | Say |
|------|----|-----|
| 0:00 | Title screen | "«Tres personas hacen un tigre» es un proverbio chino: una mentira repetida tres veces se vuelve verdad." |
| 0:30 | `Space`, look at the friend, `E` | "Despiertas en un mercado nocturno donde corre el rumor de un tigre." |
| 1:00 | `F` near the first stall, examine the clue with `E` | "La Vista del Miedo muestra las auras y ayuda a encontrar la prueba real." |
| 1:40 | Question the witness: answer both questions correctly (`1`/`2`/`3`) | "Con evidencia, el rumor se desarma." |
| 2:10 | `Esc` to resume if paused, then `F1` | "Ahora la parte gráfica: cada técnica se puede apagar en vivo." |
| 2:20 | Toggle `F6`, `F4`, `F2`, `F5` one at a time, looking at the ground and lanterns | See the table below. |
| 3:40 | Examine the next clue, then give two wrong answers | "Si alimentas el rumor, el miedo le da cuerpo." |
| 4:10 | Sprint with `Shift`, dodge with `A`/`D` when the screen says «¡ESQUIVA!», reach the gate | "El tigre es real porque tres voces lo crearon." |
| 4:30 | Ending screen (bitter victory if you escape, defeat if caught) | Read aloud the «porque…» lines: the game explains the result. |

## What to say for each technique

| Key | Technique | One-sentence explanation |
|-----|-----------|--------------------------|
| `F2` | Shadow mapping + PCF | "La escena se dibuja primero desde la luna para saber qué puntos no ve; se promedian 9 muestras para suavizar el borde." |
| `F4` | Multi-pass bloom | "Lo brillante se copia, se reduce cinco veces y se vuelve a sumar, creando el halo." |
| `F5` | MSAA 4x | "Cada píxel se muestrea cuatro veces en los bordes para eliminar los dientes de sierra." |
| `F6` | Planar reflection | "El mundo se dibuja otra vez con una cámara reflejada bajo el piso; el efecto Fresnel decide cuánto refleja cada charco." |
| `F7` | Blinn-Phong point lights | "Cada farol aporta luz difusa y especular que se atenúa con la distancia." |
| `F8` | Exponential fog | "El color se mezcla con la niebla según la distancia al cuadrado." |
| `F9` | ACES tone mapping | "La imagen se calcula en alto rango dinámico y se comprime a la pantalla sin quemar las luces." |

## If something goes wrong

- Getting caught is fine for the demo: the ending screen explains why. `Esc` then `R` restarts.
- Practise the chase a couple of times beforehand; the first dodge is the hard one.
- Have the screenshots in `docs/screenshots/` ready as a backup.
