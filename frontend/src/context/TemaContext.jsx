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
  return "escuro"; // identidade do Racha: escuro por padrão
}

export function TemaProvider({ children }) {
  const [tema, setTema] = useState(lerPreferencia);

  useEffect(() => {
    document.documentElement.dataset.theme = tema === "escuro" ? "dark" : "light";
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", tema === "escuro" ? "#0D0F12" : "#F4F3EE");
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
