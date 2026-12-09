import { CircleAlert, CircleCheck, X } from "lucide-react";
import { useCallback, useRef, useState } from "react";
import { ToastContext } from "./toast-context";

const DURACAO_MS = 4200;

export function Toaster({ children }) {
  const [avisos, setAvisos] = useState([]);
  const proximoId = useRef(0);

  const remover = useCallback((id) => {
    setAvisos((atuais) => atuais.filter((aviso) => aviso.id !== id));
  }, []);

  const toast = useCallback(
    (mensagem, tipo = "sucesso") => {
      const id = ++proximoId.current;
      setAvisos((atuais) => [...atuais.slice(-2), { id, mensagem, tipo }]);
      window.setTimeout(() => remover(id), DURACAO_MS);
    },
    [remover],
  );

  return (
    <ToastContext.Provider value={toast}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {avisos.map((aviso) => (
          <div key={aviso.id} className={`toast toast-${aviso.tipo}`}>
            {aviso.tipo === "erro" ? <CircleAlert size={18} /> : <CircleCheck size={18} />}
            <span>{aviso.mensagem}</span>
            <button type="button" className="botao-icone" onClick={() => remover(aviso.id)} aria-label="Dispensar">
              <X size={14} />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}
