import { ArrowDownRight, ArrowUpRight, ChartColumn, PiggyBank, Plus, ReceiptText, TrendingDown, TrendingUp } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  obterEvolucao,
  obterGastosPorCategoria,
  obterResumo,
  obterUltimasMovimentacoes,
} from "../api/dashboard";
import { EvolutionChart } from "../components/EvolutionChart";
import { CategoryIcon } from "../components/ui/CategoryIcon";
import { EmptyState } from "../components/ui/EmptyState";
import { MonthPicker } from "../components/ui/MonthPicker";
import { Valor } from "../components/ui/Valor";
import { useAuth } from "../context/auth";
import {
  formatarDiaPorExtenso,
  formatarMoeda,
  formatarPercentual,
  mesAtual,
  nomeMes,
  nomePeriodo,
  separarPeriodo,
  variacao,
} from "../lib/format";

function Variacao({ atual, anterior, subirEhBom, mesAnterior }) {
  const delta = variacao(atual, anterior);
  if (delta === null) return <span className="variacao neutra">Sem base em {mesAnterior}</span>;
  const subiu = delta >= 0;
  const bom = subiu === subirEhBom;
  const Icone = subiu ? ArrowUpRight : ArrowDownRight;
  return (
    <span className={`variacao ${bom ? "boa" : "ruim"}`}>
      <Icone size={15} aria-hidden="true" />
      {subiu ? "+" : "−"}
      {formatarPercentual(Math.abs(delta))}
      <span className="variacao-referencia"> vs. {mesAnterior}</span>
    </span>
  );
}

