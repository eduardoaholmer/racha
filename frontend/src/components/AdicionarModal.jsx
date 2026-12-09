import { ArrowDownLeft, ArrowUpRight, CalendarClock, CreditCard } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listarCartoes } from "../api/cartoes";
import { listarCategorias } from "../api/categorias";
import { criarRecorrencia, atualizarRecorrencia } from "../api/recorrencias";
import { atualizarTransacao } from "../api/transacoes";
import { useFila } from "../context/FilaContext";
import { useAuth } from "../context/AuthContext";
import { useMes } from "../context/MesContext";
import { hojeIso } from "../lib/formato";
import { avisarAlteracao } from "../lib/useDados";
import { Modal, Segmentado } from "./ui/Controles";

export const ABAS_ADICIONAR = [
  { valor: "despesa", titulo: "Despesa", icone: ArrowUpRight },
  { valor: "receita", titulo: "Receita", icone: ArrowDownLeft },
  { valor: "cartao", titulo: "Compra no cartão", icone: CreditCard },
  { valor: "fixa", titulo: "Conta fixa", icone: CalendarClock },
];

function useOpcoes() {
  const [categorias, setCategorias] = useState([]);
  const [cartoes, setCartoes] = useState([]);
  useEffect(() => {
    listarCategorias().then(setCategorias).catch(() => setCategorias([]));
    listarCartoes().then(setCartoes).catch(() => setCartoes([]));
  }, []);
  return { categorias, cartoes };
}

function CampoQuemPaga({ valor, aoMudar }) {
  const { lar } = useAuth();
  if (!lar || lar.membros.length < 2) return null;
  return (
    <label className="campo">
      Quem paga
      <select value={valor} onChange={(e) => aoMudar(e.target.value)}>
        {lar.membros.map((m) => (
          <option key={m.usuario_id} value={m.usuario_id}>
            {m.eu ? `Você (${m.nome})` : m.nome}
          </option>
        ))}
      </select>
    </label>
  );
}

function SemCategorias({ tipo }) {
  return (
    <p className="vazio">
      Você ainda não tem categorias de {tipo === "RECEITA" ? "receita" : "despesa"}.{" "}
      <Link to="/categorias">Criar categoria</Link>
    </p>
  );
}

