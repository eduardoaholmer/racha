import { Pencil, Plus, ReceiptText, Search, Trash2 } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { listarCategorias } from "../api/categorias";
import { atualizarTransacao, criarTransacao, excluirTransacao, listarTransacoes } from "../api/transacoes";
import { TransactionForm } from "../components/TransactionForm";
import { CategoryIcon } from "../components/ui/CategoryIcon";
import { ConfirmDialog } from "../components/ui/ConfirmDialog";
import { EmptyState } from "../components/ui/EmptyState";
import { Modal } from "../components/ui/Modal";
import { MonthPicker } from "../components/ui/MonthPicker";
import { SegmentedControl } from "../components/ui/SegmentedControl";
import { useToast } from "../components/ui/toast-context";
import { Valor } from "../components/ui/Valor";
import { formatarDiaPorExtenso, formatarMoeda, mesAtual, nomePeriodo, separarPeriodo } from "../lib/format";

const FILTROS_TIPO = [
  { valor: "TODAS", rotulo: "Todas" },
  { valor: "RECEITA", rotulo: "Receitas" },
  { valor: "DESPESA", rotulo: "Despesas" },
];

function normalizar(texto) {
  return texto.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();
}

function agruparPorDia(transacoes) {
  const grupos = new Map();
  for (const transacao of transacoes) {
    if (!grupos.has(transacao.data)) grupos.set(transacao.data, []);
    grupos.get(transacao.data).push(transacao);
  }
  return [...grupos.entries()];
}

