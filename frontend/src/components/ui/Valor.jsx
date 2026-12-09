import { formatarMoeda } from "../../lib/format";

/** Valor de uma transação com sinal: + para receita e − para despesa. */
export function Valor({ valor, tipo }) {
  const receita = tipo === "RECEITA";
  return (
    <span className={`valor ${receita ? "valor-receita" : "valor-despesa"}`}>
      <span aria-hidden="true">{receita ? "+ " : "− "}</span>
      <span className="sr-only">{receita ? "entrada de " : "saída de "}</span>
      {formatarMoeda(valor)}
    </span>
  );
}
