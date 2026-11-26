import sys, time
sys.path.insert(0, "/home/claude/ciudad_viva/tools/art")
from engine import *
from textures import *

t0 = time.time()
sp = Sprite(2, 2, 90)
# casa 2x2: planta 1.4x1.2 centrada
x0, y0, x1, y1 = 0.35, 0.40, 1.65, 1.60
wall_py = facade(stucco((238, 226, 196)), [
    ("door", 24, 11, 22, {}),
    *window_row([50, 72], 18, 10, 14, shutter=(70, 120, 90)),
])
wall_px = facade(stucco((238, 226, 196)), [*window_row([22, 52], 18, 10, 14)])
sp.box(x0, y0, x1, y1, 0, 34, top=False, left=wall_py, right=wall_px)
sp.gable(x0, y0, x1, y1, 34, 26, shingle((168, 70, 52)), stucco((238, 226, 196)), ridge="x", ov=0.09)
img = sp.finish()
print(img.size, round(time.time() - t0, 2), "s", sp.meta())
bg = Image.new("RGBA", img.size, (120, 170, 90, 255))
bg.alpha_composite(img)
bg.convert("RGB").save("/tmp/claude-0/-home-claude/769b1faf-19a1-54f4-a557-fd170e94391f/scratchpad/art_test/house.png")
