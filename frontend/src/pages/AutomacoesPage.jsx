import { CalendarCheck, Lightbulb, Plus, Target, Trash2, Workflow } from "lucide-react";
import { useEffect, useState } from "react";
import {
  aceitarSugestao,
  apagarOrcamento,
  apagarRegra,
  aplicarRegra,
  criarOrcamento,
  criarRegra,
  dispensarSugestao,
  editarRegra,
  fecharMes,
  historicoAutomacoes,
  listarOrcamentos,
  listarRegras,
  listarSugestoes,
  verFechamento,
} from "../api/automacoes";
import { listarCategorias } from "../api/categorias";
import { Card, EstadoCard, IconeCirculo } from "../components/ui/Card";
import { BotaoExcluir, CabecalhoPagina, Modal, Segmentado } from "../components/ui/Controles";
import { useAuth } from "../context/AuthContext";
import { useMes } from "../context/MesContext";
import { useToast } from "../context/ToastContext";
import { formatarMoeda, formatarPct, mesParaTexto } from "../lib/formato";
import { avisarAlteracao, useDados } from "../lib/useDados";

const CAMPOS = {
  descricao: { rotulo: "Descrição", operadores: ["contem", "comeca_com", "igual"] },
  estabelecimento: { rotulo: "Estabelecimento", operadores: ["igual", "contem"] },
  valor: { rotulo: "Valor", operadores: ["maior_que", "menor_que", "entre"] },
  tipo: { rotulo: "Tipo", operadores: ["igual"] },
};
const OPERADORES = { contem: "contém", comeca_com: "começa com", igual: "é igual a", maior_que: "maior que", menor_que: "menor que", entre: "entre" };
const ACOES = { definir_categoria: "Categoria", marcar_casa: "Marcar como da casa", definir_pago_por: "Quem paga", renomear: "Renomear para", ignorar: "Ignorar na importação" };

function useCategorias() {
  const [categorias, setCategorias] = useState([]);
  useEffect(() => {
    listarCategorias().then(setCategorias).catch(() => setCategorias([]));
  }, []);
  return categorias;
}

export function descreverRegra(regra, categorias, membros = []) {
  const se = regra.condicoes
    .map((c) => `${CAMPOS[c.campo]?.rotulo.toLowerCase() ?? c.campo} ${OPERADORES[c.operador] ?? c.operador} ${Array.isArray(c.valor) ? c.valor.join(" e ") : `“${c.valor}”`}`)
    .join(" e ");
  const entao = regra.acoes
    .map((a) => {
      if (a.tipo === "definir_categoria") return `categoria ${categorias.find((c) => c.id === a.valor)?.nome ?? "?"}`;
      if (a.tipo === "definir_pago_por") return `pago por ${membros.find((m) => m.usuario_id === a.valor)?.nome ?? "?"}`;
      if (a.tipo === "renomear") return `renomear para “${a.valor}”`;
      return ACOES[a.tipo]?.toLowerCase() ?? a.tipo;
    })
    .join(", ");
  return `Se ${se} → ${entao}`;
}

