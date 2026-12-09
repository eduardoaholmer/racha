import { useCallback, useEffect, useState } from "react";

const EVENTO = "dados-alterados";

/** Avisa todos os cards que algo mudou (nova transação, conta paga…) para recarregarem. */
export function avisarAlteracao() {
  window.dispatchEvent(new Event(EVENTO));
}

/**
 * Busca dados com estados de carregamento e erro. Recarrega quando `deps` mudam
 * e sempre que alguém chama `avisarAlteracao()`.
 */
export function useDados(buscar, deps) {
  const [estado, setEstado] = useState({ dados: null, erro: null, carregando: true });
  const [versao, setVersao] = useState(0);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  const executar = useCallback(buscar, deps);

  useEffect(() => {
    let ativo = true;
    setEstado((e) => ({ ...e, carregando: true, erro: null }));
    executar()
      .then((dados) => ativo && setEstado({ dados, erro: null, carregando: false }))
      .catch((erro) => ativo && setEstado({ dados: null, erro: erro.message, carregando: false }));
    return () => {
      ativo = false;
    };
  }, [executar, versao]);

  useEffect(() => {
    const recarregar = () => setVersao((v) => v + 1);
    window.addEventListener(EVENTO, recarregar);
    return () => window.removeEventListener(EVENTO, recarregar);
  }, []);

  return { ...estado, recarregar: () => setVersao((v) => v + 1) };
}
