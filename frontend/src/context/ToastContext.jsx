import { createContext, useCallback, useContext, useState } from "react";

const ToastContext = createContext(() => {});

/** Avisos curtos no rodapé, anunciados para leitores de tela. */
export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  const avisar = useCallback((texto, { tipo = "ok", acao, duracao = 3500 } = {}) => {
    const id = Math.random().toString(36).slice(2);
    setToasts((t) => [...t.slice(-2), { id, texto, tipo, acao }]);
    if (tipo === "ok" && navigator.vibrate) navigator.vibrate(12);
    if (duracao) setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), duracao);
  }, []);

  return (
    <ToastContext.Provider value={avisar}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {toasts.map((t) => (
          <div key={t.id} className={`toast${t.tipo === "erro" ? " erro" : ""}`}>
            <span>{t.texto}</span>
            {t.acao && (
              <button type="button" onClick={t.acao.fazer}>
                {t.acao.rotulo}
              </button>
            )}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  return useContext(ToastContext);
}
