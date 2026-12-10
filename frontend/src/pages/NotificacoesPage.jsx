import { Bell, BellOff, CalendarPlus, Copy, History } from "lucide-react";
import { useEffect, useState } from "react";
import {
  cancelarAparelho,
  estadoCalendario,
  gerarLinkCalendario,
  historicoNotificacoes,
  inscreverAparelho,
  obterConfigNotificacoes,
  obterPreferencias,
  revogarLinkCalendario,
  salvarPreferencias,
  testarNotificacao,
} from "../api/notificacoes";
import { Card, EstadoCard, IconeCirculo } from "../components/ui/Card";
import { BotaoExcluir, CabecalhoPagina } from "../components/ui/Controles";
import { useToast } from "../context/ToastContext";
import { useDados } from "../lib/useDados";

/** A chave pública VAPID chega em base64url; o PushManager quer bytes. */
export function base64UrlParaBytes(texto) {
  const padding = "=".repeat((4 - (texto.length % 4)) % 4);
  const bruto = atob((texto + padding).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(bruto, (c) => c.charCodeAt(0));
}

const suportaPush = () => "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
const ehIos = () => /iPhone|iPad/.test(navigator.userAgent);
const instalado = () => window.matchMedia?.("(display-mode: standalone)").matches;

function Aparelho() {
  const avisar = useToast();
  const config = useDados(obterConfigNotificacoes, []);
  const [permissao, setPermissao] = useState(() => (suportaPush() ? Notification.permission : "sem-suporte"));
  const [inscrito, setInscrito] = useState(false);
  const [ocupado, setOcupado] = useState(false);

  useEffect(() => {
    if (!suportaPush()) return;
    navigator.serviceWorker.ready.then((r) => r.pushManager.getSubscription()).then((s) => setInscrito(Boolean(s)));
  }, []);

  async function ativar() {
    setOcupado(true);
    try {
      const resposta = await Notification.requestPermission(); // só aqui, num clique: nunca ao abrir o app
      setPermissao(resposta);
      if (resposta !== "granted") return;
      const registro = await navigator.serviceWorker.ready;
      const inscricao = await registro.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: base64UrlParaBytes(config.dados.chave_publica),
      });
      const { aparelho } = await inscreverAparelho(inscricao.toJSON());
      setInscrito(true);
      config.recarregar();
      avisar(`Avisos ativados neste aparelho (${aparelho})`);
    } catch (e) {
      avisar(e.message || "Não foi possível ativar", { tipo: "erro" });
    } finally {
      setOcupado(false);
    }
  }

  async function desativar() {
    setOcupado(true);
    try {
      const registro = await navigator.serviceWorker.ready;
      const inscricao = await registro.pushManager.getSubscription();
      if (inscricao) {
        await cancelarAparelho(inscricao.endpoint);
        await inscricao.unsubscribe();
      }
      setInscrito(false);
      config.recarregar();
      avisar("Avisos desativados neste aparelho");
    } finally {
      setOcupado(false);
    }
  }

  async function testar() {
    const { resultado } = await testarNotificacao();
    avisar(resultado.enviado ? "Notificação de teste enviada" : "Não chegou a nenhum aparelho", { tipo: resultado.enviado ? "ok" : "erro" });
  }

  let explicacao = null;
  if (!suportaPush()) {
    explicacao = ehIos() && !instalado()
      ? "No iPhone, os avisos só funcionam com o Racha instalado: toque em Compartilhar → Adicionar à Tela de Início e abra por lá."
      : "Este navegador não suporta notificações push.";
  } else if (config.dados && !config.dados.push_ativo) {
    explicacao = "O servidor ainda não tem as chaves de notificação configuradas (VAPID).";
  } else if (permissao === "denied") {
    explicacao = "As notificações foram bloqueadas para este site. Libere nas configurações do navegador (ícone de cadeado ao lado do endereço).";
  }

  return (
    <Card>
      <div className="card-cab">
        <div className="card-cab-texto">
          <h2 className="card-titulo">Avisos neste aparelho</h2>
          <span className="rotulo">Conta vencendo, fatura fechando e acerto do mês, no horário que você escolher.</span>
        </div>
        <IconeCirculo icone={inscrito ? Bell : BellOff} />
      </div>
      <EstadoCard {...config} linhas={1} />
      {explicacao && <p className="pilula pilula-aviso" style={{ lineHeight: 1.4, borderRadius: 12 }}>{explicacao}</p>}
      {config.dados && !explicacao && (
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
          {inscrito ? (
            <>
              <span className="pilula pilula-positiva">Ativo aqui</span>
              <button type="button" className="btn btn-p" onClick={testar} disabled={ocupado}>Enviar teste</button>
              <button type="button" className="btn btn-p btn-fantasma" onClick={desativar} disabled={ocupado}>Desativar</button>
            </>
          ) : (
            <button type="button" className="btn btn-primario" onClick={ativar} disabled={ocupado}>
              <Bell size={16} aria-hidden="true" /> Ativar neste aparelho
            </button>
          )}
          <span className="linha-sub">{config.dados.aparelhos} {config.dados.aparelhos === 1 ? "aparelho" : "aparelhos"} com avisos</span>
        </div>
      )}
    </Card>
  );
}

