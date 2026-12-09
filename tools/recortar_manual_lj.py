"""Recortes hechos a mano (fracciones de la página 2000x1125) para las páginas donde el automático falló."""
import sys, json
from PIL import Image
PAG, OUT = sys.argv[1:3]
C = {971:(.30,.26,.98,.88),763:(.34,.16,.98,.90),478:(.22,.14,.96,.90),1053:(.22,.05,.98,.68),668:(.30,.12,.98,.88),757:(.34,.15,.98,.90),
 1017:(.25,.43,.98,.88),764:(.34,.16,.98,.90),615:(.18,.17,.72,.90),671:(.28,.05,.98,.88),37:(.33,.02,.70,.62),695:(.34,.05,.98,.90),
 729:(.29,.05,.98,.88),765:(.34,.16,.98,.90),766:(.34,.16,.98,.90),75:(.28,.05,.98,.70),642:(.27,.05,.98,.88),829:(.36,.06,.98,.80),
 640:(.27,.05,.98,.88),588:(.24,.03,.81,.85),752:(.30,.15,.98,.90),836:(.03,.17,.75,.85),995:(.38,.20,.80,.85)}
import glob
for p, (a, b, c, d) in C.items():
    im = Image.open(glob.glob(f"{PAG}/{p:04d}*.jpg")[0]).convert("RGB"); W, H = im.size
    r = im.crop((int(W*a), int(H*b), int(W*c), int(H*d)))
    px = [r.getpixel((x, 2)) for x in range(0, r.width, 20)] + [r.getpixel((2, y)) for y in range(0, r.height, 20)]
    bg = tuple(sorted(v[i] for v in px)[len(px)//2] for i in range(3)) if False else tuple(int(sum(v[i] for v in px)/len(px)) for i in range(3))
    s = max(r.size); l = Image.new("RGB", (s, s), (255, 255, 255)); l.paste(r, ((s-r.width)//2, (s-r.height)//2))
    l.resize((720, 720), Image.LANCZOS).save(f"{OUT}/{p}.webp", quality=82)
