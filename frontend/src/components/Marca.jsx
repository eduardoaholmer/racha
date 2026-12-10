/** Símbolo (círculo rachado lima/coral) + palavra "racha". */
export function Marca({ comPalavra = true, tamanho = 34 }) {
  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: 10 }}>
      <img src="/logo.svg" alt={comPalavra ? "" : "Racha"} width={tamanho} height={tamanho} className="marca-simbolo" />
      {comPalavra && (
        <span className="marca-palavra">
          racha<span>.</span>
        </span>
      )}
    </span>
  );
}
