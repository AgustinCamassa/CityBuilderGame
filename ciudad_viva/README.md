# Ciudad Viva — city builder estilo SimCity BuildIt + Cities: Skylines para Android (Godot 4.7)

Prototipo jugable de un juego de construcción de ciudades para móvil, hecho con **GDScript** y gráficos
**pre-renderizados** (sprites isométricos con volumen, texturas y sombras, generados por un script de Python
incluido en `tools/art/`). Orientación horizontal, controles táctiles.

## Cómo abrirlo

1. Abre **Godot 4.7** → *Importar* → selecciona `project.godot`.
2. La primera vez, el editor escanea los scripts (necesario para los `class_name`) e **importa los PNG** de
   `assets/`. Espera a que termine.
3. Pulsa **F5** para ejecutar en el PC.

Controles en PC: clic izquierdo = tocar/arrastrar, rueda = zoom, clic derecho (mantener) = mover el mapa.
En el móvil: 1 dedo = mover mapa / tocar, 2 dedos = pellizcar para zoom.

## Mecánicas de SimCity BuildIt y Cities: Skylines incluidas

| Sistema | Inspiración | Descripción |
|---|---|---|
| Mapa y autopista | Cities: Skylines | 60×60 casillas en **25 zonas de 12×12**. La autopista entra por el borde sur; **solo funcionan los edificios conectados por calle a la autopista**. |
| Producción en paralelo vs. en cola | SimCity BuildIt | Las **fábricas** producen todas sus ranuras **en paralelo** (materias primas sin coste), mientras que las **tiendas** procesan ingredientes en una **cola secuencial**. |
| Suministros (4 tipos) | SimCity BuildIt | **Energía**, **Agua**, **Alcantarillado** (Desagüe / Planta de aguas residuales) y **Residuos** (Vertedero / Planta de reciclaje). Si falta suministro caen la felicidad y los impuestos. |
| Contaminación y limpieza del aire | SimCity BuildIt / Cities: Skylines | Las fábricas, la planta eléctrica de carbón, el desagüe y el vertedero generan un **radio de contaminación** (visible al colocarlos y en la capa de Contaminación). Si alcanza una vivienda baja su felicidad e impide mejorarla a niveles altos. Los parques limpian el aire y las plantas solar/residual/reciclaje ofrecen alternativas limpias. |
| Especializaciones (+% población) | SimCity BuildIt | **Parques**, **Ocio** (Cine, Estadio) y **Educación** (Escuela, Universidad) aumentan hasta un **+100% la población y los impuestos** de las viviendas dentro de su radio. |
| Materiales de expansión | SimCity BuildIt | **Excavadora, Apisonadora y Hormigonera** para desbloquear zonas del mapa; **Cámara, Candado y Viga de acero** para ampliar el almacén (o Simcash para suplir los que falten). Se consiguen al cobrar impuestos, recoger bienes, entregar pedidos, apagar incidentes, alcanzar hitos o en el Comercio Global. |
| Comercio Global y Depósito Comercial | SimCity BuildIt | En **Mercado** puedes **comprar** lotes de bienes (y materiales raros) de ciudades vecinas simuladas (*Ciudad de Daniel*, *Villa Sol*…) o **vender** tus excedentes en tus 6 cajas eligiendo cantidad y precio (desde -20% hasta +60%). |
| Servicios por ruta y capacidad | Cities: Skylines | Policía, bomberos y salud cubren **por distancia de carretera** (no en línea recta) y tienen **capacidad de habitantes**: si se saturan baja la calidad del servicio. |
| Tráfico, carriles y Transporte Público | Cities: Skylines | Cada edificio carga su ruta hacia la autopista. Calle (2 carriles) → Avenida (4, nivel 5) → Bulevar (6, nivel 10). Las **Paradas de autobús** (-25%) y **Estaciones de metro** (-45%) reducen el tráfico generado por las viviendas cercanas por ruta. |
| Gobierno: Impuestos, Políticas e Hitos | Cities: Skylines | Ajusta el **tipo impositivo** (6%..14%, equilibrando ingresos y felicidad), activa **7 políticas municipales** (*Detectores de humo*, *Vigilancia vecinal*, *Barrios verdes*, *Ahorro de agua*, *Fomento industrial*, *Reciclaje obligatorio*, *Transporte gratuito*) y alcanza **8 hitos de población** (*Aldea* → *Megalópolis*) con recompensas. |
| Capas de información (Info Views) | Cities: Skylines | Botón **Capas** en la barra superior para visualizar en el mapa: *Tráfico*, *Policía*, *Bomberos*, *Salud*, *Contaminación*, *Ocio/Educación* y *Transporte*. |
| Incidentes (incendios y delitos) | SimCity / Cities: Skylines | Pueden declararse **incendios** o **delitos** en las viviendas (menos frecuentes si tienen cobertura o políticas activas). Los bomberos/policías con cobertura los resuelven automáticamente, o puedes **tocar el icono sobre la casa** para resolverlos al instante y ganar monedas, XP y materiales. |
| Guardado | — | Automático (`user://ciudad_viva_save.json`, compatible con versiones v2 y v3). |
| Monetización | — | **Solo DEMO** (anuncio simulado y compras gratuitas simuladas). |

## Estructura

```
project.godot            Configuración (autoloads, pantalla 1920x1080, renderer GL Compatibility)
scenes/main.tscn         Única escena: un nodo con main.gd
scripts/
  game_data.gd           [autoload GameData] TODO el balance: edificios, bienes, políticas, hitos, materiales
  game_state.gd          [autoload GameState] ciudad inicial, ticks y guardado/carga
    gs_core.gd           ┐ cadena de herencia del estado:
    gs_city.gd           │ core (monedas/almacén/materiales) → city (mapa/tráfico/contaminación/casas)
    gs_production.gd     │ → production (fábricas en paralelo/tiendas/pedidos)
    gs_economy.gd        ┘ → economy (mercado global/depósito/políticas/hitos/incidentes) → game_state
  monetization.gd        [autoload Monetization] anuncios y compras (DEMO)
  main.gd                Crea mapa + HUD
  city_map.gd            Cámara, gestos táctiles, modos (colocar / carreteras) y capa activa
  city_ground.gd         Césped infinito, zonas, autopista y carreteras (con nivel y congestión)
  city_cars.gd           Coches decorativos (máx. 14, sin simulación)
  city_renderer.gd       Árboles y edificios ordenados por profundidad
  city_overlay.gd        Capas de información, iconos, incidentes, barras, humo, selección y «fantasma»
  art.gd                 [class_name Art] Carga de sprites (con mipmaps) y piel de la interfaz; con respaldo procedural
  art_meta.gd            GENERADO: anclajes (ox, oy), tamaños y puntos de humo de cada sprite
  building_art.gd        Dibujo procedural de respaldo si falta un PNG
  draw_kit.gd            Primitivas isométricas (cajas, rombos, elipses…)
  hud.gd                 Barra superior/inferior, selector de capas, barra de colocación y avisos
  ui/                    Ventanas modales (construir, edificio, pedidos, mercado, gobierno, almacén, zona, tienda, menú, tutorial)
assets/                  PNG generados: buildings/ (34 edificios + 12 coches), world/, ui/, goods/ (25 iconos)
tools/art/               Generador de gráficos isométricos en Python (`python tools/art/build_all.py`)
```
