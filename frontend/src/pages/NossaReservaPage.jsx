import { PiggyBank } from "lucide-react";
import { Link } from "react-router-dom";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { obterReserva } from "../api/painel";
import { Card, EstadoCard, IconeCirculo } from "../components/ui/Card";
import { CabecalhoPagina } from "../components/ui/Controles";
import { Valor } from "../components/ui/Valor";
import { useAuth } from "../context/AuthContext";
import { formatarMoeda, formatarPct, mesAbreviado } from "../lib/formato";
import { useDados } from "../lib/useDados";

export function NossaReservaPage() {
  const { lar } = useAuth();
  const { dados, erro, carregando, recarregar } = useDados(obterReserva, []);
  const progresso = dados?.pct_meta ? Math.min(Number(dados.pct_meta), 100) : 0;
  const serie = (dados?.serie ?? []).map((p) => ({ mes: mesAbreviado(p.competencia), acumulado: Number(p.acumulado) }));

  return (
    <>
      <CabecalhoPagina
        titulo="Nossa reserva"
        subtitulo="Soma do que foi guardado (contas pagas em categorias de reserva) menos o que foi resgatado."
      />
      <EstadoCard carregando={carregando} erro={erro} recarregar={recarregar} />
      {dados && (
        <>
          <div className="grade-2">
            <Card grande>
              <div className="card-cab">
                <div className="card-cab-texto">
                  <h2 className="card-titulo">Guardado até agora</h2>
                  <Valor valor={dados.total} tamanho="g" />
                </div>
                <IconeCirculo icone={PiggyBank} grande />
              </div>
              <div className="legenda-grid">
                <div className="legenda-item">
                  <span className="legenda-rotulo">
                    <span className="bolinha" style={{ background: "var(--accent-forte)" }} /> Da casa
                  </span>
                  <span className="legenda-valor num">{formatarMoeda(dados.casa)}</span>
                </div>
                <div className="legenda-item">
                  <span className="legenda-rotulo">
                    <span className="bolinha" style={{ background: "var(--accent)" }} /> Sua pessoal
                  </span>
                  <span className="legenda-valor num">{formatarMoeda(dados.pessoal)}</span>
                </div>
              </div>
            </Card>
            <Card>
              <h2 className="card-titulo">Meta</h2>
              {dados.meta ? (
                <>
                  <div className="pilha">
                    <Valor valor={dados.meta} />
                    <span className="rotulo">{formatarPct(dados.pct_meta)} alcançado</span>
                  </div>
                  <div className="barra-ref" style={{ marginTop: 0 }} role="img" aria-label={`${formatarPct(dados.pct_meta)} da meta`}>
                    <div className="preenchido" style={{ width: `${progresso}%`, background: "var(--positivo)" }} />
                  </div>
                  <span className="rotulo">
                    Faltam {formatarMoeda(Math.max(Number(dados.meta) - Number(dados.total), 0))}
                  </span>
                </>
              ) : (
                <p className="rotulo" style={{ lineHeight: 1.5 }}>
                  {lar ? (
                    <>
                      Defina uma meta em <Link to="/casa">Nossa casa</Link>.
                    </>
                  ) : (
                    "A meta é da casa. Convide quem mora com você em Nossa casa para definir uma."
                  )}
                </p>
              )}
            </Card>
          </div>
          <Card>
            <h2 className="card-titulo">Evolução</h2>
            {serie.length === 0 ? (
              <p className="vazio">
                Nada guardado ainda. Marque uma categoria como "Reserva" em <Link to="/categorias">Categorias</Link> e
                pague um lançamento nela.
              </p>
            ) : (
              <div style={{ width: "100%", height: 260 }}>
                <ResponsiveContainer>
                  <AreaChart data={serie} margin={{ top: 8, right: 8, left: 8, bottom: 0 }}>
                    <CartesianGrid stroke="var(--divider)" vertical={false} />
                    <XAxis dataKey="mes" tick={{ fill: "var(--muted)", fontSize: 12 }} axisLine={false} tickLine={false} />
                    <YAxis tickFormatter={(v) => formatarMoeda(v).replace(",00", "")} tick={{ fill: "var(--muted)", fontSize: 12 }} axisLine={false} tickLine={false} width={96} />
                    <Tooltip formatter={(v) => [formatarMoeda(v), "Acumulado"]} contentStyle={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 10 }} />
                    <Area type="monotone" dataKey="acumulado" stroke="var(--accent)" fill="var(--accent-soft)" strokeWidth={2} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            )}
          </Card>
        </>
      )}
    </>
  );
}
