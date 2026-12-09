import { X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { textoSobre } from "../../lib/cores";

export function Segmentado({ opcoes, valor, aoMudar, rotulo, redondo = false }) {
  return (
    <div role="group" aria-label={rotulo} className={`segmentado${redondo ? " segmentado-redondo" : ""}`}>
      {opcoes.map((o) => (
        <button
          key={o.valor}
          type="button"
          aria-pressed={valor === o.valor}
          aria-label={o.rotuloAcessivel}
          onClick={() => aoMudar(o.valor)}
        >
          {o.rotulo}
        </button>
      ))}
    </div>
  );
}

export function Modal({ titulo, aoFechar, children }) {
  const ref = useRef(null);

  useEffect(() => {
    const anterior = document.activeElement;
    ref.current?.querySelector("input, select, button:not([data-fechar])")?.focus();
    function aoTeclar(e) {
      if (e.key === "Escape") aoFechar();
    }
    ref.current?.addEventListener("keydown", aoTeclar);
    const atual = ref.current;
    return () => {
      atual?.removeEventListener("keydown", aoTeclar);
      anterior?.focus?.();
    };
  }, [aoFechar]);

  return (
    <div className="modal-fundo" onMouseDown={(e) => e.target === e.currentTarget && aoFechar()}>
      <div className="modal" role="dialog" aria-modal="true" aria-labelledby="modal-titulo" ref={ref}>
        <div className="modal-cab">
          <h2 id="modal-titulo">{titulo}</h2>
          <button type="button" className="btn btn-icone btn-fantasma" aria-label="Fechar" data-fechar onClick={aoFechar}>
            <X size={18} aria-hidden="true" />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

/** Excluir em dois cliques: o primeiro pede confirmação no próprio botão. */
export function BotaoExcluir({ aoConfirmar, rotulo = "Excluir" }) {
  const [confirmando, setConfirmando] = useState(false);
  const [erro, setErro] = useState(null);
  async function clicar() {
    if (!confirmando) {
      setConfirmando(true);
      setTimeout(() => setConfirmando(false), 4000);
      return;
    }
    try {
      await aoConfirmar();
    } catch (e) {
      setErro(e.message);
      setConfirmando(false);
    }
  }
  return (
    <>
      <button type="button" className="btn btn-p btn-fantasma btn-perigo" onClick={clicar}>
        {confirmando ? "Confirmar?" : rotulo}
      </button>
      {erro && (
        <span role="alert" className="linha-sub" style={{ color: "var(--perigo-texto)" }}>
          {erro}
        </span>
      )}
    </>
  );
}

export function CabecalhoPagina({ titulo, subtitulo, children }) {
  return (
    <div style={{ display: "flex", flexWrap: "wrap", alignItems: "flex-end", justifyContent: "space-between", gap: 16 }}>
      <div>
        <h2 className="titulo-pagina">{titulo}</h2>
        {subtitulo && <p className="subtitulo-pagina">{subtitulo}</p>}
      </div>
      {children && <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>{children}</div>}
    </div>
  );
}

export function Avatar({ nome, cor, pequeno = false }) {
  return (
    <span className={`avatar${pequeno ? " avatar-p" : ""}`} style={{ background: cor, color: textoSobre(cor) }} aria-hidden="true">
      {(nome ?? "?").charAt(0).toUpperCase()}
    </span>
  );
}
