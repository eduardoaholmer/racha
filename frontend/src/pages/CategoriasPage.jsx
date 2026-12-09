import { Pencil, Plus, Sparkles, Tags, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { atualizarCategoria, criarCategoria, excluirCategoria, listarCategorias } from "../api/categorias";
import { CategoryIcon } from "../components/ui/CategoryIcon";
import { ConfirmDialog } from "../components/ui/ConfirmDialog";
import { EmptyState } from "../components/ui/EmptyState";
import { Modal } from "../components/ui/Modal";
import { SegmentedControl } from "../components/ui/SegmentedControl";
import { useToast } from "../components/ui/toast-context";
import { CATEGORIAS_SUGERIDAS } from "../lib/categorias";

const TIPOS = [
  { valor: "DESPESA", rotulo: "Despesa" },
  { valor: "RECEITA", rotulo: "Receita" },
];

const GRUPOS = [
  { tipo: "RECEITA", titulo: "Receitas", descricao: "De onde o dinheiro vem" },
  { tipo: "DESPESA", titulo: "Despesas", descricao: "Para onde o dinheiro vai" },
];

function CategoriaForm({ categoria, tipoInicial, aoSalvar, aoCancelar }) {
  const [nome, setNome] = useState(categoria?.nome ?? "");
  const [tipo, setTipo] = useState(categoria?.tipo ?? tipoInicial);
  const [erro, setErro] = useState(null);
  const [salvando, setSalvando] = useState(false);

  async function handleSubmit(evento) {
    evento.preventDefault();
    setErro(null);
    setSalvando(true);
    try {
      await aoSalvar({ nome: nome.trim(), tipo });
    } catch (erro) {
      setErro(erro.message);
      setSalvando(false);
    }
  }

  return (
    <form className="formulario" onSubmit={handleSubmit}>
      {erro && (
        <p className="alerta" role="alert">
          {erro}
        </p>
      )}
      {categoria ? (
        <p className="nota">O tipo não muda depois de criado, para manter o histórico coerente.</p>
      ) : (
        <SegmentedControl opcoes={TIPOS} valor={tipo} aoMudar={setTipo} rotulo="Tipo da categoria" />
      )}
      <label className="campo">
        <span>Nome</span>
        <input
          value={nome}
          onChange={(e) => setNome(e.target.value)}
          placeholder={tipo === "RECEITA" ? "Ex.: Salário" : "Ex.: Alimentação"}
          required
          minLength={2}
          maxLength={80}
          autoFocus
        />
      </label>
      <div className="modal-acoes">
        <button type="button" className="botao secundario" onClick={aoCancelar} disabled={salvando}>
          Cancelar
        </button>
        <button type="submit" className="botao primario" disabled={salvando}>
          {salvando ? "Salvando…" : categoria ? "Salvar alterações" : "Criar categoria"}
        </button>
      </div>
    </form>
  );
}

export default function CategoriasPage() {
  const toast = useToast();
  const [categorias, setCategorias] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState(null);
  const [revisao, setRevisao] = useState(0);
  const [formulario, setFormulario] = useState(null);
  const [exclusao, setExclusao] = useState(null);
  const [criandoSugestoes, setCriandoSugestoes] = useState(false);

  useEffect(() => {
    const controle = new AbortController();
    setCarregando(true);
    setErro(null);
    listarCategorias(undefined, controle.signal)
      .then((lista) => setCategorias(lista))
      .catch((erro) => {
        if (!controle.signal.aborted) setErro(erro.message);
      })
      .finally(() => {
        if (!controle.signal.aborted) setCarregando(false);
      });
    return () => controle.abort();
  }, [revisao]);

  async function salvar(dados) {
    if (formulario.categoria) {
      await atualizarCategoria(formulario.categoria.id, { nome: dados.nome });
      toast("Categoria atualizada.");
    } else {
      await criarCategoria(dados);
      toast("Categoria criada.");
    }
    setFormulario(null);
    setRevisao((valor) => valor + 1);
  }

  async function confirmarExclusao() {
    try {
      await excluirCategoria(exclusao.id);
      setCategorias((atuais) => atuais.filter((categoria) => categoria.id !== exclusao.id));
      toast("Categoria excluída.");
      setRevisao((valor) => valor + 1);
    } catch (erro) {
      toast(erro.message, "erro");
    } finally {
      setExclusao(null);
    }
  }

  async function criarSugeridas() {
    setCriandoSugestoes(true);
    try {
      for (const sugestao of CATEGORIAS_SUGERIDAS) {
        await criarCategoria(sugestao);
      }
      toast("Categorias sugeridas criadas. Agora registre suas transações.");
    } catch (erro) {
      toast(erro.message, "erro");
    } finally {
      setCriandoSugestoes(false);
      setRevisao((valor) => valor + 1);
    }
  }

  return (
    <div className="pagina">
      <header className="cabecalho">
        <div>
          <p className="sobretitulo">Organização</p>
          <h1>Categorias</h1>
        </div>
        <button type="button" className="botao primario" onClick={() => setFormulario({ categoria: null, tipo: "DESPESA" })}>
          <Plus size={18} /> Nova categoria
        </button>
      </header>

      {erro && (
        <p className="alerta" role="alert">
          {erro}
        </p>
      )}

      {!carregando && categorias.length === 0 && !erro ? (
        <section className="cartao entrar">
          <EmptyState
            icone={Tags}
            titulo="Crie suas primeiras categorias"
            acao={
              <button type="button" className="botao primario" onClick={criarSugeridas} disabled={criandoSugestoes}>
                <Sparkles size={18} /> {criandoSugestoes ? "Criando…" : "Usar categorias sugeridas"}
              </button>
            }
          >
            Elas definem se cada lançamento é receita ou despesa. Comece com uma lista pronta e ajuste depois.
          </EmptyState>
        </section>
      ) : (
        <div className="grade-categorias">
          {GRUPOS.map(({ tipo, titulo, descricao }, indice) => {
            const doGrupo = categorias.filter((categoria) => categoria.tipo === tipo);
            return (
              <section
                key={tipo}
                className="cartao entrar"
                style={{ "--ordem": indice }}
                aria-labelledby={`grupo-${tipo}`}
              >
                <header className="cartao-cabecalho">
                  <div>
                    <h2 id={`grupo-${tipo}`}>
                      {titulo} <span className="contador">{carregando ? "…" : doGrupo.length}</span>
                    </h2>
                    <p>{descricao}</p>
                  </div>
                  <button
                    type="button"
                    className="botao-icone"
                    onClick={() => setFormulario({ categoria: null, tipo })}
                    aria-label={`Nova categoria de ${titulo.toLowerCase()}`}
                    title="Adicionar"
                  >
                    <Plus size={18} />
                  </button>
                </header>
                {carregando ? (
                  <div className="lista-skeleton">
                    {[0, 1, 2].map((i) => (
                      <div key={i} className="skeleton" style={{ height: 48, borderRadius: 14 }} />
                    ))}
                  </div>
                ) : doGrupo.length === 0 ? (
                  <p className="nota">Nenhuma categoria de {titulo.toLowerCase()} ainda.</p>
                ) : (
                  <ul className="lista-categorias">
                    {doGrupo.map((categoria) => (
                      <li key={categoria.id}>
                        <CategoryIcon nome={categoria.nome} tipo={categoria.tipo} />
                        <strong>{categoria.nome}</strong>
                        <div className="movimento-acoes">
                          <button
                            type="button"
                            className="botao-icone"
                            onClick={() => setFormulario({ categoria, tipo })}
                            aria-label={`Editar ${categoria.nome}`}
                            title="Editar"
                          >
                            <Pencil size={16} />
                          </button>
                          <button
                            type="button"
                            className="botao-icone perigo"
                            onClick={() => setExclusao(categoria)}
                            aria-label={`Excluir ${categoria.nome}`}
                            title="Excluir"
                          >
                            <Trash2 size={16} />
                          </button>
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            );
          })}
        </div>
      )}

      <Modal
        aberto={formulario !== null}
        titulo={formulario?.categoria ? "Editar categoria" : "Nova categoria"}
        aoFechar={() => setFormulario(null)}
        largura={420}
      >
        {formulario && (
          <CategoriaForm
            key={formulario.categoria?.id ?? formulario.tipo}
            categoria={formulario.categoria}
            tipoInicial={formulario.tipo}
            aoSalvar={salvar}
            aoCancelar={() => setFormulario(null)}
          />
        )}
      </Modal>

      <ConfirmDialog
        aberto={exclusao !== null}
        titulo="Excluir categoria?"
        mensagem={
          exclusao
            ? `“${exclusao.nome}” será removida. Categorias com transações vinculadas não podem ser excluídas.`
            : ""
        }
        aoConfirmar={confirmarExclusao}
        aoFechar={() => setExclusao(null)}
      />
    </div>
  );
}
