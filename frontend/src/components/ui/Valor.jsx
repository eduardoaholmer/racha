import { partesMoeda } from "../../lib/formato";

/** "R$ 5.304,28" com R$ e centavos em cinza, como nos cards do canvas. */
export function Valor({ valor, tamanho = "m", aproximado = false }) {
  const { negativo, inteiro, centavos } = partesMoeda(valor);
  return (
    <p className={`valor valor-${tamanho}${negativo ? " negativo" : ""}`}>
      <span className="moeda">
        {aproximado ? "≈ " : ""}
        {negativo ? "− " : ""}R$
      </span>
      <span className="inteiro">{inteiro}</span>
      <span className="centavos">,{centavos}</span>
    </p>
  );
}
