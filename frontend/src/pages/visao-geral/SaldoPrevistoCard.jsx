import { ArrowDownRight, ArrowUpRight, Wallet } from "lucide-react";
import { Link } from "react-router-dom";
import { obterSaldoPrevisto } from "../../api/painel";
import { Card, EstadoCard, IconeCirculo } from "../../components/ui/Card";
import { Valor } from "../../components/ui/Valor";
import { useAuth } from "../../context/AuthContext";
import { useMes } from "../../context/MesContext";
import { formatarMoeda, formatarPct } from "../../lib/formato";
import { useDados } from "../../lib/useDados";

export function SaldoPrevistoCard() {
  const { mes } = useMes();
  const { lar } = useAuth();
  const { dados, erro, carregando, recarregar } = useDados(() => obterSaldoPrevisto(mes), [mes]);

  const rotuloCasa = lar?.regra_divisao === "PROPORCIONAL_RENDA" ? "Sua parte da casa" : "Metade da casa";
  const linhas = dados && [
    { chave: "casa", rotulo: rotuloCasa, valor: dados.casa, pct: dados.pct_casa, cor: "var(--info)" },
    { chave: "pessoais", rotulo: "Contas pessoais", valor: dados.pessoais, pct: dados.pct_pessoais, cor: "var(--lilas)" },
    { chave: "dia", rotulo: "Dia a dia", valor: dados.dia_a_dia, pct: dados.pct_dia_a_dia, cor: "var(--barra-neutra)" },
  ];
  const sobraNegativa = dados && Number(dados.sobra) < 0;
  const segmentos = dados
    ? [...linhas, { chave: "sobra", valor: dados.sobra, cor: "var(--accent)" }].filter((s) => Number(s.valor) > 0)
    : [];
  const descricaoBarra = linhas
    ? `Do salário: ${linhas.map((l) => `${formatarPct(l.pct)} para ${l.rotulo.toLowerCase()}`).join(", ")} e ${formatarPct(dados.pct_sobra)} de sobra`
    : "";

  return (
    <Card grande reserva={350}>
      <div className="card-cab" style={{ gap: 16 }}>
        <div className="card-cab-texto" style={{ gap: 14 }}>
          <h2 className="card-titulo">Saldo previsto</h2>
          {dados && (
            <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: "12px 24px" }}>
              <Valor valor={dados.sobra} tamanho="g" />
              <div className="pilha" style={{ alignItems: "flex-start" }}>
                {Number(dados.salario) === 0 ? (
                  <span className="pilula pilula-neutra">Sem renda cadastrada</span>
                ) : sobraNegativa ? (
                  <span className="pilula pilula-perigo">
                    <ArrowDownRight size={14} strokeWidth={2.6} aria-hidden="true" />
                    Faltam {formatarMoeda(Math.abs(Number(dados.sobra)))}
                  </span>
                ) : (
                  <span className="pilula pilula-positiva">
                    <ArrowUpRight size={14} strokeWidth={2.6} aria-hidden="true" />
                    {formatarPct(dados.pct_sobra)} do salário livre
                  </span>
                )}
                <span className="rotulo">estimado depois de pagar todas as contas</span>
              </div>
            </div>
          )}
        </div>
        <IconeCirculo icone={Wallet} grande />
      </div>

      <EstadoCard carregando={carregando} erro={erro} recarregar={recarregar} linhas={2} />

      {dados && (
        <>
          <div className="barra-seg" role="img" aria-label={descricaoBarra}>
            {segmentos.length === 0 ? (
              <div style={{ flex: 1, background: "var(--trilho)" }} />
            ) : (
              segmentos.map((s) => <div key={s.chave} style={{ flex: `${Number(s.valor)} 1 0`, background: s.cor }} />)
            )}
          </div>
          <div className="legenda-grid">
            <div className="legenda-item">
              <span className="legenda-rotulo">
                <span className="bolinha bolinha-vazada" />
                Salário
              </span>
              <span className="legenda-valor num">{formatarMoeda(dados.salario)}</span>
              <Link className="legenda-pct" to={`/renda?mes=${mes}`}>
                {Number(dados.salario) === 0 ? "cadastrar renda" : "base do mês"}
              </Link>
            </div>
            {linhas.map((l) => (
              <div key={l.chave} className="legenda-item">
                <span className="legenda-rotulo">
                  <span className="bolinha" style={{ background: l.cor }} />
                  {l.rotulo}
                </span>
                <span className="legenda-valor num">− {formatarMoeda(l.valor)}</span>
                <span className="legenda-pct">{formatarPct(l.pct)}</span>
              </div>
            ))}
            <div className="legenda-item">
              <span className="legenda-rotulo">
                <span className="bolinha" style={{ background: "var(--accent)" }} />
                Sobra
              </span>
              <span
                className="legenda-valor num"
                style={{ fontWeight: 700, color: sobraNegativa ? "var(--perigo-texto)" : "var(--positivo-texto)" }}
              >
                {formatarMoeda(dados.sobra)}
              </span>
              <span className="legenda-pct">{formatarPct(dados.pct_sobra)}</span>
            </div>
          </div>
        </>
      )}
    </Card>
  );
}
