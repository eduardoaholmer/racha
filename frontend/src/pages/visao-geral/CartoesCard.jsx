import { ChevronLeft, ChevronRight, CreditCard } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { obterResumoCartoes } from "../../api/cartoes";
import { CartaoVisual } from "../../components/CartaoVisual";
import { FaturaModal } from "../../components/FaturaModal";
import { Card, EstadoCard, IconeCirculo } from "../../components/ui/Card";
import { Valor } from "../../components/ui/Valor";
import { useMes } from "../../context/MesContext";
import { formatarMoeda, mesAbreviado, mesParaTexto } from "../../lib/formato";
import { useDados } from "../../lib/useDados";

/** As três próximas faturas do cartão com a linha tracejada da tendência. */
function ProximasFaturas({ faturas, selecionada, aoSelecionar, mes }) {
  const valores = faturas.map((f) => Number(f.valor));
  const maior = Math.max(...valores, 1);
  // y de 6 (maior) a 30 (zero), num viewBox de 300 x 36.
  const pontos = valores.map((v, i) => [50 + i * 100, 30 - (v / maior) * 24]);
  return (
    <div className="pilha" style={{ gap: 10, marginTop: "auto" }}>
      <span className="rotulo-caps">Próximas faturas</span>
      <div className="faturas-prox">
        <div className="faturas-prox-grade">
          {faturas.map((f, i) => (
            <button
              key={f.competencia}
              type="button"
              className="fatura-mes"
              aria-pressed={i === selecionada}
              onClick={() => aoSelecionar(i)}
            >
              <span className="fatura-mes-nome">
                {mesAbreviado(f.competencia, mes)}
                {i === selecionada && f.status !== "paga" && (
                  <span className="pilula pilula-p pilula-accent">{f.status === "aberta" ? "Aberta" : "Fechada"}</span>
                )}
                {f.status === "paga" && <span className="pilula pilula-p pilula-positiva">Paga</span>}
              </span>
              <span className="fatura-mes-valor">{formatarMoeda(f.valor)}</span>
            </button>
          ))}
        </div>
        <svg viewBox="0 0 300 36" preserveAspectRatio="none" aria-hidden="true">
          <polyline
            points={pontos.map((p) => p.join(",")).join(" ")}
            fill="none"
            stroke="var(--tracejado)"
            strokeWidth="1.5"
            strokeDasharray="4 4"
            vectorEffect="non-scaling-stroke"
          />
        </svg>
      </div>
    </div>
  );
}

export function CartoesCard() {
  const { mes } = useMes();
  const { dados, erro, carregando, recarregar } = useDados(() => obterResumoCartoes(mes), [mes]);
  const [indice, setIndice] = useState(0);
  const [faturaSel, setFaturaSel] = useState(0);
  const [aberta, setAberta] = useState(false);
  const cartoes = dados?.cartoes ?? [];
  const atual = cartoes[Math.min(indice, cartoes.length - 1)];
  const { mes: nomeMes } = mesParaTexto(mes);

  function mover(delta) {
    setIndice((i) => (i + delta + cartoes.length) % cartoes.length);
    setFaturaSel(0);
  }

  return (
    <Card reserva={540}>
      <div className="card-cab">
        <div className="card-cab-texto">
          <h2 className="card-titulo">Cartões</h2>
          {dados && (
            <div className="pilha">
              <span className="rotulo">Fatura de {nomeMes.toLowerCase()}</span>
              <Valor valor={dados.total_mes} />
            </div>
          )}
        </div>
        <IconeCirculo icone={CreditCard} />
      </div>

      <EstadoCard carregando={carregando} erro={erro} recarregar={recarregar} />

      {dados && cartoes.length === 0 && (
        <p className="rotulo" style={{ lineHeight: 1.5 }}>
          Nenhum cartão cadastrado. <Link to={`/cartoes?mes=${mes}`}>Cadastrar cartão</Link>
        </p>
      )}

      {atual && (
        <>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12 }}>
            <button type="button" className="btn btn-p" style={{ minHeight: 44 }} onClick={() => setAberta(true)}>
              Ver fatura
            </button>
            {cartoes.length > 1 && (
              <div style={{ display: "flex", gap: 6 }}>
                <button type="button" className="btn btn-icone btn-redondo" aria-label="Cartão anterior" onClick={() => mover(-1)}>
                  <ChevronLeft size={16} aria-hidden="true" />
                </button>
                <button type="button" className="btn btn-icone btn-redondo" aria-label="Próximo cartão" onClick={() => mover(1)}>
                  <ChevronRight size={16} aria-hidden="true" />
                </button>
              </div>
            )}
          </div>

          <div className="cartoes-trilho" aria-live="polite">
            {[...cartoes.slice(indice), ...cartoes.slice(0, indice)].map((c) => (
              <CartaoVisual key={c.id} cartao={c} />
            ))}
          </div>

          <ProximasFaturas faturas={atual.proximas} selecionada={faturaSel} aoSelecionar={setFaturaSel} mes={mes} />
          {aberta && <FaturaModal cartao={atual} fatura={atual.proximas[faturaSel]} aoFechar={() => setAberta(false)} />}
        </>
      )}
    </Card>
  );
}
