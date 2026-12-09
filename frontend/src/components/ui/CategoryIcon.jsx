import { iconeDaCategoria } from "../../lib/categorias";

export function CategoryIcon({ nome, tipo, tamanho = 18 }) {
  const Icone = iconeDaCategoria(nome);
  return (
    <span className={`categoria-icone categoria-icone-${tipo?.toLowerCase()}`} aria-hidden="true">
      <Icone size={tamanho} />
    </span>
  );
}
