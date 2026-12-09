import { useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatarMoeda, formatarMoedaCompacta, nomeMes, nomeMesCurto } from "../lib/format";

function DicaEvolucao({ active, payload }) {
  if (!active || !payload?.length) return null;
  const ponto = payload[0].payload;
  return (
    <div className="dica-grafico">
      <strong>
        {nomeMes(ponto.mes)} de {ponto.ano}
      </strong>
      <span>
        <i className="amostra amostra-receita" /> Receitas <b>{formatarMoeda(ponto.receitas)}</b>
      </span>
      <span>
        <i className="amostra amostra-despesa" /> Despesas <b>{formatarMoeda(ponto.despesas)}</b>
      </span>
      <span className="dica-grafico-saldo">
        Saldo <b>{formatarMoeda(ponto.saldo)}</b>
      </span>
    </div>
  );
}

/** Colunas agrupadas de receitas e despesas por mês, com tabela equivalente. */
export function EvolutionChart({ serie }) {
  const [comoTabela, setComoTabela] = useState(false);
  const dados = serie.map((item) => ({
    ...item,
    rotulo: nomeMesCurto(item.mes),
    receitas: Number(item.total_receitas),
    despesas: Number(item.total_despesas),
    saldo: Number(item.saldo),
  }));
  const ultimo = dados.length - 1;

  return (
    <>
      <div className="grafico-legenda">
        <span>
          <i className="amostra amostra-receita" /> Receitas
        </span>
        <span>
          <i className="amostra amostra-despesa" /> Despesas
        </span>
        <button type="button" className="link-discreto" onClick={() => setComoTabela((valor) => !valor)}>
          {comoTabela ? "Ver gráfico" : "Ver tabela"}
        </button>
      </div>

      {comoTabela ? (
        <table className="tabela-simples">
          <caption className="sr-only">Receitas, despesas e saldo por mês</caption>
          <thead>
            <tr>
              <th scope="col">Mês</th>
              <th scope="col">Receitas</th>
              <th scope="col">Despesas</th>
              <th scope="col">Saldo</th>
            </tr>
          </thead>
          <tbody>
            {dados.map((item) => (
              <tr key={`${item.ano}-${item.mes}`}>
                <th scope="row">
                  {nomeMes(item.mes)} de {item.ano}
                </th>
                <td>{formatarMoeda(item.receitas)}</td>
                <td>{formatarMoeda(item.despesas)}</td>
                <td>{formatarMoeda(item.saldo)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <div className="grafico-area" role="img" aria-label="Gráfico de colunas com receitas e despesas por mês">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={dados} barGap={2} barCategoryGap="28%" margin={{ top: 8, right: 4, bottom: 0, left: 0 }}>
              <CartesianGrid vertical={false} stroke="var(--grade)" />
              <XAxis
                dataKey="rotulo"
                axisLine={{ stroke: "var(--eixo)" }}
                tickLine={false}
                tick={({ x, y, payload, index }) => (
                  <text
                    x={x}
                    y={y + 14}
                    textAnchor="middle"
                    className={index === ultimo ? "eixo-texto eixo-texto-atual" : "eixo-texto"}
                  >
                    {payload.value}
                  </text>
                )}
              />
              <YAxis
                width={72}
                axisLine={false}
                tickLine={false}
                tickFormatter={formatarMoedaCompacta}
                tick={{ className: "eixo-texto" }}
              />
              <Tooltip
                content={<DicaEvolucao />}
                cursor={{ fill: "var(--cursor-grafico)", radius: 8 }}
                isAnimationActive={false}
              />
              <Bar dataKey="receitas" name="Receitas" fill="var(--serie-receita)" radius={[4, 4, 0, 0]} maxBarSize={22} />
              <Bar dataKey="despesas" name="Despesas" fill="var(--serie-despesa)" radius={[4, 4, 0, 0]} maxBarSize={22} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </>
  );
}