function FormRegra({ inicial, categorias, aoFechar }) {
  const { lar } = useAuth();
  const avisar = useToast();
  const [nome, setNome] = useState(inicial?.nome ?? "");
  const [prioridade, setPrioridade] = useState(inicial?.prioridade ?? 0);
  const [condicoes, setCondicoes] = useState(inicial?.condicoes ?? [{ campo: "descricao", operador: "contem", valor: "" }]);
  const [acoes, setAcoes] = useState(inicial?.acoes ?? [{ tipo: "definir_categoria", valor: categorias.find((c) => c.tipo === "DESPESA")?.id ?? "" }]);
  const [daCasa, setDaCasa] = useState(Boolean(inicial?.lar_id));
  const [erro, setErro] = useState(null);

  const mudarCond = (i, campo, valor) => setCondicoes(condicoes.map((c, j) => (j === i ? { ...c, [campo]: valor, ...(campo === "campo" ? { operador: CAMPOS[valor].operadores[0], valor: valor === "tipo" ? "DESPESA" : "" } : {}) } : c)));
  const mudarAcao = (i, tipo, valor) => setAcoes(acoes.map((a, j) => (j === i ? { tipo, valor } : a)));

  function valorDaAcao(a) {
    if (a.tipo === "marcar_casa") return true;
    if (a.tipo === "ignorar") return null;
    if (["definir_categoria", "definir_pago_por"].includes(a.tipo)) return Number(a.valor);
    return a.valor;
  }

  async function salvar(e) {
    e.preventDefault();
    setErro(null);
    const corpo = {
      nome, prioridade: Number(prioridade), da_casa: daCasa,
      condicoes: condicoes.map((c) => ({ ...c, valor: c.operador === "entre" ? String(c.valor).split(/\s*[-a]\s*/).slice(0, 2) : c.valor })),
      acoes: acoes.map((a) => ({ tipo: a.tipo, valor: valorDaAcao(a) })),
    };
    try {
      if (inicial) await editarRegra(inicial.id, corpo);
      else await criarRegra(corpo);
      avisar("Regra salva: vale para os próximos extratos");
      avisarAlteracao();
      aoFechar();
    } catch (err) {
      setErro(err.message);
    }
  }

  return (
    <Modal titulo={inicial ? "Editar regra" : "Nova regra"} aoFechar={aoFechar}>
      <form className="pilha" style={{ gap: 14 }} onSubmit={salvar}>
        {erro && <p className="mensagem-erro">{erro}</p>}
        <label className="campo">
          Nome
          <input value={nome} onChange={(e) => setNome(e.target.value)} required minLength={2} maxLength={80} placeholder="Ex.: Uber é transporte" />
        </label>
        <fieldset className="campo" style={{ border: 0, padding: 0, margin: 0 }}>
          <legend>Quando (todas valem)</legend>
          {condicoes.map((c, i) => (
            <div key={i} style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1.4fr auto", gap: 6, marginTop: 6 }}>
              <select aria-label="Campo" value={c.campo} onChange={(e) => mudarCond(i, "campo", e.target.value)}>
                {Object.entries(CAMPOS).map(([k, v]) => <option key={k} value={k}>{v.rotulo}</option>)}
              </select>
              <select aria-label="Operador" value={c.operador} onChange={(e) => mudarCond(i, "operador", e.target.value)}>
                {CAMPOS[c.campo].operadores.map((o) => <option key={o} value={o}>{OPERADORES[o]}</option>)}
              </select>
              {c.campo === "tipo" ? (
                <select aria-label="Valor" value={c.valor} onChange={(e) => mudarCond(i, "valor", e.target.value)}>
                  <option value="DESPESA">Despesa</option>
                  <option value="RECEITA">Receita</option>
                </select>
              ) : (
                <input aria-label="Valor" value={Array.isArray(c.valor) ? c.valor.join(" a ") : c.valor} onChange={(e) => mudarCond(i, "valor", e.target.value)} required placeholder={c.operador === "entre" ? "50 a 100" : ""} />
              )}
              <button type="button" className="btn btn-icone btn-fantasma" aria-label="Remover condição" disabled={condicoes.length === 1} onClick={() => setCondicoes(condicoes.filter((_, j) => j !== i))}>
                <Trash2 size={16} aria-hidden="true" />
              </button>
            </div>
          ))}
          <button type="button" className="btn btn-p btn-fantasma" style={{ alignSelf: "flex-start" }} onClick={() => setCondicoes([...condicoes, { campo: "descricao", operador: "contem", valor: "" }])}>
            <Plus size={14} aria-hidden="true" /> condição
          </button>
        </fieldset>
        <fieldset className="campo" style={{ border: 0, padding: 0, margin: 0 }}>
          <legend>Então</legend>
          {acoes.map((a, i) => (
            <div key={i} style={{ display: "grid", gridTemplateColumns: "1fr 1.4fr auto", gap: 6, marginTop: 6 }}>
              <select aria-label="Ação" value={a.tipo} onChange={(e) => mudarAcao(i, e.target.value, "")}>
                {Object.entries(ACOES).filter(([k]) => lar || !["marcar_casa", "definir_pago_por"].includes(k)).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
              {a.tipo === "definir_categoria" && (
                <select aria-label="Categoria" value={a.valor} onChange={(e) => mudarAcao(i, a.tipo, e.target.value)} required>
                  <option value="">Escolha…</option>
                  {categorias.map((c) => <option key={c.id} value={c.id}>{c.nome}{c.tipo === "RECEITA" ? " (receita)" : ""}</option>)}
                </select>
              )}
              {a.tipo === "definir_pago_por" && (
                <select aria-label="Quem paga" value={a.valor} onChange={(e) => mudarAcao(i, a.tipo, e.target.value)} required>
                  <option value="">Escolha…</option>
                  {lar?.membros.map((m) => <option key={m.usuario_id} value={m.usuario_id}>{m.nome}</option>)}
                </select>
              )}
              {a.tipo === "renomear" && <input aria-label="Novo nome" value={a.valor} onChange={(e) => mudarAcao(i, a.tipo, e.target.value)} required minLength={2} />}
              {["marcar_casa", "ignorar"].includes(a.tipo) && <span />}
              <button type="button" className="btn btn-icone btn-fantasma" aria-label="Remover ação" disabled={acoes.length === 1} onClick={() => setAcoes(acoes.filter((_, j) => j !== i))}>
                <Trash2 size={16} aria-hidden="true" />
              </button>
            </div>
          ))}
          <button type="button" className="btn btn-p btn-fantasma" style={{ alignSelf: "flex-start" }} onClick={() => setAcoes([...acoes, { tipo: "renomear", valor: "" }])}>
            <Plus size={14} aria-hidden="true" /> ação
          </button>
        </fieldset>
        <div className="form-grade">
          <label className="campo">
            Prioridade <span className="campo-ajuda">maior vence em conflito</span>
            <input type="number" min="-100" max="100" value={prioridade} onChange={(e) => setPrioridade(e.target.value)} />
          </label>
          {lar && (
            <label className="campo campo-check" style={{ alignSelf: "end" }}>
              <input type="checkbox" checked={daCasa} onChange={(e) => setDaCasa(e.target.checked)} /> Regra da casa (vale para os dois)
            </label>
          )}
        </div>
        <div className="form-acoes">
          <button type="button" className="btn" onClick={aoFechar}>Cancelar</button>
          <button type="submit" className="btn btn-primario">Salvar regra</button>
        </div>
      </form>
    </Modal>
  );
}

function Regras() {
  const { lar } = useAuth();
  const avisar = useToast();
  const categorias = useCategorias();
  const regras = useDados(listarRegras, []);
  const sugestoes = useDados(listarSugestoes, []);
  const [form, setForm] = useState(null);

  async function aceitar(s) {
    await aceitarSugestao(s.estabelecimento, s.categoria_id);
    avisar(`Regra criada: ${s.estabelecimento} → ${s.categoria}`);
    regras.recarregar();
    sugestoes.recarregar();
  }

  return (
    <div className="grade-2" style={{ alignItems: "start" }}>
      <Card>
        <div className="card-cab">
          <div className="card-cab-texto">
            <h2 className="card-titulo">Regras</h2>
            <span className="rotulo">Valem na importação de extratos, antes do aprendizado automático.</span>
          </div>
          <IconeCirculo icone={Workflow} />
        </div>
        <EstadoCard {...regras} linhas={2} />
        {regras.dados?.length === 0 && <p className="vazio">Nenhuma regra ainda.</p>}
        <ul className="lista-itens">
          {regras.dados?.map((r) => (
            <li key={r.id} style={r.ativa ? undefined : { opacity: 0.55 }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                <strong>{r.nome}</strong>
                <span className="linha-sub">{r.execucoes} usos{r.criada_por === "sugestao" ? " · sugerida" : ""}{r.lar_id ? " · casa" : ""}</span>
              </div>
              <span className="linha-sub">{descreverRegra(r, categorias, lar?.membros)}</span>
              <div className="acoes" style={{ justifyContent: "flex-start" }}>
                <button type="button" className="btn btn-p btn-fantasma" onClick={() => setForm(r)}>Editar</button>
                <button type="button" className="btn btn-p btn-fantasma" onClick={async () => {
                  const { alteradas } = await aplicarRegra(r.id);
                  avisar(alteradas ? `${alteradas} lançamentos antigos ajustados` : "Nenhum lançamento antigo mudou");
                  avisarAlteracao();
                }}>Aplicar aos antigos</button>
                <BotaoExcluir aoConfirmar={async () => { await apagarRegra(r.id); regras.recarregar(); }} />
              </div>
            </li>
          ))}
        </ul>
        <button type="button" className="btn btn-primario" style={{ alignSelf: "flex-start" }} onClick={() => setForm("nova")} disabled={!categorias.length}>
          <Plus size={16} aria-hidden="true" /> Nova regra
        </button>
      </Card>
      <Card>
        <div className="card-cab">
          <div className="card-cab-texto">
            <h2 className="card-titulo">Sugestões</h2>
            <span className="rotulo">Padrões que o Racha encontrou no histórico de vocês.</span>
          </div>
          <IconeCirculo icone={Lightbulb} />
        </div>
        <EstadoCard {...sugestoes} linhas={2} />
        {sugestoes.dados?.length === 0 && <p className="vazio">Sem sugestões agora. Elas aparecem quando um estabelecimento cai 3 vezes na mesma categoria.</p>}
        <ul className="lista-itens">
          {sugestoes.dados?.map((s) => (
            <li key={s.estabelecimento}>
              <span><strong>{s.estabelecimento}</strong> → {s.categoria}</span>
              <span className="linha-sub">{s.ocorrencias} lançamentos, todos em {s.categoria} · ex.: {s.exemplo}</span>
              <div className="acoes" style={{ justifyContent: "flex-start" }}>
                <button type="button" className="btn btn-p btn-primario" onClick={() => aceitar(s)}>Criar regra</button>
                <button type="button" className="btn btn-p btn-fantasma" onClick={async () => { await dispensarSugestao(s.estabelecimento); sugestoes.recarregar(); }}>Dispensar</button>
              </div>
            </li>
          ))}
        </ul>
      </Card>
      {form && <FormRegra inicial={form === "nova" ? null : form} categorias={categorias} aoFechar={() => { setForm(null); regras.recarregar(); }} />}
    </div>
  );
}

function Orcamentos() {
  const { mes } = useMes();
  const avisar = useToast();
  const categorias = useCategorias().filter((c) => c.tipo === "DESPESA");
  const lista = useDados(() => listarOrcamentos(mes), [mes]);
  const [novo, setNovo] = useState({ categoria_id: "", valor_mensal: "", alerta_pct: 80 });
  const cores = { ok: "var(--accent)", atencao: "var(--aviso)", estourado: "var(--perigo)" };

  async function criar(e) {
    e.preventDefault();
    try {
      await criarOrcamento({ ...novo, categoria_id: Number(novo.categoria_id), alerta_pct: Number(novo.alerta_pct) });
      setNovo({ categoria_id: "", valor_mensal: "", alerta_pct: 80 });
      lista.recarregar();
    } catch (err) {
      avisar(err.message, { tipo: "erro" });
    }
  }

  return (
    <Card>
      <div className="card-cab">
        <div className="card-cab-texto">
          <h2 className="card-titulo">Orçamentos de {mesParaTexto(mes).mes.toLowerCase()}</h2>
          <span className="rotulo">Aviso no celular ao chegar no limite de alerta e ao estourar (uma vez por mês).</span>
        </div>
        <IconeCirculo icone={Target} />
      </div>
      <EstadoCard {...lista} linhas={2} />
      <ul className="lista-itens">
        {lista.dados?.map((o) => (
          <li key={o.id}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
              <strong>{o.categoria}{o.da_casa ? <span className="linha-sub"> · casa</span> : null}</strong>
              <span className="num">{formatarMoeda(o.gasto)} de {formatarMoeda(o.valor_mensal)}</span>
            </div>
            <div className="barra-ref" style={{ marginTop: 0 }} role="img" aria-label={`${formatarPct(o.pct)} do orçamento`}>
              <div className="preenchido" style={{ width: `${Math.min(Number(o.pct), 100)}%`, background: cores[o.estado] }} />
              <div className="linha-ref" style={{ left: `${o.alerta_pct}%` }} />
            </div>
            <div style={{ display: "flex", justifyContent: "space-between" }}>
              <span className="linha-sub">{formatarPct(o.pct)} usado · alerta em {o.alerta_pct}%</span>
              <BotaoExcluir aoConfirmar={async () => { await apagarOrcamento(o.id); lista.recarregar(); }} />
            </div>
          </li>
        ))}
      </ul>
      <form className="form-grade" onSubmit={criar}>
        <label className="campo">
          Categoria
          <select value={novo.categoria_id} onChange={(e) => setNovo({ ...novo, categoria_id: e.target.value })} required>
            <option value="">Escolha…</option>
            {categorias.map((c) => <option key={c.id} value={c.id}>{c.nome}{c.da_casa ? " · casa" : ""}</option>)}
          </select>
        </label>
        <label className="campo">
          Limite mensal
          <input type="number" min="1" step="0.01" value={novo.valor_mensal} onChange={(e) => setNovo({ ...novo, valor_mensal: e.target.value })} required />
        </label>
        <label className="campo">
          Avisar em (%)
          <input type="number" min="10" max="100" value={novo.alerta_pct} onChange={(e) => setNovo({ ...novo, alerta_pct: e.target.value })} />
        </label>
        <button type="submit" className="btn btn-primario" style={{ alignSelf: "end" }}>Criar orçamento</button>
      </form>
    </Card>
  );
}

function Fechamento() {
  const { mes } = useMes();
  const avisar = useToast();
  const categorias = useCategorias().filter((c) => c.papel === "RESERVA" && c.tipo === "DESPESA");
  const check = useDados(() => verFechamento(mes), [mes]);
  const [valor, setValor] = useState("");
  const [categoria, setCategoria] = useState("");
  const d = check.dados;
  const nomeMes = mesParaTexto(mes).mes.toLowerCase();

  async function fechar(e) {
    e.preventDefault();
    try {
      await fecharMes(mes, { valor_reserva: valor || "0", categoria_id: categoria ? Number(categoria) : (categorias[0]?.id ?? null) });
      avisar(`Mês fechado${Number(valor) > 0 ? `: ${formatarMoeda(valor)} na reserva` : ""}`);
      avisarAlteracao();
      check.recarregar();
    } catch (err) {
      avisar(err.message, { tipo: "erro" });
    }
  }

  const passos = d && [
    { ok: d.contas_em_aberto === 0, texto: d.contas_em_aberto ? `${d.contas_em_aberto} contas ainda em aberto (${formatarMoeda(d.valor_em_aberto)})` : "Todas as contas pagas" },
    { ok: d.para_revisar === 0, texto: d.para_revisar ? `${d.para_revisar} lançamentos do extrato para conferir` : "Extrato conferido" },
    { ok: !d.acerto_pendente, texto: d.acerto_pendente ? `Acerto pendente: ${d.acerto_eu_devo ? "você devolve" : "você recebe"} ${formatarMoeda(d.acerto_pendente)}` : "Acerto da casa em dia" },
  ];

  return (
    <Card>
      <div className="card-cab">
        <div className="card-cab-texto">
          <h2 className="card-titulo">Fechamento de {nomeMes}</h2>
          <span className="rotulo">Confira as pendências e guarde a sobra antes de virar o mês.</span>
        </div>
        <IconeCirculo icone={CalendarCheck} />
      </div>
      <EstadoCard {...check} linhas={3} />
      {d && (
        <>
          <ul className="lista-itens">
            {passos.map((p) => (
              <li key={p.texto} style={{ flexDirection: "row", alignItems: "center", gap: 10 }}>
                <span className={`pilula pilula-p ${p.ok ? "pilula-positiva" : "pilula-aviso"}`}>{p.ok ? "ok" : "pendente"}</span>
                {p.texto}
              </li>
            ))}
          </ul>
          <p style={{ fontSize: 15 }}>Sobra prevista: <strong className="num">{formatarMoeda(d.sobra)}</strong></p>
          {d.fechado_em ? (
            <p className="pilula pilula-positiva" style={{ borderRadius: 12 }}>
              Mês fechado em {new Date(d.fechado_em).toLocaleDateString("pt-BR")}{Number(d.valor_reserva) > 0 ? ` · ${formatarMoeda(d.valor_reserva)} foram para a reserva` : ""}
            </p>
          ) : (
            <form className="form-grade" onSubmit={fechar}>
              <label className="campo">
                Guardar na reserva
                <input type="number" min="0" step="0.01" max={Math.max(Number(d.sobra), 0)} value={valor} onChange={(e) => setValor(e.target.value)} placeholder="0,00" />
              </label>
              {Number(valor) > 0 && (
                <label className="campo">
                  Categoria da reserva
                  <select value={categoria} onChange={(e) => setCategoria(e.target.value)}>
                    {categorias.length === 0 && <option value="">Crie uma categoria com papel Reserva</option>}
                    {categorias.map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
                  </select>
                </label>
              )}
              <button type="submit" className="btn btn-primario" style={{ alignSelf: "end" }}>Fechar o mês</button>
            </form>
          )}
        </>
      )}
    </Card>
  );
}

function Historico() {
  const lista = useDados(historicoAutomacoes, []);
  return (
    <Card>
      <h2 className="card-titulo">O que foi automatizado</h2>
      <EstadoCard {...lista} linhas={2} />
      {lista.dados?.length === 0 && <p className="vazio">Nada ainda.</p>}
      <ul className="lista-itens">
        {lista.dados?.map((e, i) => (
          <li key={i}>
            <span>{e.descricao}</span>
            <span className="linha-sub">{new Date(e.created_at).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" })}</span>
          </li>
        ))}
      </ul>
    </Card>
  );
}

export function AutomacoesPage() {
  const [aba, setAba] = useState("regras");
  return (
    <>
      <CabecalhoPagina titulo="Automações" subtitulo="Regras, orçamentos e o fechamento do mês: o trabalho repetitivo fica com o Racha." />
      <Segmentado
        rotulo="Seção"
        valor={aba}
        aoMudar={setAba}
        opcoes={[
          { valor: "regras", rotulo: "Regras" },
          { valor: "orcamentos", rotulo: "Orçamentos" },
          { valor: "fechamento", rotulo: "Fechamento" },
        ]}
      />
      {aba === "regras" && <Regras />}
      {aba === "orcamentos" && <Orcamentos />}
      {aba === "fechamento" && (
        <div className="grade-2" style={{ alignItems: "start" }}>
          <Fechamento />
          <Historico />
        </div>
      )}
    </>
  );
}
