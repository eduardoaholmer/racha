export function EmptyState({ icone: Icone, titulo, children, acao }) {
  return (
    <div className="vazio">
      {Icone && (
        <span className="vazio-icone" aria-hidden="true">
          <Icone size={22} />
        </span>
      )}
      <strong>{titulo}</strong>
      {children && <p>{children}</p>}
      {acao}
    </div>
  );
}
