"""Página digitalizada de texto vira preto e branco de verdade (1 bit, CCITT G4, até 200 pontos por polegada): três vezes menor e mais nítida. Foto, mapa e página escura ficam como estão."""
import io, sys
import pikepdf
from pikepdf import Name, PdfImage
from PIL import Image, ImageChops, ImageFilter
Image.MAX_IMAGE_PIXELS = None
def g4(b):
    f = io.BytesIO(); b.save(f, "TIFF", compression="group4", tiffinfo={278: b.height}); t = Image.open(io.BytesIO(f.getvalue())); o, n, inv = t.tag_v2[273][0], t.tag_v2[279][0], t.tag_v2[262]; return f.getvalue()[o:o + n], inv == 0
def texto(im, lado_pt, dpi=200):
    """A página em 1 bit, ou None se não é página de texto."""
    g = im.convert("L"); alvo = dpi * lado_pt / 72; k = alvo / max(g.size)
    if k < .97 or k > 1.05: g = g.resize((max(1, round(g.width * k)), max(1, round(g.height * k))), Image.LANCZOS)
    p = g.resize((max(1, g.width // 12), max(1, g.height // 12)), Image.BILINEAR).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(4)); fundo = p.resize(g.size, Image.BILINEAR)
    d = ImageChops.subtract(fundo, g); h = d.histogram(); n = sum(h); hf = fundo.histogram(); claro = sum(hf[140:]) / n; escuro = sum(h[60:]) / n; meio = sum(h[22:60]) / n
    if claro < .97 or not .001 < escuro < .16 or meio > .10: return None
    return d.point([255 if v < 46 else 0 for v in range(256)]).convert("1", dither=Image.Dither.NONE)
def roda(e, s):
    trocou = 0
    with pikepdf.open(e) as o:
        vis = set()
        for pg in o.pages:
            mb = [float(x) for x in pg.mediabox]; lado = max(mb[2] - mb[0], mb[3] - mb[1])
            if lado > 1300: continue
            for x in list(pg.images.values()):
                if x.objgen in vis: continue
                vis.add(x.objgen); w, h = int(x.Width), int(x.Height)
                if w * h < 500_000 or x.get("/ImageMask") or int(x.get("/BitsPerComponent", 8)) == 1: continue
                try: im = PdfImage(x).as_pil_image()
                except Exception: continue
                b = texto(im, lado * min(1, max(w, h) / (lado / 72 * 90)))
                if b is None: continue
                d, preto1 = g4(b)
                if len(d) > .8 * len(x.read_raw_bytes()): continue
                x.write(d, filter=Name.CCITTFaxDecode, decode_parms=pikepdf.Dictionary(K=-1, Columns=b.width, Rows=b.height, BlackIs1=not preto1)); x.Width, x.Height = b.size; x.ColorSpace = Name.DeviceGray; x.BitsPerComponent = 1
                for k in ("/Decode", "/SMask", "/Mask", "/Intent"):
                    if k in x: del x[k]
                trocou += 1
        o.save(s, compress_streams=True, object_stream_mode=pikepdf.ObjectStreamMode.generate)
    return trocou
if __name__ == "__main__": print(roda(*sys.argv[1:3]))
