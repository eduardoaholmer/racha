import { obterDestaques } from "../../api/painel";
import { Card } from "../../components/ui/Card";
import { IconeCategoria } from "../../components/ui/Icone";
import { Valor } from "../../components/ui/Valor";
import { useMes } from "../../context/MesContext";
import { mesParaTexto } from "../../lib/formato";
import { useDados } from "../../lib/useDados";

/** Contas fixas marcadas como destaque (ex.: juros de obra), em cards largos no rodapé. */
export function DestaquesCard() {
  const { mes } = useMes();
  const { dados } = useDados(() => obterDestaques(mes), [mes]);
  const { mes: nomeMes } = mesParaTexto(mes);
  if (!dados?.length) return null;

  return dados.map((d) => (
    <Card key={d.id} className="destaque">
      <div className="pilha" style={{ gap: 8, minWidth: 0 }}>
        <h2 className="card-titulo">{d.descricao}</h2>
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 10 }}>
          <Valor valor={d.valor} tamanho="p" aproximado={d.estimado} />
          {d.estimado && <span className="pilula pilula-p pilula-aviso" style={{ fontSize: 12 }}>estimado</span>}
          {d.status === "pago" && <span className="pilula pilula-p pilula-positiva" style={{ fontSize: 12 }}>pago</span>}
        </div>
        <span className="rotulo">
          {d.categoria} de {nomeMes.toLowerCase()}
          {d.vencimento ? `, vence no dia ${d.vencimento.slice(8, 10)}` : ""}
        </span>
      </div>
      <div className="icone-circulo grande aviso">
        <IconeCategoria nome={d.icone ?? "tag"} size={26} strokeWidth={1.8} />
      </div>
    </Card>
  ));
}
