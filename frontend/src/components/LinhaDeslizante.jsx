import { Check } from "lucide-react";
import { useRef, useState } from "react";

const LIMIAR = 84;

/**
 * Arrastar para a direita confirma a ação (ex.: marcar conta como paga).
 * É um atalho de toque: a mesma ação continua disponível no checkbox, para teclado e leitor de tela.
 */
export function LinhaDeslizante({ aoConfirmar, rotulo = "Pago", desativado = false, children }) {
  const inicio = useRef(null);
  const [deslocamento, setDeslocamento] = useState(0);

  function aoPressionar(e) {
    if (desativado || e.pointerType === "mouse") return;
    inicio.current = { x: e.clientX, y: e.clientY, travado: null };
  }

  function aoMover(e) {
    const i = inicio.current;
    if (!i) return;
    const dx = e.clientX - i.x;
    const dy = e.clientY - i.y;
    if (i.travado === null && (Math.abs(dx) > 8 || Math.abs(dy) > 8)) i.travado = Math.abs(dx) > Math.abs(dy) ? "x" : "y";
    if (i.travado === "x") setDeslocamento(Math.max(0, Math.min(dx, 140)));
  }

  function aoSoltar() {
    if (!inicio.current) return;
    if (deslocamento >= LIMIAR) aoConfirmar();
    inicio.current = null;
    setDeslocamento(0);
  }

  return (
    <div className="deslizante" onPointerDown={aoPressionar} onPointerMove={aoMover} onPointerUp={aoSoltar} onPointerCancel={aoSoltar}>
      {deslocamento > 0 && (
        <div className="deslizante-fundo" aria-hidden="true" style={{ opacity: Math.min(deslocamento / LIMIAR, 1) }}>
          <Check size={16} strokeWidth={3} /> {rotulo}
        </div>
      )}
      <div className={`deslizante-frente${inicio.current ? " arrastando" : ""}`} style={{ transform: `translateX(${deslocamento}px)` }}>
        {children}
      </div>
    </div>
  );
}
