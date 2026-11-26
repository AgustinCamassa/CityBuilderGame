import sys, time
sys.path.insert(0, "/home/claude/ciudad_viva/tools/art")
from PIL import Image
OUT = "/tmp/claude-0/-home-claude/769b1faf-19a1-54f4-a557-fd170e94391f/scratchpad/art_test/"

def sheet(sprites, name, cols=3, bg=(118, 172, 88, 255), scale=1.0):
    imgs = []
    for fn in sprites:
        t = time.time()
        sp = fn()
        im = sp.finish()
        print(fn.__name__, im.size, round(time.time() - t, 1), "s")
        imgs.append(im)
    cw = max(i.width for i in imgs); ch = max(i.height for i in imgs)
    rows = (len(imgs) + cols - 1) // cols
    S = Image.new("RGBA", (cw * cols, ch * rows), bg)
    for k, im in enumerate(imgs):
        S.alpha_composite(im, ((k % cols) * cw + (cw - im.width) // 2, (k // cols) * ch + (ch - im.height)))
    if scale != 1.0:
        S = S.resize((int(S.width * scale), int(S.height * scale)), Image.LANCZOS)
    S.convert("RGB").save(OUT + name)
    print("saved", name, S.size)
