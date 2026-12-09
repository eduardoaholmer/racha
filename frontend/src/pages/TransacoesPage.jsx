import { useEffect, useState } from "react";
import { listarCategorias } from "../api/categorias";
import {
  atualizarTransacao,
  criarTransacao,
  excluirTransacao,
  listarTransacoes,
} from "../api/transacoes";

function mesAtual() {
  const hoje = new Date();
  return `${hoje.getFullYear()}-${String(hoje.getMonth() + 1).padStart(2, "0")}`;
}

const FORM_VAZIO = { descricao: "", valor: "", data: "", categoria_id: "" };

function SkeletonLinhas({ colunas, quantidade = 6 }) {
  return Array.from({ length: quantidade }, (_, i) => (
    <tr key={i}>
      {Array.from({ length: colunas }, (_, j) => (
        <td key={j}>
          <div className="skeleton skeleton-linha" style={{ width: j === 1 ? "75%" : "55%" }} />
        </td>
      ))}
    </tr>
  ));
}

export function TransacoesPage() {
  const [transacoes, setTransacoes] = useState([]);
  const [categorias, setCategorias] = useState([]);
  const [mesFiltro, setMesFiltro] = useState(mesAtual());
  const [form, setForm] = useState(FORM_VAZIO);
  const [editandoId, setEditandoId] = useState(null);
  const [erro, setErro] = useState(null);
  const [carregando, setCarregando] = useState(true);

  const [revisao, setRevisao] = useState(0);
  const [salvando, setSalvando] = useState(false);

  useEffect(() => {
    const controle = new AbortController();
    const { signal } = controle;
    const [ano, mes] = mesFiltro.split("-").map(Number);

    async function carregar() {
      setCarregando(true);
      setErro(null);
      try {
        const [transacoesRes, categoriasRes] = await Promise.all([
          listarTransacoes({ ano, mes }, signal),
          listarCategorias(undefined, signal),
        ]);
        if (signal.aborted) return;
        setTransacoes(transacoesRes);
        setCategorias(categoriasRes);
      } catch (erro) {
        if (!signal.aborted) setErro(erro.message);
      } finally {
        if (!signal.aborted) setCarregando(false);
      }
    }

    carregar();
    return () => controle.abort();
  }, [mesFiltro, revisao]);

  function iniciarEdicao(transacao) {
    setEditandoId(transacao.id);
    setForm({
      descricao: transacao.descricao,
      valor: transacao.valor,
      data: transacao.data,
      categoria_id: String(transacao.categoria.id),
    });
  }

  function cancelarEdicao() {
    setEditandoId(null);
    setForm(FORM_VAZIO);
  }

  async function handleSubmit(evento) {
    evento.preventDefault();
    setSalvando(true);
    setErro(null);
    const dados = {
      descricao: form.descricao,
      valor: form.valor,
      data: form.data,
      categoria_id: Number(form.categoria_id),
    };
    try {
      if (editandoId) {
        await atualizarTransacao(editandoId, dados);
      } else {
        await criarTransacao(dados);
      }
      cancelarEdicao();
      setRevisao((valor) => valor + 1);
    } catch (erro) {
      setErro(erro.message);
    } finally {
      setSalvando(false);
    }
  }

  async function handleExcluir(id) {
    setSalvando(true);
    setErro(null);
    try {
      await excluirTransacao(id);
      setRevisao((valor) => valor + 1);
    } catch (erro) {
      setErro(erro.message);
    } finally {
      setSalvando(false);
    }
  }

  return (
    <div className="pagina">
      <div className="cabecalho-pagina">
        <h1>Transações</h1>
        <label className="filtro-mes">
          Mês
          <input type="month" value={mesFiltro} onChange={(e) => setMesFiltro(e.target.value)} />
        </label>
      </div>

      <form className="card" onSubmit={handleSubmit}>
        <div className="form-grid">
          <label>
            Descrição
            <input
              value={form.descricao}
              onChange={(e) => setForm({ ...form, descricao: e.target.value })}
              required
              minLength={2}
              placeholder="Ex: Aluguel"
            />
          </label>
          <label>
            Valor (R$)
            <input
              type="number"
              step="0.01"
              min="0.01"
              value={form.valor}
              onChange={(e) => setForm({ ...form, valor: e.target.value })}
              required
              placeholder="0,00"
            />
          </label>
          <label>
            Data
            <input
              type="date"
              value={form.data}
              onChange={(e) => setForm({ ...form, data: e.target.value })}
              required
            />
          </label>
          <label>
            Categoria
            <select
              value={form.categoria_id}
              onChange={(e) => setForm({ ...form, categoria_id: e.target.value })}
              required
            >
              <option value="" disabled>Selecione</option>
              {categorias.map((categoria) => (
                <option key={categoria.id} value={categoria.id}>
                  {categoria.nome} ({categoria.tipo === "RECEITA" ? "Receita" : "Despesa"})
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="form-acoes">
          <button type="submit" disabled={salvando || carregando}>
            {salvando ? "Aguarde..." : editandoId ? "Salvar alterações" : "Adicionar"}
          </button>
          {editandoId && (
            <button type="button" className="secundario" onClick={cancelarEdicao}>
              Cancelar
            </button>
          )}
        </div>
      </form>

      {erro && <p className="mensagem-erro" role="alert">{erro}</p>}

      <div className="card" style={{ marginBottom: 0 }}>
        <table className="tabela">
          <thead>
            <tr>
              <th>Data</th>
              <th>Descrição</th>
              <th>Categoria</th>
              <th>Valor</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {carregando ? (
              <SkeletonLinhas colunas={5} quantidade={6} />
            ) : transacoes.length === 0 ? (
              <tr className="tabela-vazia">
                <td colSpan={5}>Nenhuma transação neste mês.</td>
              </tr>
            ) : (
              transacoes.map((transacao) => (
                <tr key={transacao.id}>
                  <td>{transacao.data.split("-").reverse().join("/")}</td>
                  <td>{transacao.descricao}</td>
                  <td>
                    {transacao.categoria.nome}{" "}
                    <span className={`badge badge-${transacao.tipo.toLowerCase()}`}>
                      {transacao.tipo === "RECEITA" ? "Receita" : "Despesa"}
                    </span>
                  </td>
                  <td className={transacao.tipo === "RECEITA" ? "valor-receita" : "valor-despesa"}>
                    {transacao.tipo === "RECEITA" ? "+" : "−"} R$ {Number(transacao.valor).toFixed(2)}
                  </td>
                  <td className="acoes">
                    <button className="link" disabled={salvando} onClick={() => iniciarEdicao(transacao)}>
                      Editar
                    </button>
                    <button className="link perigo" disabled={salvando} onClick={() => handleExcluir(transacao.id)}>
                      Excluir
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
