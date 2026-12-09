import { Repeat } from "lucide-react";
import { Link } from "react-router-dom";
import { obterAssinaturas } from "../../api/importacao";
import { Card, IconeCirculo } from "../../components/ui/Card";
import { Valor } from "../../components/ui/Valor";
import { formatarData, formatarMoeda } from "../../lib/formato";
import { useDados } from "../../lib/useDados";

/** Cobranças recorrentes descobertas no histórico (não cadastradas como conta fixa). */
export function AssinaturasCard() {
  const { dados } = useDados(obterAssinaturas, []);
  if (!dados?.ativas) return null;
  return (
    <Card>
      <div className="card-cab">
        <div className="card-cab-texto">
          <h2 className="card-titulo">Assinaturas encontradas</h2>
          <Valor valor={dados.total_mensal} />
          <span className="rotulo">
            por mês em {dados.ativas} {dados.ativas === 1 ? "cobrança recorrente" : "cobranças recorrentes"}
          </span>
        </div>
        <IconeCirculo icone={Repeat} />
      </div>
      <table className="linhas">
        <tbody>
          {dados.itens.filter((a) => a.ativa).slice(0, 5).map((a) => (
            <tr key={a.estabelecimento}>
              <th scope="row">
                {a.nome}
                <span className="linha-sub" style={{ display: "block" }}>
                  {a.meses} meses · próxima ~{formatarData(a.proxima_estimada)}
                </span>
              </th>
              <td className="num">{formatarMoeda(a.valor_mensal)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <Link className="rotulo" to="/transacoes">Ver no extrato</Link>
    </Card>
  );
}
