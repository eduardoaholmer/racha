import { useState } from "react";
import { comprasDaFatura, desfazerPagamentoFatura, pagarFatura } from "../api/cartoes";
import { useMembro } from "../context/AuthContext";
import { formatarData, formatarMoeda, mesParaTexto } from "../lib/formato";
import { avisarAlteracao, useDados } from "../lib/useDados";
import { EstadoCard } from "./ui/Card";
import { Modal } from "./ui/Controles";

/** Compras de uma fatura (`competencia` = "2026-12-01") e o botão de pagar. */
export function FaturaModal({ cartao, fatura, aoFechar }) {
  const mes = fatura.competencia.slice(0, 7);
  const membro = useMembro();
  const compras = useDados(() => comprasDaFatura(cartao.id, mes), [cartao.id, mes]);
  const [salvando, setSalvando] = useState(false);
  const { mes: nomeMes, ano } = mesParaTexto(mes);

  async function alternarPagamento() {
    setSalvando(true);
    try {
      if (fatura.status === "paga") await desfazerPagamentoFatura(cartao.id, mes);
      else await pagarFatura(cartao.id, mes);
      avisarAlteracao();
      aoFechar();
    } finally {
      setSalvando(false);
    }
  }

  return (
    <Modal titulo={`${cartao.nome} · fatura de ${nomeMes.toLowerCase()} ${ano}`} aoFechar={aoFechar}>
      <div style={{ display: "flex", justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
        <div className="pilha" style={{ gap: 4 }}>
          <span className="rotulo">Total</span>
          <strong className="num" style={{ fontSize: 22 }}>{formatarMoeda(fatura.valor)}</strong>
        </div>
        <div className="pilha" style={{ gap: 4, alignItems: "flex-end" }}>
          <span className="rotulo">Fecha {formatarData(fatura.fechamento)} · vence {formatarData(fatura.vencimento)}</span>
          {Number(fatura.valor) > 0 && (
            <button type="button" className="btn btn-p" onClick={alternarPagamento} disabled={salvando}>
              {fatura.status === "paga" ? "Desfazer pagamento" : "Marcar como paga"}
            </button>
          )}
        </div>
      </div>
      <EstadoCard {...compras} />
      {compras.dados && (
        compras.dados.length === 0 ? (
          <p className="vazio">Nenhuma compra nesta fatura.</p>
        ) : (
          <table className="linhas">
            <tbody>
              {compras.dados.map((c) => (
                <tr key={c.id}>
                  <th scope="row">
                    {c.descricao}
                    {c.parcela_total ? ` (${c.parcela_num}/${c.parcela_total})` : ""}
                    <span className="linha-sub" style={{ display: "block" }}>
                      {formatarData(c.data)} · {c.categoria.nome}
                      {c.da_casa ? " · casa" : ""} · {membro(c.usuario_id).nome}
                    </span>
                  </th>
                  <td className="num">{formatarMoeda(c.valor)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )
      )}
    </Modal>
  );
}
