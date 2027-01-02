"""R142 (titular, 01/01/2027): a trilha do topo do Início recortada do desenho original, sem o fundo.

Cada ponto fica com a sua cor e com a transparência que falta para o papel em volta: nada é redesenhado. Os círculos continuam brancos por dentro, e
as letras ganham uma claridade por trás, para se lerem sobre a pedra e a mata.
Uso: python estudos/trilha_inicio/recortar.py estudos/trilha_inicio/desenho-original.png eldorado/base/painel/pagina/arte/trilha-inicio.webp
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

K, Y0, W = 2, 196, 1536                       # o dobro do tamanho; a trilha ocupa da linha 196 à 343
H = 343 - Y0
CX, CY = (327, 548, 754, 997, 1227), 260.5 - Y0    # os centros dos cinco círculos


def numeros(img):
    return np.asarray(img).astype(float) / 255


def mascara(desenhar, borrao):
    m = Image.new("L", (W * K, H * K))
    desenhar(ImageDraw.Draw(m))
    return numeros(m.filter(ImageFilter.GaussianBlur(borrao)))


def caixa(d, x0, y0, x1, y1):
    d.rectangle([x0 * K, (y0 - Y0) * K, x1 * K, (y1 - Y0) * K], fill=255)


def circulo(d, x, r):
    d.ellipse([(x - r) * K, (CY - r) * K, (x + r) * K, (CY + r) * K], fill=255)


def corta(v, c, t):
    return np.clip((v - c) / (t - c), 0, 1)


def main(entra, sai):
    im = Image.open(entra).convert("RGB").crop((0, Y0, W, 343)).resize((W * K, H * K), Image.LANCZOS)
    cor0 = numeros(im)
    papel = np.maximum(numeros(im.filter(ImageFilter.MaxFilter(45)).filter(ImageFilter.GaussianBlur(10))), cor0)
    a = np.max((papel - cor0) / np.maximum(papel, .02), -1)
    letras = mascara(lambda d: [caixa(d, x - 56, 287, x + 56, 342) for x in CX], 3) * corta(a, .16, .80)
    aneis = mascara(lambda d: [circulo(d, x, 24.5) for x in CX], 1.2) * corta(a, .10, .85)
    linha = mascara(lambda d: caixa(d, 234, 256.5, 1346, 264.5), 1) * corta(a, .20, .85)
    luz = mascara(lambda d: circulo(d, 754, 66), 8) * corta(a, .035, .9)
    al = np.maximum.reduce([letras, aneis, linha, luz])
    frente = np.clip((cor0 - (1 - a[..., None]) * papel) / np.maximum(a[..., None], .04), 0, 1)
    disco = mascara(lambda d: [circulo(d, x, 21) for x in CX], .8)
    halo = Image.fromarray((letras * 255).astype("uint8")).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(5))
    branco = np.maximum(disco, np.clip(numeros(halo) * 1.9, 0, .80)) * (1 - al)
    fim = al + branco
    cor = (frente * al[..., None] + branco[..., None]) / np.maximum(fim, 1e-4)[..., None]
    img = (np.dstack([cor, fim]) * 255).round().clip(0, 255).astype("uint8")
    Image.fromarray(img, "RGBA").save(sai, quality=92, method=6, alpha_quality=95)


if __name__ == "__main__":
    main(*sys.argv[1:3])
