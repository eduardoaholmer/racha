export function LogoMarca({ tamanho = 32 }) {
  return (
    <svg width={tamanho} height={tamanho} viewBox="0 0 32 32" aria-hidden="true" className="logo-marca">
      <rect width="32" height="32" rx="9" fill="var(--logo-fundo)" />
      <rect x="7.5" y="17" width="4" height="8" rx="2" fill="var(--logo-traco)" opacity="0.55" />
      <rect x="14" y="12" width="4" height="13" rx="2" fill="var(--logo-traco)" opacity="0.8" />
      <rect x="20.5" y="7" width="4" height="18" rx="2" fill="var(--logo-destaque)" />
    </svg>
  );
}

export function Logo() {
  return (
    <span className="logo">
      <LogoMarca />
      <span className="logo-texto">
        Controle <em>Financeiro</em>
      </span>
    </span>
  );
}
