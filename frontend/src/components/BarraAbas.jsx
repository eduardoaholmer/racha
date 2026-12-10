import {
  ArrowLeftRight,
  Bell,
  CalendarDays,
  CreditCard,
  Database,
  Download,
  FileText,
  FileUp,
  House,
  LayoutGrid,
  LogOut,
  Menu,
  MessageCircleQuestion,
  ShieldCheck,
  Moon,
  Plus,
  Sun,
  Tag,
  TrendingUp,
  Workflow,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, NavLink, useSearchParams } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useMes } from "../context/MesContext";
import { useTema } from "../context/TemaContext";
import { aoMudarInstalacao, instalar, podeInstalar } from "../lib/pwa";
import { LancamentoRapido } from "./LancamentoRapido";
import { Modal } from "./ui/Controles";

export const PAGINAS_EXTRAS = [
  { para: "/pergunte", rotulo: "Pergunte ao Racha", icone: MessageCircleQuestion },
  { para: "/importar", rotulo: "Importar extrato", icone: FileUp },
  { para: "/cartoes", rotulo: "Cartões", icone: CreditCard },
  { para: "/casa", rotulo: "Nossa casa", icone: House },
  { para: "/reserva", rotulo: "Nossa reserva", icone: Database },
  { para: "/renda", rotulo: "Nossa renda", icone: TrendingUp },
  { para: "/categorias", rotulo: "Categorias", icone: Tag },
  { para: "/contas", rotulo: "Contas fixas", icone: FileText },
  { para: "/automacoes", rotulo: "Automações", icone: Workflow },
  { para: "/avisos", rotulo: "Avisos e agenda", icone: Bell },
  { para: "/conta", rotulo: "Conta e privacidade", icone: ShieldCheck },
];

function MenuMais({ aoFechar }) {
  const { mes } = useMes();
  const { tema, escolher } = useTema();
  const { logout } = useAuth();
  const [instalavel, setInstalavel] = useState(podeInstalar());
  useEffect(() => aoMudarInstalacao(setInstalavel), []);

  return (
    <Modal titulo="Mais" aoFechar={aoFechar}>
      <nav className="lista-menu" aria-label="Mais páginas">
        {PAGINAS_EXTRAS.map(({ para, rotulo, icone: Icone }) => (
          <Link key={para} to={{ pathname: para, search: `?mes=${mes}` }} onClick={aoFechar}>
            <Icone size={20} aria-hidden="true" /> {rotulo}
          </Link>
        ))}
        <button type="button" onClick={() => escolher(tema === "escuro" ? "claro" : "escuro")}>
          {tema === "escuro" ? <Sun size={20} aria-hidden="true" /> : <Moon size={20} aria-hidden="true" />}
          {tema === "escuro" ? "Usar tema claro" : "Usar tema escuro"}
        </button>
        {instalavel && (
          <button type="button" onClick={instalar}>
            <Download size={20} aria-hidden="true" /> Instalar o app
          </button>
        )}
        <button type="button" onClick={logout}>
          <LogOut size={20} aria-hidden="true" /> Sair
        </button>
      </nav>
    </Modal>
  );
}

/** Navegação do celular: 4 destinos + botão central de lançar. */
export function BarraAbas() {
  const { mes } = useMes();
  const [params, setParams] = useSearchParams();
  const [aberto, setAberto] = useState(null); // "lancar" | "mais"
  const busca = `?mes=${mes}`;

  // Atalho do ícone instalado ("Lançar despesa") abre direto o lançamento rápido.
  useEffect(() => {
    if (params.get("lancar") === "1") {
      setAberto("lancar");
      const p = new URLSearchParams(params);
      p.delete("lancar");
      setParams(p, { replace: true });
    }
  }, [params, setParams]);

  return (
    <>
      <nav className="abas" aria-label="Navegação principal">
        <NavLink to={{ pathname: "/", search: busca }} end className="aba">
          <LayoutGrid size={22} aria-hidden="true" /> Início
        </NavLink>
        <NavLink to={{ pathname: "/transacoes", search: busca }} className="aba">
          <ArrowLeftRight size={22} aria-hidden="true" /> Extrato
        </NavLink>
        <button type="button" className="fab" aria-label="Lançar despesa ou receita" onClick={() => setAberto("lancar")}>
          <Plus size={28} strokeWidth={2.6} aria-hidden="true" />
        </button>
        <NavLink to={{ pathname: "/contas-do-mes", search: busca }} className="aba">
          <CalendarDays size={22} aria-hidden="true" /> Contas
        </NavLink>
        <button type="button" className="aba aba-mais" aria-label="Mais opções" onClick={() => setAberto("mais")}>
          <Menu size={22} aria-hidden="true" /> Mais
        </button>
      </nav>
      {aberto === "lancar" && <LancamentoRapido aoFechar={() => setAberto(null)} />}
      {aberto === "mais" && <MenuMais aoFechar={() => setAberto(null)} />}
    </>
  );
}