/** Despesa, receita ou compra no cartão. Com `inicial`, edita. */
export function FormLancamento({ modo, inicial, aoSalvar, aoCancelar }) {
  const { lar, usuario } = useAuth();
  const { lancar } = useFila();
  const { categorias, cartoes } = useOpcoes();
  const tipo = modo === "receita" ? "RECEITA" : "DESPESA";
  const doTipo = categorias.filter((c) => c.tipo === tipo);
  const [f, setF] = useState(() => ({
    descricao: inicial?.descricao ?? "",
    valor: inicial?.valor ?? "",
    data: inicial?.data ?? hojeIso(),
    categoria_id: inicial?.categoria?.id ?? "",
    da_casa: inicial?.da_casa ?? false,
    pago_por: String(inicial?.pago_por ?? usuario?.id ?? ""),
    tem_vencimento: Boolean(inicial?.vencimento),
    vencimento: inicial?.vencimento ?? hojeIso(),
    cartao_id: inicial?.cartao_id ?? "",
    parcelas: 1,
  }));
  const [erro, setErro] = useState(null);
  const [enviando, setEnviando] = useState(false);
  const mudar = (campo) => (e) => setF({ ...f, [campo]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

  async function enviar(e) {
    e.preventDefault();
    setErro(null);
    setEnviando(true);
    const corpo = {
      descricao: f.descricao.trim(),
      valor: f.valor,
      data: f.data,
      categoria_id: Number(f.categoria_id || doTipo[0]?.id),
      da_casa: modo !== "receita" && f.da_casa,
      pago_por: modo === "despesa" && f.da_casa ? Number(f.pago_por) : null,
      vencimento: modo === "despesa" && f.tem_vencimento ? f.vencimento : null,
      cartao_id: modo === "cartao" ? Number(f.cartao_id || cartoes[0]?.id) : null,
      parcelas: modo === "cartao" && !inicial ? Number(f.parcelas) : 1,
    };
    try {
      if (inicial) {
        await atualizarTransacao(inicial.id, corpo);
        avisarAlteracao();
      } else {
        await lancar(corpo); // passa pela fila offline: sem rede, fica no aparelho
      }
      aoSalvar?.();
    } catch (err) {
      setErro(err.message);
    } finally {
      setEnviando(false);
    }
  }

  if (categorias.length && !doTipo.length) return <SemCategorias tipo={tipo} />;
  if (modo === "cartao" && !cartoes.length) {
    return (
      <p className="vazio">
        Cadastre um cartão antes. <Link to="/cartoes">Ir para Cartões</Link>
      </p>
    );
  }

  return (
    <form className="pilha" style={{ gap: 16 }} onSubmit={enviar}>
      {erro && <p className="mensagem-erro">{erro}</p>}
      <div className="form-grade">
        <label className="campo" style={{ gridColumn: "1 / -1" }}>
          Descrição
          <input value={f.descricao} onChange={mudar("descricao")} required minLength={2} maxLength={255} />
        </label>
        <label className="campo">
          {modo === "cartao" && Number(f.parcelas) > 1 ? "Valor total" : "Valor"}
          <input type="number" inputMode="decimal" min="0.01" step="0.01" value={f.valor} onChange={mudar("valor")} required />
        </label>
        <label className="campo">
          {modo === "cartao" ? "Data da compra" : "Data"}
          <input type="date" value={f.data} onChange={mudar("data")} required />
        </label>
        <label className="campo">
          Categoria
          <select value={f.categoria_id || doTipo[0]?.id || ""} onChange={mudar("categoria_id")}>
            {doTipo.map((c) => (
              <option key={c.id} value={c.id}>
                {c.nome}
                {c.da_casa ? " · casa" : ""}
              </option>
            ))}
          </select>
        </label>
        {modo === "cartao" && (
          <>
            <label className="campo">
              Cartão
              <select value={f.cartao_id || cartoes[0]?.id || ""} onChange={mudar("cartao_id")}>
                {cartoes.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.nome}
                  </option>
                ))}
              </select>
            </label>
            {!inicial && (
              <label className="campo">
                Parcelas
                <input type="number" min="1" max="48" value={f.parcelas} onChange={mudar("parcelas")} />
              </label>
            )}
          </>
        )}
      </div>

      {modo !== "receita" && lar && (
        <label className="campo campo-check">
          <input type="checkbox" checked={f.da_casa} onChange={mudar("da_casa")} />
          É da casa (entra na divisão)
        </label>
      )}
      {modo === "despesa" && f.da_casa && (
        <CampoQuemPaga valor={f.pago_por} aoMudar={(v) => setF({ ...f, pago_por: v })} />
      )}
      {modo === "despesa" && (
        <>
          <label className="campo campo-check">
            <input type="checkbox" checked={f.tem_vencimento} onChange={mudar("tem_vencimento")} />
            É uma conta a pagar (tem vencimento)
          </label>
          {f.tem_vencimento && (
            <label className="campo">
              Vencimento
              <input type="date" value={f.vencimento} onChange={mudar("vencimento")} required />
            </label>
          )}
        </>
      )}

      <div className="form-acoes">
        {aoCancelar && (
          <button type="button" className="btn" onClick={aoCancelar}>
            Cancelar
          </button>
        )}
        <button type="submit" className="btn btn-primario" disabled={enviando}>
          {enviando ? "Salvando…" : "Salvar"}
        </button>
      </div>
    </form>
  );
}

