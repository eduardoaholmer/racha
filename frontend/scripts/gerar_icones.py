"""Gera o símbolo do Racha (SVG) e os ícones PNG do PWA.

Uso: python frontend/scripts/gerar_icones.py   (precisa de Pillow)

O símbolo é um círculo partido por uma rachadura em zigue-zague: metade lima (você),
metade coral (a outra pessoa). Tudo é desenhado a partir das mesmas coordenadas, num
quadro de 512 x 512, para o SVG e os PNGs ficarem idênticos.
"""
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

LIMA = "#C5F05A"
CORAL = "#FF8C69"
FUNDO = "#0D0F12"
RACHADURA = [(256, 30), (222, 128), (292, 212), (220, 300), (290, 388), (256, 482)]
RAIO = 214
PUBLIC = Path(__file__).resolve().parent.parent / "public"


def _poligono_esquerdo():
    return [(0, 0), (256, 0), *RACHADURA, (256, 512), (0, 512)]


def _poligono_direito():
    return [(512, 0), (256, 0), *RACHADURA, (256, 512), (512, 512)]


def svg(com_fundo: bool) -> str:
    pontos = " ".join(f"{x},{y}" for x, y in RACHADURA)
    esq = " ".join(f"{x},{y}" for x, y in _poligono_esquerdo())
    dir_ = " ".join(f"{x},{y}" for x, y in _poligono_direito())
    fundo = f'<rect width="512" height="512" rx="112" fill="{FUNDO}"/>' if com_fundo else ""
    traco = FUNDO if com_fundo else "var(--rachadura, #0D0F12)"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="Racha">
  <defs>
    <clipPath id="esq"><polygon points="{esq}"/></clipPath>
    <clipPath id="dir"><polygon points="{dir_}"/></clipPath>
  </defs>
  {fundo}
  <circle cx="256" cy="256" r="{RAIO}" fill="{LIMA}" clip-path="url(#esq)"/>
  <circle cx="256" cy="256" r="{RAIO}" fill="{CORAL}" clip-path="url(#dir)"/>
  <polyline points="{pontos}" fill="none" stroke="{traco}" stroke-width="22" stroke-linejoin="round" stroke-linecap="round"/>
</svg>
"""


def png(tamanho: int, escala_simbolo: float, arredondado: bool) -> Image.Image:
    """Desenha em 4x e reduz, para bordas suaves. `escala_simbolo` < 1 deixa margem (ícone maskable)."""
    s = 2048 / 512
    base = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0))
    fundo = Image.new("L", (2048, 2048), 0)
    ImageDraw.Draw(fundo).rounded_rectangle((0, 0, 2047, 2047), radius=int(112 * s) if arredondado else 0, fill=255)
    base.paste(Image.new("RGBA", (2048, 2048), FUNDO), mask=fundo)

    simbolo = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0))
    circulo = Image.new("L", (2048, 2048), 0)
    c, r = 256 * s, RAIO * s
    ImageDraw.Draw(circulo).ellipse((c - r, c - r, c + r, c + r), fill=255)
    for poligono, cor in ((_poligono_esquerdo(), LIMA), (_poligono_direito(), CORAL)):
        metade = Image.new("L", (2048, 2048), 0)
        ImageDraw.Draw(metade).polygon([(x * s, y * s) for x, y in poligono], fill=255)
        simbolo.paste(Image.new("RGBA", (2048, 2048), cor), mask=ImageChops.multiply(circulo, metade))
    ImageDraw.Draw(simbolo).line([(x * s, y * s) for x, y in RACHADURA], fill=FUNDO, width=int(22 * s), joint="curve")

    if escala_simbolo != 1:
        lado = int(2048 * escala_simbolo)
        reduzido = simbolo.resize((lado, lado), Image.LANCZOS)
        simbolo = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0))
        simbolo.paste(reduzido, ((2048 - lado) // 2, (2048 - lado) // 2))
    base.alpha_composite(simbolo)
    return base.resize((tamanho, tamanho), Image.LANCZOS)


def main() -> None:
    (PUBLIC / "icons").mkdir(parents=True, exist_ok=True)
    (PUBLIC / "favicon.svg").write_text(svg(com_fundo=True), encoding="utf-8")
    (PUBLIC / "logo.svg").write_text(svg(com_fundo=False), encoding="utf-8")
    png(192, 1, True).save(PUBLIC / "icons" / "icon-192.png")
    png(512, 1, True).save(PUBLIC / "icons" / "icon-512.png")
    # Maskable: fundo cheio até a borda e símbolo dentro da zona segura (80% central).
    png(512, 0.72, False).save(PUBLIC / "icons" / "maskable-512.png")
    png(180, 0.86, False).convert("RGB").save(PUBLIC / "icons" / "apple-touch-icon.png")
    print("ícones gerados em", PUBLIC)


if __name__ == "__main__":
    main()