function PainelSkeleton() {
  return (
    <div aria-busy="true">
      <div className="indicadores">
        {[0, 1, 2].map((i) => (
          <div key={i} className="skeleton" style={{ height: 168, borderRadius: 20 }} />
        ))}
      </div>
      <div className="grade-painel">
        <div className="skeleton" style={{ height: 360, borderRadius: 20 }} />
        <div className="skeleton" style={{ height: 360, borderRadius: 20 }} />
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const { usuario } = useAuth();
  const [periodo, setPeriodo] = useState(mesAtual());
  const [dados, setDados] = useState(null);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState(null);

  useEffect(() => {
    const controle = new AbortController();
    const { signal } = controle;
    const { ano, mes } = separarPeriodo(periodo);

    async function carregar() {
      setCarregando(true);
      setErro(null);
      try {
        const [resumo, gastos, ultimas, evolucao] = await Promise.all([
          obterResumo(ano, mes, signal),
          obterGastosPorCategoria(ano, mes, signal),
          obterUltimasMovimentacoes(ano, mes, 6, signal),
          obterEvolucao(ano, mes, 6, signal),
        ]);
        if (!signal.aborted) setDados({ resumo, gastos, ultimas, evolucao });
      } catch (erro) {
        if (!signal.aborted) setErro(erro.message);
      } finally {
        if (!signal.aborted) setCarregando(false);
      }
    }

    carregar();
    return () => controle.abort();
  }, [periodo]);

  const primeiroNome = usuario?.nome?.split(" ")[0] ?? "";
  const { resumo, gastos = [], ultimas = [], evolucao = [] } = dados ?? {};
  const anterior = evolucao.at(-2);
  const nomeAnterior = anterior ? nomeMes(anterior.mes) : "";
  const receitas = Number(resumo?.total_receitas ?? 0);
  const despesas = Number(resumo?.total_despesas ?? 0);
  const saldo = Number(resumo?.saldo ?? 0);
  const taxaPoupanca = receitas > 0 ? saldo / receitas : null;
  const totalGastos = gastos.reduce((soma, item) => soma + Number(item.total), 0);
  const maiorGasto = gastos.length ? Number(gastos[0].total) : 0;
  const semMovimento = !carregando && dados && ultimas.length === 0;

  return (
    <div className="pagina">
      <header className="cabecalho">
        <div>
          <p className="sobretitulo">Olá, {primeiroNome}</p>
          <h1>Resumo de {nomePeriodo(periodo)}</h1>
        </div>
        <MonthPicker valor={periodo} aoMudar={setPeriodo} />
      </header>

      {erro && (
        <p className="alerta" role="alert">
          {erro}
        </p>
      )}

      {carregando && !dados ? (
        <PainelSkeleton />
      ) : (
        dados && (
          <div className={carregando ? "atualizando" : undefined}>
            <section className="indicadores" aria-label="Indicadores do mês">
              <article className="indicador indicador-saldo entrar" style={{ "--ordem": 0 }}>
                <div className="indicador-topo">
                  <span>Saldo do mês</span>
                  <PiggyBank size={20} aria-hidden="true" />
                </div>
                <strong className="indicador-valor-destaque">{formatarMoeda(saldo)}</strong>
                <p className="indicador-rodape">
                  {taxaPoupanca === null
                    ? "Nenhuma receita registrada no mês."
                    : taxaPoupanca >= 0
                      ? `Você guardou ${formatarPercentual(taxaPoupanca)} do que recebeu.`
                      : `As despesas passaram a renda em ${formatarMoeda(-saldo)}.`}
                </p>
              </article>
              <article className="indicador entrar" style={{ "--ordem": 1 }}>
                <div className="indicador-topo">
                  <span>Receitas</span>
                  <span className="indicador-icone receita">
                    <TrendingUp size={18} aria-hidden="true" />
                  </span>
                </div>
                <strong className="indicador-valor">{formatarMoeda(receitas)}</strong>
                {anterior && (
                  <Variacao atual={receitas} anterior={anterior.total_receitas} subirEhBom mesAnterior={nomeAnterior} />
                )}
              </article>
              <article className="indicador entrar" style={{ "--ordem": 2 }}>
                <div className="indicador-topo">
                  <span>Despesas</span>
                  <span className="indicador-icone despesa">
                    <TrendingDown size={18} aria-hidden="true" />
                  </span>
                </div>
                <strong className="indicador-valor">{formatarMoeda(despesas)}</strong>
                {anterior && (
                  <Variacao
                    atual={despesas}
                    anterior={anterior.total_despesas}
                    subirEhBom={false}
                    mesAnterior={nomeAnterior}
                  />
                )}
              </article>
            </section>

            <div className="grade-painel">
              <section className="cartao entrar" style={{ "--ordem": 3 }} aria-labelledby="titulo-evolucao">
                <header className="cartao-cabecalho">
                  <div>
                    <h2 id="titulo-evolucao">Evolução dos últimos 6 meses</h2>
                    <p>Receitas e despesas até {nomePeriodo(periodo)}</p>
                  </div>
                </header>
                {evolucao.some((item) => Number(item.total_receitas) || Number(item.total_despesas)) ? (
                  <EvolutionChart serie={evolucao} />
                ) : (
                  <EmptyState icone={ChartColumn} titulo="Sem lançamentos nos últimos meses">
                    O gráfico compara receitas e despesas assim que houver movimentações.
                  </EmptyState>
                )}
              </section>

              <section className="cartao entrar" style={{ "--ordem": 4 }} aria-labelledby="titulo-gastos">
                <header className="cartao-cabecalho">
                  <div>
                    <h2 id="titulo-gastos">Para onde foi o dinheiro</h2>
                    <p>{gastos.length ? `${formatarMoeda(totalGastos)} em despesas` : "Despesas por categoria"}</p>
                  </div>
                </header>
                {gastos.length === 0 ? (
                  <EmptyState icone={ReceiptText} titulo="Nenhuma despesa neste mês">
                    Os gastos aparecem aqui agrupados por categoria.
                  </EmptyState>
                ) : (
                  <ol className="ranking">
                    {gastos.map((item) => {
                      const total = Number(item.total);
                      return (
                        <li key={item.categoria}>
                          <CategoryIcon nome={item.categoria} tipo="DESPESA" tamanho={16} />
                          <div className="ranking-info">
                            <div className="ranking-linha">
                              <span>{item.categoria}</span>
                              <strong>{formatarMoeda(total)}</strong>
                            </div>
                            <div className="ranking-barra" aria-hidden="true">
                              <span style={{ width: `${(total / maiorGasto) * 100}%` }} />
                            </div>
                          </div>
                          <span className="ranking-percentual">{formatarPercentual(total / totalGastos)}</span>
                        </li>
                      );
                    })}
                  </ol>
                )}
              </section>
            </div>

            <section className="cartao entrar" style={{ "--ordem": 5 }} aria-labelledby="titulo-ultimas">
              <header className="cartao-cabecalho">
                <div>
                  <h2 id="titulo-ultimas">Últimas movimentações</h2>
                  <p>Os lançamentos mais recentes de {nomeMes(separarPeriodo(periodo).mes)}</p>
                </div>
                <Link to="/transacoes" className="link-discreto">
                  Ver todas
                </Link>
              </header>
              {semMovimento ? (
                <EmptyState
                  icone={ReceiptText}
                  titulo="Nada registrado neste mês"
                  acao={
                    <Link to="/transacoes" className="botao primario">
                      <Plus size={18} /> Registrar uma transação
                    </Link>
                  }
                >
                  Registre receitas e despesas para ver o saldo e os gráficos.
                </EmptyState>
              ) : (
                <ul className="lista-movimentos">
                  {ultimas.map((transacao) => (
                    <li key={transacao.id}>
                      <CategoryIcon nome={transacao.categoria.nome} tipo={transacao.tipo} />
                      <div className="movimento-info">
                        <strong>{transacao.descricao}</strong>
                        <span>
                          {transacao.categoria.nome} · {formatarDiaPorExtenso(transacao.data)}
                        </span>
                      </div>
                      <Valor valor={transacao.valor} tipo={transacao.tipo} />
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        )
      )}
    </div>
  );
}
