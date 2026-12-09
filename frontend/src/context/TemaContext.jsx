import { createContext, useContext, useEffect, useState } from "react";

const CHAVE = "tema";
const TemaContext = createContext(null);

function lerPreferencia() {
  try {
    const salvo = localStorage.getItem(CHAVE);
    if (salvo === "claro" || salvo === "escuro") return salvo;
  } catch {
    /* armazenamento indisponível: segue o sistema */
  }
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "escuro" : "claro";
}

export function TemaProvider({ children }) {
  const [tema, setTema] = useState(lerPreferencia);

  useEffect(() => {
    document.documentElement.dataset.theme = tema === "escuro" ? "dark" : "light";
  }, [tema]);

  function escolher(novo) {
    setTema(novo);
    try {
      localStorage.setItem(CHAVE, novo);
    } catch {
      /* ignora */
    }
  }

  return <TemaContext.Provider value={{ tema, escolher }}>{children}</TemaContext.Provider>;
}

export function useTema() {
  return useContext(TemaContext);
}
