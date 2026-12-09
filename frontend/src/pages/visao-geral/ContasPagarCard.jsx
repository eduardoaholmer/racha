import { CalendarDays } from "lucide-react";
import { useState } from "react";
import { desfazerPagamentoFatura, pagarFatura } from "../../api/cartoes";
import { obterContasAPagar } from "../../api/painel";
import { desfazerPagamento, pagarTransacao } from "../../api/transacoes";
import { Card, EstadoCard, IconeCirculo } from "../../components/ui/Card";
import { Valor } from "../../components/ui/Valor";
import { useMes } from "../../context/MesContext";
import { formatarMoeda, mesParaTexto } from "../../lib/formato";
import { avisarAlteracao, useDados } from "../../lib/useDados";

const dois = (n) => String(n).padStart(2, "0");

export function ContasPagarCard() {
  const { mes } = useMes();
  const { dados, erro, carregando, recarregar } = useDados(() => obterContasAPagar(mes), [mes]);
  const [diaEscolhido, setDiaEscolhido] = useState(null);
  const [salvando, setSalvando] = useState(null);
  const { mes: nomeMes } = mesParaTexto(mes);

  const proximoDia = dados?.proxima ? Number(dados.proxima.slice(8, 10)) : null;
  const dias = dados?.dias ?? [];
  const dia = dias.some((d) => d.dia === diaEscolhido) ? diaEscolhido : proximoDia ?? dias[0]?.dia ?? null;
  const itens = (dados?.itens ?? []).filter((i) => dia === null || Number(i.vencimento.slice(8, 10)) === dia);
  const subtotal = itens.reduce((s, i) => s + Number(i.valor), 0);

  async function alternar(item) {
    setSalvando(`${item.tipo}-${item.id}`);
    try {
      const pago = item.status === "pago";
      if (item.tipo === "fatura") {
        await (pago ? desfazerPagamentoFatura : pagarFatura)(item.cartao_id, mes);
      } else {
        await (pago ? desfazerPagamento : pagarTransacao)(item.id);
      }
      avisarAlteracao();
    } finally {
      setSalvando(null);
    }
  }

  return (
    <Card>
      <div className="card-cab">
        <div className="card-cab-texto">
          <div className="card-titulo-linha">
            <h2 className="card-titulo">Contas a pagar</h2>
            {proximoDia && <span className="rotulo">· próxima dia {dois(proximoDia)}</span>}
          </div>
          {dados && (
            <div className="pilha">
              <Valor valor={dados.em_aberto} />
              <span className="rotulo">
                falta pagar em {nomeMes.toLowerCase()} · {dados.pagas} de {dados.quantidade} pagas
              </span>
            </div>
          )}
        </div>
        <IconeCirculo icone={CalendarDays} />
      </div>

      <EstadoCard carregando={carregando} erro={erro} recarregar={recarregar} />

      {dados && dados.quantidade === 0 && <p className="rotulo">Nenhuma conta com vencimento neste mês.</p>}

      {dias.length > 0 && (
        <>
          <div
            role="group"
            aria-label="Dia de vencimento"
            className="chips-dia"
            style={dias.length > 5 ? { gridTemplateColumns: `repeat(${dias.length}, 56px)`, overflowX: "auto" } : undefined}
          >
            {dias.map((d) => (
              <button
                key={d.dia}
                type="button"
                className="chip-dia"
                aria-pressed={d.dia === dia}
                aria-label={`Dia ${dois(d.dia)}, ${d.quantidade} ${d.quantidade === 1 ? "conta" : "contas"}`}
                onClick={() => setDiaEscolhido(d.dia)}
              >
                <span>{dois(d.dia)}</span>
                <span className="pontos" aria-hidden="true">
                  {Array.from({ length: Math.min(d.quantidade, 5) }, (_, i) => (
                    <span key={i} />
                  ))}
                </span>
              </button>
            ))}
          </div>

          <div className="pilha">
            <div style={{ display: "flex", justifyContent: "space-between", gap: 12, fontSize: 13 }}>
              <h3 className="subtitulo">Vencem dia {dois(dia)}</h3>
              <span className="muted num">{formatarMoeda(subtotal)}</span>
            </div>
            <table className="linhas">
              <tbody>
                {itens.map((i) => {
                  const chave = `${i.tipo}-${i.id}`;
                  return (
                    <tr key={chave}>
                      <th scope="row">
                        <label>
                          <input
                            type="checkbox"
                            checked={i.status === "pago"}
                            disabled={salvando === chave}
                            onChange={() => alternar(i)}
                          />
                          <span className={i.status === "pago" ? "pago" : undefined}>
                            {i.descricao}
                            {i.status === "atrasado" && (
                              <span className="pilula pilula-p pilula-perigo" style={{ marginLeft: 8 }}>
                                atrasada
                              </span>
                            )}
                          </span>
                        </label>
                      </th>
                      <td className="num">{formatarMoeda(i.valor)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </>
      )}
    </Card>
  );
}
