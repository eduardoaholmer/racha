import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { listarCartoes } from "../api/cartoes";
import { listarCategorias } from "../api/categorias";
import { criarTransacao } from "../api/transacoes";
import { enfileirar, listarFila, sincronizarFila } from "../lib/fila";
import { avisarAlteracao } from "../lib/useDados";
import { useToast } from "./ToastContext";

const FilaContext = createContext(null);

/**
 * Lançamentos feitos sem rede vão para a fila e são enviados quando a conexão volta.
 * `lancar(corpo)` devolve "enviado" ou "fila".
 */
export function FilaProvider({ children }) {
  const avisar = useToast();
  const [pendentes, setPendentes] = useState(0);
  const sincronizando = useRef(false);

  const contar = useCallback(async () => {
    try {
      setPendentes((await listarFila()).length);
    } catch {
      setPendentes(0);
    }
  }, []);

  const sincronizar = useCallback(async () => {
    if (sincronizando.current || !navigator.onLine) return;
    sincronizando.current = true;
    try {
      const { enviados } = await sincronizarFila(criarTransacao);
      if (enviados > 0) {
        avisar(enviados === 1 ? "1 lançamento offline enviado" : `${enviados} lançamentos offline enviados`);
        avisarAlteracao();
      }
    } catch {
      /* IndexedDB indisponível */
    } finally {
      sincronizando.current = false;
      contar();
    }
  }, [avisar, contar]);

  useEffect(() => {
    // Aquece o cache do service worker com o que o lançamento offline precisa (categorias e cartões).
    if (navigator.onLine) Promise.allSettled([listarCategorias(), listarCartoes()]);
    sincronizar();
    const aoVoltar = () => document.visibilityState === "visible" && sincronizar();
    window.addEventListener("online", sincronizar);
    document.addEventListener("visibilitychange", aoVoltar);
    return () => {
      window.removeEventListener("online", sincronizar);
      document.removeEventListener("visibilitychange", aoVoltar);
    };
  }, [sincronizar]);

  const lancar = useCallback(
    async (dados) => {
      const corpo = { ...dados, client_id: dados.client_id ?? crypto.randomUUID() };
      const paraFila = async () => {
        await enfileirar({ client_id: corpo.client_id, corpo });
        await contar();
        avisar("Sem conexão: salvo no aparelho, envio quando a rede voltar");
        return "fila";
      };
      if (!navigator.onLine) return paraFila();
      try {
        await criarTransacao(corpo);
        avisarAlteracao();
        return "enviado";
      } catch (e) {
        if (e.rede) return paraFila();
        throw e;
      }
    },
    [avisar, contar],
  );

  return <FilaContext.Provider value={{ pendentes, lancar, sincronizar }}>{children}</FilaContext.Provider>;
}

export function useFila() {
  return useContext(FilaContext);
}
