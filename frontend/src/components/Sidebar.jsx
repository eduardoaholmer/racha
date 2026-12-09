import {
  ArrowLeftRight,
  ChartNoAxesColumn,
  CreditCard,
  Database,
  FileText,
  House,
  LayoutGrid,
  LogOut,
  Moon,
  Sun,
  Tag,
  TrendingUp,
} from "lucide-react";
import { NavLink } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useMes } from "../context/MesContext";
import { useTema } from "../context/TemaContext";
import { Avatar, Segmentado } from "./ui/Controles";

const GRUPOS = [
  {
    titulo: "Menu",
    itens: [
      { para: "/", rotulo: "Visão geral", icone: LayoutGrid, exato: true },
      { para: "/transacoes", rotulo: "Transações", icone: ArrowLeftRight },
      { para: "/cartoes", rotulo: "Cartões", icone: CreditCard },
      { para: "/casa", rotulo: "Nossa casa", icone: House },
      { para: "/reserva", rotulo: "Nossa reserva", icone: Database },
    ],
  },
  {
    titulo: "Ajustes",
    itens: [
      { para: "/renda", rotulo: "Nossa renda", icone: TrendingUp },
      { para: "/categorias", rotulo: "Categorias", icone: Tag },
      { para: "/contas", rotulo: "Contas da casa", icone: FileText },
    ],
  },
];

export function Sidebar() {
  const { usuario, eu, parceiro, logout } = useAuth();
  const { mes } = useMes();
  const { tema, escolher } = useTema();

  return (
    <aside className="sidebar">
      <div className="marca">
        <div className="marca-logo">
          <ChartNoAxesColumn size={20} strokeWidth={2.4} aria-hidden="true" />
        </div>
        <div className="pilha" style={{ gap: 2 }}>
          <span className="marca-nome">Controle Financeiro</span>
          <span className="marca-sub">Finanças a dois</span>
        </div>
      </div>

      <nav aria-label="Principal" className="nav">
        {GRUPOS.map((grupo) => (
          <div key={grupo.titulo} className="nav-grupo">
            <span className="nav-titulo">{grupo.titulo}</span>
            <div className="nav-lista">
              {grupo.itens.map(({ para, rotulo, icone: Icone, exato }) => (
                <NavLink key={para} to={{ pathname: para, search: `?mes=${mes}` }} end={exato} className="nav-item">
                  <Icone size={18} aria-hidden="true" />
                  <span>{rotulo}</span>
                </NavLink>
              ))}
            </div>
          </div>
        ))}
      </nav>

      <div className="sidebar-rodape">
        <div className="tema-linha">
          <span>Tema</span>
          <Segmentado
            redondo
            rotulo="Tema"
            valor={tema}
            aoMudar={escolher}
            opcoes={[
              { valor: "claro", rotulo: <Sun size={15} aria-hidden="true" />, rotuloAcessivel: "Tema claro" },
              { valor: "escuro", rotulo: <Moon size={15} aria-hidden="true" />, rotuloAcessivel: "Tema escuro" },
            ]}
          />
        </div>
        <div className="perfil">
          <Avatar nome={usuario?.nome} cor={eu?.cor ?? "var(--accent)"} />
          <div className="perfil-info">
            <span className="perfil-nome">{usuario?.nome}</span>
            {parceiro ? (
              <span className="perfil-status">
                <span className="ponto" style={{ color: parceiro.cor }} />
                Com {parceiro.nome}
              </span>
            ) : (
              <span className="perfil-status sozinho">
                <span className="ponto" />
                Não compartilhado
              </span>
            )}
          </div>
          <button type="button" className="btn btn-icone btn-fantasma" aria-label="Sair" onClick={logout}>
            <LogOut size={18} aria-hidden="true" />
          </button>
        </div>
      </div>
    </aside>
  );
}
