import { Bell, ChevronDown, ChevronLeft, ChevronRight, Plus } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { obterAlertas } from "../api/painel";
import { useFila } from "../context/FilaContext";
import { useMes } from "../context/MesContext";
import { formatarData, formatarMoeda, mesParaTexto } from "../lib/formato";
import { useDados } from "../lib/useDados";
import { AdicionarModal, ABAS_ADICIONAR } from "./AdicionarModal";

function useFecharFora(aberto, fechar) {
  const ref = useRef(null);
  useEffect(() => {
    if (!aberto) return undefined;
    function aoClicar(e) {
      if (!ref.current?.contains(e.target)) fechar();
    }
    function aoTeclar(e) {
      if (e.key === "Escape") fechar();
    }
    document.addEventListener("mousedown", aoClicar);
    document.addEventListener("keydown", aoTeclar);
    return () => {
      document.removeEventListener("mousedown", aoClicar);
      document.removeEventListener("keydown", aoTeclar);
    };
  }, [aberto, fechar]);
  return ref;
}

export function CabecalhoMes() {
  const { mes, irPara, anterior, proximo } = useMes();
  const { mes: nomeMes, ano } = mesParaTexto(mes);
  const alertas = useDados(obterAlertas, []);
  const [menu, setMenu] = useState(null); // "mes" | "alertas" | "adicionar"
  const [modal, setModal] = useState(null);
  const fechar = () => setMenu(null);
  const refMes = useFecharFora(menu === "mes", fechar);
  const refAlertas = useFecharFora(menu === "alertas", fechar);
  const refAdicionar = useFecharFora(menu === "adicionar", fechar);
  const qtdAlertas = alertas.dados?.length ?? 0;
  const { pendentes } = useFila();

  return (
    <header className="cabecalho">
      <div className="cabecalho-mes">
        <button type="button" className="btn btn-icone" aria-label="Mês anterior" onClick={anterior}>
          <ChevronLeft size={18} aria-hidden="true" />
        </button>
        <button type="button" className="btn btn-icone" aria-label="Próximo mês" onClick={proximo}>
          <ChevronRight size={18} aria-hidden="true" />
        </button>
        <h1>
          {nomeMes} <span>{ano}</span>
        </h1>
        <div className="ancora" ref={refMes}>
          <button
            type="button"
            className="btn btn-icone btn-fantasma"
            aria-label="Escolher mês"
            aria-expanded={menu === "mes"}
            onClick={() => setMenu(menu === "mes" ? null : "mes")}
          >
            <ChevronDown size={18} aria-hidden="true" />
          </button>
          {menu === "mes" && (
            <div className="menu" style={{ left: 0, right: "auto", padding: 12 }}>
              <label className="campo">
                Ir para o mês
                <input
                  type="month"
                  value={mes}
                  onChange={(e) => {
                    if (e.target.value) {
                      irPara(e.target.value);
                      fechar();
                    }
                  }}
                />
              </label>
            </div>
          )}
        </div>
      </div>

      <div className="cabecalho-acoes">
        {pendentes > 0 && (
          <span className="pendente" title="Lançamentos feitos sem conexão, aguardando envio">
            {pendentes} {pendentes === 1 ? "pendente" : "pendentes"}
          </span>
        )}
        <div className="ancora" ref={refAlertas}>
          <button
            type="button"
            className="btn btn-icone sino"
            aria-label={qtdAlertas ? `Contas vencendo, ${qtdAlertas}` : "Contas vencendo"}
            aria-expanded={menu === "alertas"}
            onClick={() => setMenu(menu === "alertas" ? null : "alertas")}
          >
            <Bell size={19} aria-hidden="true" />
            {qtdAlertas > 0 && (
              <span className="sino-badge" aria-hidden="true">
                {qtdAlertas}
              </span>
            )}
          </button>
          {menu === "alertas" && (
            <div className="menu">
              <span className="rotulo-caps" style={{ padding: "8px 10px 4px" }}>
                Vencem nos próximos dias
              </span>
              {qtdAlertas === 0 ? (
                <p className="menu-vazio">Nada vencendo. Tudo em dia.</p>
              ) : (
                alertas.dados.map((a) => (
                  <div key={`${a.tipo}-${a.id}-${a.vencimento}`} className="menu-linha">
                    <span>
                      {a.descricao}
                      <span className="linha-sub" style={{ display: "block" }}>
                        {a.status === "atrasado" ? "Atrasada · " : "Vence "}
                        {formatarData(a.vencimento)}
                      </span>
                    </span>
                    <strong className="num">{formatarMoeda(a.valor)}</strong>
                  </div>
                ))
              )}
            </div>
          )}
        </div>

        <div className="ancora btn-dividido so-desktop" ref={refAdicionar}>
          <button type="button" className="btn btn-primario" onClick={() => setModal("despesa")}>
            <Plus size={16} strokeWidth={2.4} aria-hidden="true" /> Adicionar
          </button>
          <button
            type="button"
            className="btn btn-primario"
            aria-label="Mais opções para adicionar"
            aria-expanded={menu === "adicionar"}
            onClick={() => setMenu(menu === "adicionar" ? null : "adicionar")}
          >
            <ChevronDown size={16} strokeWidth={2.4} aria-hidden="true" />
          </button>
          {menu === "adicionar" && (
            <div className="menu">
              {ABAS_ADICIONAR.map((aba) => (
                <button
                  key={aba.valor}
                  type="button"
                  className="menu-item"
                  onClick={() => {
                    setModal(aba.valor);
                    fechar();
                  }}
                >
                  <aba.icone size={16} aria-hidden="true" /> {aba.titulo}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {modal && <AdicionarModal abaInicial={modal} aoFechar={() => setModal(null)} />}
    </header>
  );
}