/** Conta fixa (recorrência). Com `inicial`, edita. */
export function FormContaFixa({ inicial, tipoPadrao = "DESPESA", aoSalvar, aoCancelar }) {
  const { lar, usuario } = useAuth();
  const { mes } = useMes();
  const { categorias, cartoes } = useOpcoes();
  const [f, setF] = useState(() => ({
    descricao: inicial?.descricao ?? "",
    valor_previsto: inicial?.valor_previsto ?? "",
    categoria_id: inicial?.categoria?.id ?? "",
    dia_vencimento: inicial?.dia_vencimento ?? 5,
    inicio: (inicial?.inicio ?? `${mes}-01`).slice(0, 7),
    fim: inicial?.fim ? inicial.fim.slice(0, 7) : "",
    da_casa: inicial?.da_casa ?? false,
    pago_por: String(inicial?.pago_por ?? usuario?.id ?? ""),
    cartao_id: inicial?.cartao_id ?? "",
    estimado: inicial?.estimado ?? false,
    destaque: inicial?.destaque ?? false,
    ativa: inicial?.ativa ?? true,
  }));
  const [erro, setErro] = useState(null);
  const [enviando, setEnviando] = useState(false);
  const mudar = (campo) => (e) => setF({ ...f, [campo]: e.target.type === "checkbox" ? e.target.checked : e.target.value });
  const ordenadas = [...categorias].sort((a, b) => (a.tipo === tipoPadrao ? -1 : 1) - (b.tipo === tipoPadrao ? -1 : 1));
  const categoria = categorias.find((c) => c.id === Number(f.categoria_id)) ?? ordenadas[0];
  const ehDespesa = categoria?.tipo !== "RECEITA";

  async function enviar(e) {
    e.preventDefault();
    setErro(null);
    setEnviando(true);
    const fimMes = f.fim ? new Date(Number(f.fim.slice(0, 4)), Number(f.fim.slice(5, 7)), 0) : null;
    const corpo = {
      descricao: f.descricao.trim(),
      valor_previsto: f.valor_previsto,
      categoria_id: categoria?.id,
      dia_vencimento: Number(f.dia_vencimento),
      inicio: `${f.inicio}-01`,
      fim: fimMes ? `${f.fim}-${String(fimMes.getDate()).padStart(2, "0")}` : null,
      da_casa: ehDespesa && f.da_casa,
      pago_por: ehDespesa && f.da_casa && !f.cartao_id ? Number(f.pago_por) : null,
      cartao_id: ehDespesa && f.cartao_id ? Number(f.cartao_id) : null,
      estimado: f.estimado,
      destaque: f.destaque,
      ativa: f.ativa,
    };
    try {
      if (inicial) await atualizarRecorrencia(inicial.id, corpo);
      else await criarRecorrencia(corpo);
      avisarAlteracao();
      aoSalvar?.();
    } catch (err) {
      setErro(err.message);
    } finally {
      setEnviando(false);
    }
  }

  if (!categorias.length) return <SemCategorias tipo={tipoPadrao} />;

  return (
    <form className="pilha" style={{ gap: 16 }} onSubmit={enviar}>
      {erro && <p className="mensagem-erro">{erro}</p>}
      <div className="form-grade">
        <label className="campo" style={{ gridColumn: "1 / -1" }}>
          Descrição
          <input value={f.descricao} onChange={mudar("descricao")} required minLength={2} placeholder="Ex.: Aluguel" />
        </label>
        <label className="campo">
          Valor previsto
          <input type="number" inputMode="decimal" min="0.01" step="0.01" value={f.valor_previsto} onChange={mudar("valor_previsto")} required />
        </label>
        <label className="campo">
          Categoria
          <select value={categoria?.id ?? ""} onChange={mudar("categoria_id")}>
            {ordenadas.map((c) => (
              <option key={c.id} value={c.id}>
                {c.nome}
                {c.tipo === "RECEITA" ? " (receita)" : ""}
                {c.da_casa ? " · casa" : ""}
              </option>
            ))}
          </select>
        </label>
        <label className="campo">
          Dia do vencimento
          <input type="number" min="1" max="31" value={f.dia_vencimento} onChange={mudar("dia_vencimento")} required />
        </label>
        <label className="campo">
          Começa em
          <input type="month" value={f.inicio} onChange={mudar("inicio")} required />
        </label>
        <label className="campo">
          Termina em <span className="campo-ajuda">opcional</span>
          <input type="month" value={f.fim} onChange={mudar("fim")} />
        </label>
        {ehDespesa && cartoes.length > 0 && (
          <label className="campo">
            Cobrar no cartão <span className="campo-ajuda">opcional</span>
            <select value={f.cartao_id} onChange={mudar("cartao_id")}>
              <option value="">Não, é conta a pagar</option>
              {cartoes.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.nome}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      {ehDespesa && lar && (
        <label className="campo campo-check">
          <input type="checkbox" checked={f.da_casa} onChange={mudar("da_casa")} />
          É da casa (entra na divisão)
        </label>
      )}
      {ehDespesa && f.da_casa && !f.cartao_id && (
        <CampoQuemPaga valor={f.pago_por} aoMudar={(v) => setF({ ...f, pago_por: v })} />
      )}
      <label className="campo campo-check">
        <input type="checkbox" checked={f.estimado} onChange={mudar("estimado")} />
        Valor estimado (pode mudar todo mês)
      </label>
      <label className="campo campo-check">
        <input type="checkbox" checked={f.destaque} onChange={mudar("destaque")} />
        Mostrar em destaque na visão geral
      </label>
      {inicial && (
        <label className="campo campo-check">
          <input type="checkbox" checked={f.ativa} onChange={mudar("ativa")} />
          Ativa
        </label>
      )}
      <div className="form-acoes">
        {aoCancelar && (
          <button type="button" className="btn" onClick={aoCancelar}>
            Cancelar
          </button>
        )}
        <button type="submit" className="btn btn-primario" disabled={enviando}>
          {enviando ? "Salvando…" : "Salvar"}
        </button>
      </div>
    </form>
  );
}

export function AdicionarModal({ abaInicial = "despesa", aoFechar }) {
  const [aba, setAba] = useState(abaInicial);
  return (
    <Modal titulo="Adicionar" aoFechar={aoFechar}>
      <Segmentado
        rotulo="O que adicionar"
        valor={aba}
        aoMudar={setAba}
        opcoes={ABAS_ADICIONAR.map((a) => ({ valor: a.valor, rotulo: a.titulo }))}
      />
      {aba === "fixa" ? (
        <FormContaFixa key="fixa" aoSalvar={aoFechar} aoCancelar={aoFechar} />
      ) : (
        <FormLancamento key={aba} modo={aba} aoSalvar={aoFechar} aoCancelar={aoFechar} />
      )}
    </Modal>
  );
}
