import { RotateCw } from "lucide-react";

/** `reserva`: altura aproximada do card pronto, ocupada enquanto carrega (evita o layout pular, CLS). */
export function Card({ children, grande = false, cresce = false, className = "", reserva, style, ...resto }) {
  const classes = ["card", grande && "card-grande", cresce && "card-cresce", className].filter(Boolean).join(" ");
  return (
    <section className={classes} style={reserva ? { ...style, "--reserva": `${reserva}px` } : style} {...resto}>
      {children}
    </section>
  );
}

export function IconeCirculo({ icone: Icone, grande = false, tom = "" }) {
  return (
    <div className={`icone-circulo${grande ? " grande" : ""}${tom ? ` ${tom}` : ""}`}>
      <Icone size={grande ? 26 : 24} strokeWidth={1.8} aria-hidden="true" />
    </div>
  );
}

export function Skeleton({ largura = "100%", altura = 14, raio }) {
  return <div className="skeleton" style={{ width: largura, height: altura, borderRadius: raio }} aria-hidden="true" />;
}

/** Corpo padrão enquanto o card carrega ou quando falha; cada card falha sozinho. */
export function EstadoCard({ carregando, erro, recarregar, linhas = 4 }) {
  if (erro) {
    return (
      <div className="pilha" role="alert">
        <p className="mensagem-erro">Não deu para carregar: {erro}</p>
        <button type="button" className="btn btn-p" onClick={recarregar}>
          <RotateCw size={14} aria-hidden="true" /> Tentar de novo
        </button>
      </div>
    );
  }
  if (carregando) {
    return (
      <div className="pilha" aria-busy="true" aria-label="Carregando">
        <Skeleton largura="40%" altura={36} />
        {Array.from({ length: linhas }, (_, i) => (
          <Skeleton key={i} largura={`${90 - i * 12}%`} />
        ))}
      </div>
    );
  }
  return null;
}
