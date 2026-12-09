import { TriangleAlert } from "lucide-react";
import { useState } from "react";
import { Modal } from "./Modal";

export function ConfirmDialog({ aberto, titulo, mensagem, rotuloConfirmar = "Excluir", aoConfirmar, aoFechar }) {
  const [processando, setProcessando] = useState(false);

  async function confirmar() {
    setProcessando(true);
    try {
      await aoConfirmar();
    } finally {
      setProcessando(false);
    }
  }

  return (
    <Modal aberto={aberto} titulo={titulo} aoFechar={processando ? () => {} : aoFechar} largura={420}>
      <div className="confirmacao">
        <span className="confirmacao-icone" aria-hidden="true">
          <TriangleAlert size={20} />
        </span>
        <p>{mensagem}</p>
      </div>
      <div className="modal-acoes">
        <button type="button" className="botao secundario" onClick={aoFechar} disabled={processando}>
          Cancelar
        </button>
        <button type="button" className="botao perigo" onClick={confirmar} disabled={processando}>
          {processando ? "Excluindo…" : rotuloConfirmar}
        </button>
      </div>
    </Modal>
  );
}
