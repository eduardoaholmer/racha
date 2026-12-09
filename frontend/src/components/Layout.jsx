import { ArrowLeftRight, LayoutDashboard, LogOut, Moon, Sun, Tags } from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../context/auth";
import { useTema } from "../lib/tema";
import { Logo } from "./ui/Logo";

const NAVEGACAO = [
  { para: "/", rotulo: "Painel", icone: LayoutDashboard, end: true },
  { para: "/transacoes", rotulo: "Transações", icone: ArrowLeftRight },
  { para: "/categorias", rotulo: "Categorias", icone: Tags },
];

function BotaoTema({ comRotulo = false }) {
  const { tema, alternar } = useTema();
  const escuro = tema === "escuro";
  const rotulo = escuro ? "Usar tema claro" : "Usar tema escuro";
  return (
    <button type="button" className="botao-tema" onClick={alternar} aria-label={rotulo} title={rotulo}>
      {escuro ? <Sun size={18} /> : <Moon size={18} />}
      {comRotulo && <span>{escuro ? "Tema claro" : "Tema escuro"}</span>}
    </button>
  );
}

export function Layout() {
  const { usuario, logout } = useAuth();
  const inicial = usuario?.nome?.trim().charAt(0).toUpperCase() ?? "?";

  return (
    <div className="app">
      <a className="pular-conteudo" href="#conteudo">
        Pular para o conteúdo
      </a>

      <aside className="barra-lateral">
        <Logo />
        <nav className="navegacao" aria-label="Principal">
          {NAVEGACAO.map(({ para, rotulo, icone: Icone, end }) => (
            <NavLink key={para} to={para} end={end}>
              <Icone size={19} />
              <span>{rotulo}</span>
            </NavLink>
          ))}
        </nav>
        <div className="barra-lateral-rodape">
          <BotaoTema comRotulo />
          <div className="perfil">
            <span className="avatar" aria-hidden="true">
              {inicial}
            </span>
            <span className="perfil-dados">
              <strong>{usuario?.nome}</strong>
              <small>{usuario?.email}</small>
            </span>
            <button type="button" className="botao-icone" onClick={logout} aria-label="Sair" title="Sair">
              <LogOut size={18} />
            </button>
          </div>
        </div>
      </aside>

      <header className="topo-movel">
        <Logo />
        <div className="topo-movel-acoes">
          <BotaoTema />
          <button type="button" className="botao-icone" onClick={logout} aria-label="Sair" title="Sair">
            <LogOut size={18} />
          </button>
        </div>
      </header>

      <main className="conteudo" id="conteudo">
        <Outlet />
      </main>

      <nav className="abas-movel" aria-label="Principal">
        {NAVEGACAO.map(({ para, rotulo, icone: Icone, end }) => (
          <NavLink key={para} to={para} end={end}>
            <Icone size={20} />
            <span>{rotulo}</span>
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
