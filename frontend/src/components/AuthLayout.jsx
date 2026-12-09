import { ChartColumn, ShieldCheck, Tags } from "lucide-react";
import { Logo } from "./ui/Logo";

const DESTAQUES = [
  { icone: ChartColumn, texto: "Saldo do mês e evolução dos últimos seis meses" },
  { icone: Tags, texto: "Categorias próprias para receitas e despesas" },
  { icone: ShieldCheck, texto: "Cada conta enxerga apenas os próprios lançamentos" },
];

const COLUNAS = [
  [62, 48],
  [74, 44],
  [58, 52],
  [70, 46],
  [66, 57],
  [80, 50],
];

function PreviaDecorativa() {
  return (
    <div className="previa" aria-hidden="true">
      <div className="previa-cartao">
        <span className="previa-rotulo">Saldo do mês</span>
        <strong className="previa-valor">R$ 3.181,25</strong>
        <span className="previa-delta">44% da renda guardada</span>
        <div className="previa-colunas">
          {COLUNAS.map(([receita, despesa], indice) => (
            <span key={indice} className="previa-par">
              <i style={{ height: `${receita}%` }} />
              <i style={{ height: `${despesa}%` }} />
            </span>
          ))}
        </div>
      </div>
      <div className="previa-chip previa-chip-1">
        <span className="ponto ponto-receita" /> Salário <b>+ R$ 6.200,00</b>
      </div>
      <div className="previa-chip previa-chip-2">
        <span className="ponto ponto-despesa" /> Supermercado <b>− R$ 655,25</b>
      </div>
    </div>
  );
}

export function AuthLayout({ titulo, subtitulo, children }) {
  return (
    <div className="auth">
      <section className="auth-vitrine">
        <Logo />
        <div className="auth-vitrine-texto">
          <h1>
            Seu dinheiro, <em>mês a mês</em>, sem planilha.
          </h1>
          <ul>
            {DESTAQUES.map(({ icone: Icone, texto }) => (
              <li key={texto}>
                <Icone size={18} />
                {texto}
              </li>
            ))}
          </ul>
        </div>
        <PreviaDecorativa />
      </section>

      <main className="auth-formulario">
        <div className="auth-cartao">
          <div className="auth-logo-movel">
            <Logo />
          </div>
          <h2>{titulo}</h2>
          {subtitulo && <p className="auth-subtitulo">{subtitulo}</p>}
          {children}
        </div>
      </main>
    </div>
  );
}
