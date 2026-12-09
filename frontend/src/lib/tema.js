import { useCallback, useSyncExternalStore } from "react";

const CHAVE = "tema";
const consultaEscuro = () => window.matchMedia("(prefers-color-scheme: dark)");
const ouvintes = new Set();

function temaSalvo() {
  try {
    const valor = window.localStorage.getItem(CHAVE);
    return valor === "claro" || valor === "escuro" ? valor : null;
  } catch {
    return null;
  }
}

function temaAtual() {
  return temaSalvo() ?? (consultaEscuro().matches ? "escuro" : "claro");
}

function aplicar(tema) {
  document.documentElement.dataset.theme = tema === "escuro" ? "dark" : "light";
}

function inscrever(callback) {
  ouvintes.add(callback);
  const consulta = consultaEscuro();
  const aoMudarSistema = () => {
    if (!temaSalvo()) {
      aplicar(temaAtual());
      callback();
    }
  };
  consulta.addEventListener("change", aoMudarSistema);
  return () => {
    ouvintes.delete(callback);
    consulta.removeEventListener("change", aoMudarSistema);
  };
}

/** Tema claro ou escuro. Segue o sistema até a pessoa escolher um. */
export function useTema() {
  const tema = useSyncExternalStore(inscrever, temaAtual);
  const alternar = useCallback(() => {
    const proximo = temaAtual() === "escuro" ? "claro" : "escuro";
    try {
      window.localStorage.setItem(CHAVE, proximo);
    } catch {
      // Sem armazenamento local, o tema vale até recarregar a página.
    }
    aplicar(proximo);
    ouvintes.forEach((ouvinte) => ouvinte());
  }, []);
  return { tema, alternar };
}