export default function TransacoesPage() {
  const toast = useToast();
  const [periodo, setPeriodo] = useState(mesAtual());
  const [transacoes, setTransacoes] = useState([]);
  const [categorias, setCategorias] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState(null);
  const [revisao, setRevisao] = useState(0);
  const [busca, setBusca] = useState("");
  const [tipo, setTipo] = useState("TODAS");
  const [categoriaId, setCategoriaId] = useState("");
  const [formulario, setFormulario] = useState(null);
  const [exclusao, setExclusao] = useState(null);

  useEffect(() => {
    const controle = new AbortController();
    const { signal } = controle;
    const { ano, mes } = separarPeriodo(periodo);

    async function carregar() {
      setCarregando(true);
      setErro(null);
      try {
        const [lista, todasCategorias] = await Promise.all([
          listarTransacoes({ ano, mes }, signal),
          listarCategorias(undefined, signal),
        ]);
        if (signal.aborted) return;
        setTransacoes(lista);
        setCategorias(todasCategorias);
      } catch (erro) {
        if (!signal.aborted) setErro(erro.message);
      } finally {
        if (!signal.aborted) setCarregando(false);
      }
    }

    carregar();
    return () => controle.abort();
  }, [periodo, revisao]);

  const filtradas = useMemo(() => {
    const termo = normalizar(busca.trim());
    return transacoes.filter(
      (transacao) =>
        (tipo === "TODAS" || transacao.tipo === tipo) &&
        (!categoriaId || String(transacao.categoria.id) === categoriaId) &&
        (!termo || normalizar(`${transacao.descricao} ${transacao.categoria.nome}`).includes(termo)),
    );
  }, [transacoes, busca, tipo, categoriaId]);

  const totais = useMemo(() => {
    let entradas = 0;
    let saidas = 0;
    for (const transacao of filtradas) {
      if (transacao.tipo === "RECEITA") entradas += Number(transacao.valor);
      else saidas += Number(transacao.valor);
    }
    return { entradas, saidas, saldo: entradas - saidas };
  }, [filtradas]);

  const filtrando = busca || tipo !== "TODAS" || categoriaId;

  async function salvar(dados) {
    if (formulario.transacao) {
      const atualizada = await atualizarTransacao(formulario.transacao.id, dados);
      setTransacoes((atuais) => atuais.map((transacao) => (transacao.id === atualizada.id ? atualizada : transacao)));
      toast("Transação atualizada.");
    } else {
      await criarTransacao(dados);
      toast("Transação adicionada.");
    }
    setFormulario(null);
    const periodoDaData = dados.data.slice(0, 7);
    if (periodoDaData !== periodo) {
      setPeriodo(periodoDaData);
    } else {
      setRevisao((valor) => valor + 1);
    }
  }

  async function confirmarExclusao() {
    try {
      await excluirTransacao(exclusao.id);
      setTransacoes((atuais) => atuais.filter((transacao) => transacao.id !== exclusao.id));
      toast("Transação excluída.");
      setRevisao((valor) => valor + 1);
    } catch (erro) {
      toast(erro.message, "erro");
    } finally {
      setExclusao(null);
    }
  }

  return (
    <div className="pagina">
      <header className="cabecalho">
        <div>
          <p className="sobretitulo">Lançamentos</p>
          <h1>Transações</h1>
        </div>
        <div className="cabecalho-acoes">
          <MonthPicker valor={periodo} aoMudar={setPeriodo} />
          <button type="button" className="botao primario" onClick={() => setFormulario({ transacao: null })}>
            <Plus size={18} /> Nova transação
          </button>
        </div>
      </header>

      <section className="faixa-totais entrar" aria-label={filtrando ? "Totais filtrados" : "Totais do mês"}>
        <div>
          <span>Entradas</span>
          <strong className="valor-receita">{formatarMoeda(totais.entradas)}</strong>
        </div>
        <div>
          <span>Saídas</span>
          <strong className="valor-despesa">{formatarMoeda(totais.saidas)}</strong>
        </div>
        <div>
          <span>Saldo{filtrando ? " filtrado" : ""}</span>
          <strong>{formatarMoeda(totais.saldo)}</strong>
        </div>
        <div>
          <span>Lançamentos</span>
          <strong>{filtradas.length}</strong>
        </div>
      </section>

      <section className="filtros" aria-label="Filtros">
        <label className="busca">
          <Search size={17} aria-hidden="true" />
          <input
            type="search"
            value={busca}
            onChange={(e) => setBusca(e.target.value)}
            placeholder="Buscar por descrição ou categoria"
            aria-label="Buscar transações"
          />
        </label>
        <SegmentedControl opcoes={FILTROS_TIPO} valor={tipo} aoMudar={setTipo} rotulo="Filtrar por tipo" />
        <select
          className="filtro-categoria"
          value={categoriaId}
          onChange={(e) => setCategoriaId(e.target.value)}
          aria-label="Filtrar por categoria"
        >
          <option value="">Todas as categorias</option>
          {categorias.map((categoria) => (
            <option key={categoria.id} value={categoria.id}>
              {categoria.nome}
            </option>
          ))}
        </select>
      </section>

      {erro && (
        <p className="alerta" role="alert">
          {erro}
        </p>
      )}

      <section className="cartao lista-cartao" aria-busy={carregando}>
        {carregando && transacoes.length === 0 ? (
          <div className="lista-skeleton">
            {Array.from({ length: 6 }, (_, i) => (
              <div key={i} className="skeleton" style={{ height: 52, borderRadius: 14 }} />
            ))}
          </div>
        ) : filtradas.length === 0 ? (
          <EmptyState
            icone={ReceiptText}
            titulo={filtrando ? "Nenhuma transação com esses filtros" : `Nada registrado em ${nomePeriodo(periodo)}`}
            acao={
              filtrando ? (
                <button
                  type="button"
                  className="botao secundario"
                  onClick={() => {
                    setBusca("");
                    setTipo("TODAS");
                    setCategoriaId("");
                  }}
                >
                  Limpar filtros
                </button>
              ) : (
                <button type="button" className="botao primario" onClick={() => setFormulario({ transacao: null })}>
                  <Plus size={18} /> Adicionar a primeira
                </button>
              )
            }
          >
            {filtrando ? "Tente outro termo ou remova algum filtro." : "Receitas e despesas do mês aparecem aqui."}
          </EmptyState>
        ) : (
          <div className={carregando ? "atualizando" : undefined}>
            {agruparPorDia(filtradas).map(([dia, itens]) => (
              <div key={dia} className="grupo-dia">
                <h3 className="grupo-dia-titulo">{formatarDiaPorExtenso(dia)}</h3>
                <ul className="lista-movimentos">
                  {itens.map((transacao) => (
                    <li key={transacao.id}>
                      <CategoryIcon nome={transacao.categoria.nome} tipo={transacao.tipo} />
                      <div className="movimento-info">
                        <strong>{transacao.descricao}</strong>
                        <span>{transacao.categoria.nome}</span>
                      </div>
                      <Valor valor={transacao.valor} tipo={transacao.tipo} />
                      <div className="movimento-acoes">
                        <button
                          type="button"
                          className="botao-icone"
                          onClick={() => setFormulario({ transacao })}
                          aria-label={`Editar ${transacao.descricao}`}
                          title="Editar"
                        >
                          <Pencil size={16} />
                        </button>
                        <button
                          type="button"
                          className="botao-icone perigo"
                          onClick={() => setExclusao(transacao)}
                          aria-label={`Excluir ${transacao.descricao}`}
                          title="Excluir"
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        )}
      </section>

      <Modal
        aberto={formulario !== null}
        titulo={formulario?.transacao ? "Editar transação" : "Nova transação"}
        descricao="O tipo segue a categoria escolhida."
        aoFechar={() => setFormulario(null)}
      >
        {formulario && (
          <TransactionForm
            key={formulario.transacao?.id ?? "nova"}
            transacao={formulario.transacao}
            categorias={categorias}
            periodo={periodo}
            aoSalvar={salvar}
            aoCancelar={() => setFormulario(null)}
          />
        )}
      </Modal>

      <ConfirmDialog
        aberto={exclusao !== null}
        titulo="Excluir transação?"
        mensagem={
          exclusao
            ? `“${exclusao.descricao}”, de ${formatarMoeda(exclusao.valor)}, será removida. Essa ação não pode ser desfeita.`
            : ""
        }
        aoConfirmar={confirmarExclusao}
        aoFechar={() => setExclusao(null)}
      />
    </div>
  );
}