function PreferenciasCard() {
  const avisar = useToast();
  const [f, setF] = useState(null);
  useEffect(() => {
    obterPreferencias().then(setF).catch(() => setF(null));
  }, []);
  if (!f) return null;
  const mudar = (c) => (e) => setF({ ...f, [c]: e.target.type === "checkbox" ? e.target.checked : Number(e.target.value) });

  async function salvar(e) {
    e.preventDefault();
    try {
      setF(await salvarPreferencias(f));
      avisar("Preferências salvas");
    } catch (err) {
      avisar(err.message, { tipo: "erro" });
    }
  }

  return (
    <Card>
      <h2 className="card-titulo">O que avisar</h2>
      <form className="pilha" style={{ gap: 12 }} onSubmit={salvar}>
        <label className="campo campo-check"><input type="checkbox" checked={f.contas} onChange={mudar("contas")} /> Contas a vencer</label>
        <label className="campo campo-check"><input type="checkbox" checked={f.faturas} onChange={mudar("faturas")} /> Fatura fechando e vencendo</label>
        <label className="campo campo-check"><input type="checkbox" checked={f.acerto} onChange={mudar("acerto")} /> Acerto da casa pendente</label>
        <div className="form-grade">
          <label className="campo">
            Avisar com antecedência de
            <select value={f.dias_antes} onChange={mudar("dias_antes")}>
              {[0, 1, 2, 3, 5, 7].map((d) => (
                <option key={d} value={d}>{d === 0 ? "só no dia" : `${d} ${d === 1 ? "dia" : "dias"}`}</option>
              ))}
            </select>
          </label>
          <label className="campo">
            Horário
            <select value={f.hora} onChange={mudar("hora")}>
              {Array.from({ length: 24 }, (_, h) => (
                <option key={h} value={h}>{String(h).padStart(2, "0")}:00</option>
              ))}
            </select>
          </label>
        </div>
        <div className="form-acoes">
          <button type="submit" className="btn btn-primario">Salvar</button>
        </div>
      </form>
    </Card>
  );
}

function Calendario() {
  const avisar = useToast();
  const estado = useDados(estadoCalendario, []);
  const [link, setLink] = useState(null);

  async function gerar() {
    setLink(await gerarLinkCalendario());
    estado.recarregar();
  }

  async function copiar() {
    try {
      await navigator.clipboard.writeText(link.url);
      avisar("Link copiado");
    } catch {
      avisar("Copie o link manualmente", { tipo: "erro" });
    }
  }

  return (
    <Card>
      <div className="card-cab">
        <div className="card-cab-texto">
          <h2 className="card-titulo">Vencimentos na sua agenda</h2>
          <span className="rotulo" style={{ lineHeight: 1.5 }}>
            Um link privado que o Google Agenda, o Calendário do iPhone e o Outlook assinam. Contas e faturas dos próximos 3
            meses aparecem como eventos e se atualizam sozinhas.
          </span>
        </div>
        <IconeCirculo icone={CalendarPlus} />
      </div>
      {link ? (
        <div className="pilha" style={{ gap: 10 }}>
          <span className="pilula pilula-aviso" style={{ borderRadius: 12, lineHeight: 1.4 }}>
            Guarde este link agora: por segurança ele não aparece de novo. Quem tiver o link vê seus vencimentos.
          </span>
          <code style={{ fontSize: 12, padding: "10px 12px", background: "var(--soft)", borderRadius: 10, wordBreak: "break-all" }}>{link.url}</code>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <button type="button" className="btn btn-p" onClick={copiar}><Copy size={14} aria-hidden="true" /> Copiar</button>
            <a className="btn btn-p" href={link.webcal}>Abrir no app de agenda</a>
          </div>
          <ul className="linha-sub" style={{ margin: 0, paddingLeft: 18, lineHeight: 1.6 }}>
            <li><strong>Google Agenda (computador):</strong> Outras agendas → + → Do URL → colar.</li>
            <li><strong>iPhone:</strong> toque em "Abrir no app de agenda" ou Ajustes → Calendário → Contas → Adicionar calendário assinado.</li>
            <li><strong>Outlook:</strong> Adicionar calendário → Assinar da Web → colar.</li>
          </ul>
        </div>
      ) : (
        <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
          <button type="button" className="btn btn-primario" onClick={gerar}>
            {estado.dados?.ativo ? "Gerar novo link (o antigo para de funcionar)" : "Criar link da agenda"}
          </button>
          {estado.dados?.ativo && (
            <BotaoExcluir
              rotulo="Revogar link"
              aoConfirmar={async () => {
                await revogarLinkCalendario();
                estado.recarregar();
                avisar("Link revogado: a agenda deixa de receber atualizações");
              }}
            />
          )}
        </div>
      )}
    </Card>
  );
}

function Historico() {
  const lista = useDados(historicoNotificacoes, []);
  const rotulos = { enviado: "Enviado", falhou: "Falhou", cancelado: "Cancelado (já resolvido)", sem_destino: "Sem aparelho" };
  return (
    <Card>
      <div className="card-cab">
        <h2 className="card-titulo">Últimos avisos</h2>
        <IconeCirculo icone={History} />
      </div>
      <EstadoCard {...lista} linhas={2} />
      {lista.dados && (lista.dados.length === 0 ? (
        <p className="vazio">Nenhum aviso ainda.</p>
      ) : (
        <ul className="lista-itens">
          {lista.dados.map((l, i) => (
            <li key={i}>
              <strong>{l.titulo}</strong>
              <span className="linha-sub">
                {rotulos[l.status] ?? l.status} · {new Date(l.enviado_em ?? l.agendado_para).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" })}
              </span>
            </li>
          ))}
        </ul>
      ))}
    </Card>
  );
}

export function NotificacoesPage() {
  return (
    <>
      <CabecalhoPagina titulo="Avisos e agenda" subtitulo="O Racha avisa antes de vencer, sem você precisar abrir o app." />
      <div className="grade-2" style={{ alignItems: "start" }}>
        <Aparelho />
        <PreferenciasCard />
        <Calendario />
        <Historico />
      </div>
    </>
  );
}
