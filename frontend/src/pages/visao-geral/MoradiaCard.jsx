import { Check, House, TriangleAlert } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { obterMoradia } from "../../api/painel";
import { Card, EstadoCard, IconeCirculo } from "../../components/ui/Card";
import { Segmentado } from "../../components/ui/Controles";
import { IconeCategoria } from "../../components/ui/Icone";
import { Valor } from "../../components/ui/Valor";
import { useAuth } from "../../context/AuthContext";
import { useMes } from "../../context/MesContext";
import { formatarMoeda, formatarPct } from "../../lib/formato";
import { useDados } from "../../lib/useDados";

const ESCALA_MAX = 60;
const FAIXAS = {
  boa: { cor: "var(--positivo)", texto: "var(--positivo-texto)", icone: Check },
  atencao: { cor: "var(--aviso)", texto: "var(--alerta-texto)", icone: TriangleAlert },
  alta: { cor: "var(--perigo)", texto: "var(--perigo-texto)", icone: TriangleAlert },
};

export function MoradiaCard() {
  const { mes } = useMes();
  const { parceiro } = useAuth();
  const [base, setBase] = useState("pessoal");
  const { dados, erro, carregando, recarregar } = useDados(() => obterMoradia(mes, base), [mes, base]);
  const faixa = FAIXAS[dados?.faixa ?? "boa"];
  const preenchido = dados ? Math.min(Number(dados.pct) / ESCALA_MAX, 1) * 100 : 0;
  const posRef = dados ? (Number(dados.referencia) / ESCALA_MAX) * 100 : 50;

  return (
    <Card cresce reserva={420}>
      <div className="card-cab">
        <div className="card-cab-texto">
          <div className="pilha" style={{ gap: 4 }}>
            <h2 className="card-titulo">Moradia</h2>
            <span className="rotulo">{base === "casal" ? "Quanto a casa gasta pra morar" : "Quanto você gasta pra morar"}</span>
          </div>
          {dados && (
            <>
              <Valor valor={dados.valor} />
              <span style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 6, fontSize: 13 }}>
                <faixa.icone size={15} strokeWidth={2.6} color={faixa.texto} aria-hidden="true" />
                <span style={{ fontWeight: 600, color: faixa.texto }}>
                  {Number(dados.renda) === 0 ? "sem renda no mês" : `${formatarPct(dados.pct)} do salário`}
                </span>
                <span className="muted">· referência: até {formatarPct(dados.referencia)}</span>
              </span>
            </>
          )}
        </div>
        <IconeCirculo icone={House} />
      </div>

      {parceiro && (
        <Segmentado
          rotulo="Base de cálculo"
          valor={base}
          aoMudar={setBase}
          opcoes={[
            { valor: "pessoal", rotulo: "Só meu salário" },
            { valor: "casal", rotulo: "Salário do casal" },
          ]}
        />
      )}

      <EstadoCard carregando={carregando} erro={erro} recarregar={recarregar} linhas={3} />

      {dados && (
        <>
          <div className="pilha">
            <div
              className="barra-ref"
              role="img"
              aria-label={`Moradia usa ${formatarPct(dados.pct)} do salário; a referência é de até ${formatarPct(dados.referencia)}`}
            >
              <div className="preenchido" style={{ width: `${preenchido}%`, background: faixa.cor }} />
              <div className="linha-ref" style={{ left: `${posRef}%` }} />
              <span className="rotulo-ref" style={{ left: `${posRef}%` }}>
                {formatarPct(dados.referencia)}
              </span>
            </div>
            <div className="escala">
              <span>0%</span>
              <span>{ESCALA_MAX}% do salário</span>
            </div>
          </div>

          <div className="pilha" style={{ gap: 12 }}>
            <h3 className="subtitulo">O que entra na conta</h3>
            {dados.itens.length === 0 ? (
              <p className="rotulo" style={{ lineHeight: 1.5 }}>
                Nada marcado como moradia. Em <Link to={`/categorias?mes=${mes}`}>Categorias</Link>, escolha "Moradia" no
                papel de aluguel, condomínio, luz…
              </p>
            ) : (
              <div className="grade-itens">
                {dados.itens.map((i, n) => (
                  <div key={`${i.descricao}-${n}`} className="item-icone">
                    <span className="icone-quadrado">
                      <IconeCategoria nome={i.icone ?? "home"} />
                    </span>
                    <span className="item-icone-texto">
                      <span>{i.descricao}</span>
                      <span className="num">{formatarMoeda(i.valor)}</span>
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      )}
    </Card>
  );
}
