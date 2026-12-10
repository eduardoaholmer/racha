import {
  ArrowLeftRight,
  Bell,
  CreditCard,
  Database,
  FileText,
  FileUp,
  House,
  LayoutGrid,
  LogOut,
  MessageCircleQuestion,
  ShieldCheck,
  Moon,
  Sun,
  Tag,
  TrendingUp,
  Workflow,
} from "lucide-react";
import { NavLink } from "react-router-dom";
import { useSair } from "../lib/useSair";
import { useAuth } from "../context/AuthContext";
import { useMes } from "../context/MesContext";
import { useTema } from "../context/TemaContext";
import { Marca } from "./Marca";
import { Avatar, Segmentado } from "./ui/Controles";

const GRUPOS = [
  {
    titulo: "Menu",
    itens: [
      { para: "/", rotulo: "Visão geral", icone: LayoutGrid, exato: true },
      { para: "/pergunte", rotulo: "Pergunte", icone: MessageCircleQuestion },
      { para: "/transacoes", rotulo: "Transações", icone: ArrowLeftRight },
      { para: "/importar", rotulo: "Importar extrato", icone: FileUp },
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
      { para: "/automacoes", rotulo: "Automações", icone: Workflow },
      { para: "/avisos", rotulo: "Avisos e agenda", icone: Bell },
      { para: "/conta", rotulo: "Conta e privacidade", icone: ShieldCheck },
    ],
  },
];

export function Sidebar() {
  const { usuario, eu, parceiro } = useAuth();
  const sair = useSair();
  const { mes } = useMes();
  const { tema, escolher } = useTema();

  return (
    <aside className="sidebar">
      <div className="marca">
        <Marca />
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
          <Avatar nome={usuario?.nome} cor={eu?.cor ?? "#c5f05a"} />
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
          <button type="button" className="btn btn-icone btn-fantasma" aria-label="Sair" onClick={sair}>
            <LogOut size={18} aria-hidden="true" />
          </button>
        </div>
      </div>
    </aside>
  );
}
