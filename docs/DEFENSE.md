# Defense notes

Likely hard questions, with short answers in Spanish and where to show it in the
code. Bare file names in the graphics questions live in
`apps/game/modules/rendering/infrastructure/`; other paths start at the
repository root.

## Questions

1. **¿Cuáles son las pasadas de un cuadro?** Sombra, reflejo, escena HDR con MSAA,
   resolve, bloom, composición y HUD. (`moderngl_renderer.py`, `bloom.py`)
2. **¿Por qué hay un *bias* en las sombras?** Para evitar el *shadow acne*; crece
   cuando la luz es rasante. Si es demasiado grande, la sombra se despega del
   objeto (*peter-panning*). (`shaders.py`)
3. **¿Qué es PCF?** Se promedian los resultados de 9 comparaciones de
   profundidad, no 9 profundidades. Por eso la textura usa filtro `NEAREST`.
   (`shaders.py`)
4. **¿Por qué proyección ortográfica para la luz principal?** Es direccional: sus
   rayos son paralelos. El volumen sigue al jugador a lo largo de la calle, en
   pasos de un téxel para que los bordes no parpadeen. (`shadow_matrix`)
5. **¿Cómo funciona el reflejo?** Se escala la vista en Y por -1, se dibuja a
   media resolución y se lee en coordenadas de pantalla con Fresnel. Solo sirve
   para un plano.
6. **¿Cómo transforman las normales?** Con la inversa transpuesta de la matriz del
   modelo. Con escala no uniforme, usar `mat3(u_model)` dejaría la normal
   inclinada respecto a la superficie. (`shaders.py`)
7. **¿Dónde está la corrección gamma?** No está implementada. Habría que
   linealizar las texturas y codificar a sRGB después del *tone mapping*.
8. **¿Por qué transponen la matriz antes de enviarla?** `bytes()` de PyGLM la
   entrega por filas y OpenGL la espera por columnas.
9. **¿Cómo animan sin esqueleto?** El *vertex shader* elige las extremidades según
   su posición y las rota en una articulación, con pesos `smoothstep`. El mismo
   código corre en la pasada de sombra. (`shaders.py`)
10. **¿Cómo funciona el bloom?** Un umbral en el primer nivel, cinco reducciones y
    una ampliación aditiva con filtro tienda. (`bloom.py`)

11. **¿Cómo dibujan los objetos transparentes?** Al final, después de lo sólido.
    Primero solo la profundidad y luego el color sin escribirla, para que el tigre
    no muestre sus triángulos internos. No proyectan sombra. (`moderngl_renderer.py`)
12. **¿Desde dónde se ilumina el reflejo?** Desde la cámara reflejada bajo el piso,
    y se descarta todo lo que queda bajo el plano. (`moderngl_renderer.py`, `shaders.py`)
13. **¿Cómo hicieron los sombreros?** Son superficies de revolución: un perfil de
    puntos que se gira alrededor del eje vertical. (`costumes.py`)
14. **¿La sombra de la garra la calcula el *shadow map*?** No. Es geometría oscura
    animada sobre el muro, un recurso artístico para que la historia se lea. El
    *shadow map* corresponde solo a la luna. (`claw_shadow.py`)

## Questions about the game

- **¿Qué tiene que ver con el proverbio?** El rumor empieza con una voz; cada
  error suma otra; con tres, el tigre es real.
- **¿Cómo se gana y cómo se pierde?** Está en la pantalla de inicio y en la pausa;
  el final dice el motivo.
- **¿Por qué esta arquitectura?** Las reglas viven en dominios puros sin PyGame,
  así que las partidas completas se prueban sin abrir una ventana.
  (`docs/architecture.md`, ADR-0001)
- **¿Cómo saben que la persecución es justa?** Está simulada en
  `apps/game/modules/world/tests/test_chase.py`: sin esquivar no se escapa; con reflejos
  normales sí. (ADR-0002)

## Limitations to admit before being asked

- No gamma correction, no normal maps or PBR.
- Only the main light casts shadows.
- Not every line is voiced: recordings that contradicted the script were removed
  and those lines show subtitles only.
