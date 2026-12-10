/** Luminância relativa (WCAG) de uma cor "#rrggbb". */
export function luminancia(hex) {
  const canais = hex
    .replace("#", "")
    .match(/.{2}/g)
    .map((c) => {
      const v = parseInt(c, 16) / 255;
      return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
    });
  return 0.2126 * canais[0] + 0.7152 * canais[1] + 0.0722 * canais[2];
}

export function contraste(a, b) {
  const [l1, l2] = [luminancia(a), luminancia(b)].sort((x, y) => y - x);
  return (l1 + 0.05) / (l2 + 0.05);
}

/** Texto escuro ou branco, o que tiver mais contraste sobre a cor de fundo (cores de membro e de cartão são livres). */
export function textoSobre(fundo) {
  if (!/^#[0-9a-f]{6}$/i.test(fundo ?? "")) return "#ffffff";
  return contraste(fundo, "#10130a") >= contraste(fundo, "#ffffff") ? "#10130a" : "#ffffff";
}
