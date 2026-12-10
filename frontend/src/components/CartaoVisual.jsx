import { Nfc } from "lucide-react";
import { textoSobre } from "../lib/cores";
import { formatarData, formatarMoeda } from "../lib/formato";

const STATUS = { aberta: "Aberta", fechada: "Fechada", paga: "Paga" };

/** O cartão desenhado do canvas: cor própria, chip, status, vencimento e limite livre. */
export function CartaoVisual({ cartao }) {
  return (
    <div className="cartao-visual" style={{ background: cartao.cor, color: textoSobre(cartao.cor) }}>
      <div className="aro" style={{ right: -70, top: -80, width: 210, height: 210 }} />
      <div className="aro" style={{ right: -30, top: -40, width: 130, height: 130, opacity: 0.75 }} />
      <div className="cartao-topo">
        <span className="cartao-nome">{cartao.nome}</span>
        <span className="cartao-status">{STATUS[cartao.fatura.status]}</span>
      </div>
      <div className="cartao-meio">
        <div className="chip-cartao" aria-hidden="true">
          <span />
          <span />
        </div>
        <Nfc size={20} style={{ opacity: 0.7 }} aria-hidden="true" />
      </div>
      <div className="cartao-base">
        <div className="cartao-campo">
          <span className="cartao-rotulo">Vence</span>
          <span className="cartao-valor">{formatarData(cartao.fatura.vencimento)}</span>
        </div>
        <div className="cartao-campo dir">
          <span className="cartao-rotulo">Limite livre</span>
          <span className="cartao-valor">{formatarMoeda(cartao.limite_livre)}</span>
        </div>
      </div>
    </div>
  );
}
