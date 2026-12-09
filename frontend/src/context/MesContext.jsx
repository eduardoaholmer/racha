import { createContext, useContext } from "react";
import { useSearchParams } from "react-router-dom";
import { mesAtual, somarMeses } from "../lib/formato";

const MesContext = createContext(null);
const FORMATO = /^\d{4}-(0[1-9]|1[0-2])$/;

/** O mês selecionado vive na URL (?mes=2026-12): sobrevive ao recarregar e pode ser compartilhado. */
export function MesProvider({ children }) {
  const [params, setParams] = useSearchParams();
  const daUrl = params.get("mes");
  const mes = daUrl && FORMATO.test(daUrl) ? daUrl : mesAtual();

  function irPara(novo) {
    const proximo = new URLSearchParams(params);
    proximo.set("mes", novo);
    setParams(proximo);
  }

  const valor = {
    mes,
    irPara,
    anterior: () => irPara(somarMeses(mes, -1)),
    proximo: () => irPara(somarMeses(mes, 1)),
  };
  return <MesContext.Provider value={valor}>{children}</MesContext.Provider>;
}

export function useMes() {
  return useContext(MesContext);
}
