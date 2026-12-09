import { X } from "lucide-react";
import { useEffect, useId, useRef } from "react";

/** Diálogo modal nativo: foco preso, Esc fecha e o fundo fica inerte. */
export function Modal({ aberto, titulo, descricao, aoFechar, children, largura = 480 }) {
  const ref = useRef(null);
  const idTitulo = useId();
  const idDescricao = useId();

  useEffect(() => {
    const dialogo = ref.current;
    if (!dialogo) return;
    if (aberto && !dialogo.open) dialogo.showModal();
    if (!aberto && dialogo.open) dialogo.close();
  }, [aberto]);

  return (
    <dialog
      ref={ref}
      className="modal"
      style={{ "--modal-largura": `${largura}px` }}
      aria-labelledby={idTitulo}
      aria-describedby={descricao ? idDescricao : undefined}
      onCancel={(evento) => {
        evento.preventDefault();
        aoFechar();
      }}
      onClick={(evento) => {
        if (evento.target === ref.current) aoFechar();
      }}
    >
      {aberto && (
        <div className="modal-corpo">
          <header className="modal-cabecalho">
            <div>
              <h2 id={idTitulo}>{titulo}</h2>
              {descricao && <p id={idDescricao}>{descricao}</p>}
            </div>
            <button type="button" className="botao-icone" onClick={aoFechar} aria-label="Fechar">
              <X size={18} />
            </button>
          </header>
          {children}
        </div>
      )}
    </dialog>
  );
}
