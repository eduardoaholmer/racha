import { useState } from "react";
import { Bar, BarChart, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { obterGastosPorCategoria, obterResumo } from "../api/painel";
import { excluirTransacao, listarTransacoes } from "../api/transacoes";
import { FormLancamento } from "../components/AdicionarModal";
import { Card, EstadoCard } from "../components/ui/Card";
import { BotaoExcluir, CabecalhoPagina, Modal, Segmentado } from "../components/ui/Controles";
import { useMembro } from "../context/AuthContext";
import { useMes } from "../context/MesContext";
import { formatarData, formatarMoeda, mesParaTexto } from "../lib/formato";
import { avisarAlteracao, useDados } from "../lib/useDados";

const CORES = ["#4f46e5", "#fb923c", "#0f766e", "#db2777", "#65a30d", "#7c3aed", "#0891b2", "#ca8a04"];
const STATUS = { pago: null, aberto: ["Em aberto", "pilula-neutra"], atrasado: ["Atrasada", "pilula-perigo"] };
const tooltip = { background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 10 };

function modoDe(t) {
  if (t.tipo === "RECEITA") return "receita";
  return t.cartao_id ? "cartao" : "despesa";
}

function Graficos({ mes }) {
  const resumo = useDados(() => obterResumo(mes), [mes]);
  const gastos = useDados(() => obterGastosPorCategoria(mes), [mes]);
  const barras = resumo.dados
    ? [
        { nome: "Receitas", valor: Number(resumo.dados.total_receitas), cor: "var(--positivo)" },
        { nome: "Despesas", valor: Number(resumo.dados.total_despesas), cor: "var(--accent)" },
      ]
    : [];
  const fatias = (gastos.dados ?? []).map((g) => ({ nome: g.categoria, valor: Number(g.total) }));

  return (
    <div className="grade-2">
      <Card reserva={300}>
        <h2 className="card-titulo">Receitas x despesas</h2>
        <EstadoCard {...resumo} linhas={2} />
        {resumo.dados && (
          <div style={{ height: 220 }}>
            <ResponsiveContainer>
              <BarChart data={barras} margin={{ top: 8, right: 8, left: 8, bottom: 0 }}>
                <XAxis dataKey="nome" tick={{ fill: "var(--muted)", fontSize: 12 }} axisLine={false} tickLine={false} />
                <YAxis hide />
                <Tooltip formatter={(v) => formatarMoeda(v)} contentStyle={tooltip} cursor={{ fill: "var(--soft)" }} />
                <Bar dataKey="valor" radius={[8, 8, 0, 0]}>
                  {barras.map((b) => (
                    <Cell key={b.nome} fill={b.cor} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </Card>
      <Card reserva={300}>
        <h2 className="card-titulo">Gastos por categoria</h2>
        <EstadoCard {...gastos} linhas={2} />
        {gastos.dados &&
          (fatias.length === 0 ? (
            <p className="vazio">Sem despesas neste mês.</p>
          ) : (
            <div style={{ display: "flex", gap: 16, alignItems: "center", flexWrap: "wrap" }}>
              <div style={{ width: 180, height: 180 }}>
                <ResponsiveContainer>
                  <PieChart>
                    <Pie data={fatias} dataKey="valor" nameKey="nome" innerRadius={50} outerRadius={84} paddingAngle={2}>
                      {fatias.map((f, i) => (
                        <Cell key={f.nome} fill={CORES[i % CORES.length]} />
                      ))}
                    </Pie>
                    <Tooltip formatter={(v) => formatarMoeda(v)} contentStyle={tooltip} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <ul className="pilha" style={{ listStyle: "none", padding: 0, margin: 0, flex: "1 1 160px" }}>
                {fatias.slice(0, 6).map((f, i) => (
                  <li key={f.nome} style={{ display: "flex", justifyContent: "space-between", gap: 8, fontSize: 13 }}>
                    <span className="legenda-rotulo" style={{ fontSize: 13 }}>
                      <span className="bolinha" style={{ background: CORES[i % CORES.length] }} />
                      {f.nome}
                    </span>
                    <span className="num">{formatarMoeda(f.valor)}</span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
      </Card>
    </div>
  );
}

export function TransacoesPage() {
  const { mes } = useMes();
  const membro = useMembro();
  const [tipo, setTipo] = useState("");
  const lista = useDados(() => listarTransacoes({ mes, tipo }), [mes, tipo]);
  const [editando, setEditando] = useState(null);
  const { mes: nomeMes, ano } = mesParaTexto(mes);

  return (
    <>
      <CabecalhoPagina titulo="Transações" subtitulo={`Tudo o que entrou e saiu em ${nomeMes.toLowerCase()} de ${ano}.`}>
        <Segmentado
          rotulo="Filtrar por tipo"
          valor={tipo}
          aoMudar={setTipo}
          opcoes={[
            { valor: "", rotulo: "Todas" },
            { valor: "DESPESA", rotulo: "Despesas" },
            { valor: "RECEITA", rotulo: "Receitas" },
          ]}
        />
      </CabecalhoPagina>
      <Graficos mes={mes} />
      <Card>
        <EstadoCard {...lista} />
        {lista.dados &&
          (lista.dados.length === 0 ? (
            <p className="vazio">Nenhuma transação neste mês. Use "Adicionar" no topo.</p>
          ) : (
            <div className="tabela-caixa">
              <table className="tabela">
                <thead>
                  <tr>
                    <th>Data</th>
                    <th>Descrição</th>
                    <th>Categoria</th>
                    <th>Quem</th>
                    <th className="dir">Valor</th>
                    <th className="dir">Ações</th>
                  </tr>
                </thead>
                <tbody>
                  {lista.dados.map((t) => {
                    const quem = membro(t.pago_por ?? t.usuario_id);
                    const status = STATUS[t.status];
                    return (
                      <tr key={t.id}>
                        <td className="num">{formatarData(t.vencimento ?? t.data)}</td>
                        <td>
                          <strong style={{ fontWeight: 600 }}>{t.descricao}</strong>
                          {t.parcela_total && <span className="muted"> {t.parcela_num}/{t.parcela_total}</span>}
                          <div style={{ display: "flex", gap: 6, marginTop: 4, flexWrap: "wrap" }}>
                            {t.da_casa && <span className="pilula pilula-p pilula-neutra">casa</span>}
                            {t.cartao_id && <span className="pilula pilula-p pilula-neutra">cartão</span>}
                            {t.recorrencia_id && <span className="pilula pilula-p pilula-neutra">fixa</span>}
                            {status && <span className={`pilula pilula-p ${status[1]}`}>{status[0]}</span>}
                          </div>
                        </td>
                        <td>{t.categoria.nome}</td>
                        <td>
                          <span className="legenda-rotulo" style={{ fontSize: 14, color: "var(--text)" }}>
                            <span className="bolinha" style={{ background: quem.cor }} />
                            {quem.nome}
                          </span>
                        </td>
                        <td className={`dir num ${t.tipo === "RECEITA" ? "receita" : "despesa"}`}>
                          {t.tipo === "RECEITA" ? "+ " : "− "}
                          {formatarMoeda(t.valor)}
                        </td>
                        <td>
                          <div className="acoes">
                            <button type="button" className="btn btn-p btn-fantasma" onClick={() => setEditando(t)}>
                              Editar
                            </button>
                            <BotaoExcluir
                              rotulo={t.recorrencia_id ? "Pular" : "Excluir"}
                              aoConfirmar={async () => {
                                await excluirTransacao(t.id);
                                avisarAlteracao();
                              }}
                            />
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ))}
      </Card>
      {editando && (
        <Modal titulo="Editar transação" aoFechar={() => setEditando(null)}>
          <FormLancamento
            modo={modoDe(editando)}
            inicial={editando}
            aoSalvar={() => setEditando(null)}
            aoCancelar={() => setEditando(null)}
          />
        </Modal>
      )}
    </>
  );
}
