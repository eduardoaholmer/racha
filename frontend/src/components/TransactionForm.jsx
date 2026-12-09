import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { hojeISO, lerValor, mesAtual, valorParaCampo } from "../lib/format";
import { SegmentedControl } from "./ui/SegmentedControl";

const TIPOS = [
  { valor: "DESPESA", rotulo: "Despesa" },
  { valor: "RECEITA", rotulo: "Receita" },
];

function dataInicial(periodo) {
  return periodo === mesAtual() ? hojeISO() : `${periodo}-01`;
}

/** Formulário de criação e edição. O tipo só filtra as categorias: a API o deriva da categoria. */
export function TransactionForm({ transacao, categorias, periodo, aoSalvar, aoCancelar }) {
  const [tipo, setTipo] = useState(transacao?.tipo ?? "DESPESA");
  const [descricao, setDescricao] = useState(transacao?.descricao ?? "");
  const [valor, setValor] = useState(transacao ? valorParaCampo(transacao.valor) : "");
  const [data, setData] = useState(transacao?.data ?? dataInicial(periodo));
  const [categoriaId, setCategoriaId] = useState(transacao ? String(transacao.categoria.id) : "");
  const [erro, setErro] = useState(null);
  const [salvando, setSalvando] = useState(false);

  const opcoes = useMemo(() => categorias.filter((categoria) => categoria.tipo === tipo), [categorias, tipo]);

  function mudarTipo(novoTipo) {
    setTipo(novoTipo);
    setCategoriaId("");
  }

  async function handleSubmit(evento) {
    evento.preventDefault();
    const valorDecimal = lerValor(valor);
    if (!valorDecimal) {
      setErro("Informe um valor maior que zero, por exemplo 1.234,56.");
      return;
    }
    setErro(null);
    setSalvando(true);
    try {
      await aoSalvar({
        descricao: descricao.trim(),
        valor: valorDecimal,
        data,
        categoria_id: Number(categoriaId),
      });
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
      <SegmentedControl opcoes={TIPOS} valor={tipo} aoMudar={mudarTipo} rotulo="Tipo de transação" />

      <label className="campo">
        <span>Descrição</span>
        <input
          value={descricao}
          onChange={(e) => setDescricao(e.target.value)}
          placeholder={tipo === "RECEITA" ? "Ex.: Salário de dezembro" : "Ex.: Compras do mês"}
          required
          minLength={2}
          maxLength={255}
          autoFocus
        />
      </label>

      <div className="campos-lado-a-lado">
        <label className="campo">
          <span>Valor</span>
          <div className="campo-moeda">
            <span aria-hidden="true">R$</span>
            <input
              inputMode="decimal"
              value={valor}
              onChange={(e) => setValor(e.target.value)}
              placeholder="0,00"
              required
              aria-label="Valor em reais"
            />
          </div>
        </label>
        <label className="campo">
          <span>Data</span>
          <input type="date" value={data} onChange={(e) => setData(e.target.value)} required />
        </label>
      </div>

      <label className="campo">
        <span>Categoria</span>
        <select value={categoriaId} onChange={(e) => setCategoriaId(e.target.value)} required>
          <option value="" disabled>
            {opcoes.length ? "Selecione" : "Nenhuma categoria deste tipo"}
          </option>
          {opcoes.map((categoria) => (
            <option key={categoria.id} value={categoria.id}>
              {categoria.nome}
            </option>
          ))}
        </select>
        {opcoes.length === 0 && (
          <small>
            <Link to="/categorias">Crie uma categoria de {tipo === "RECEITA" ? "receita" : "despesa"}</Link> para
            continuar.
          </small>
        )}
      </label>

      <div className="modal-acoes">
        <button type="button" className="botao secundario" onClick={aoCancelar} disabled={salvando}>
          Cancelar
        </button>
        <button type="submit" className="botao primario" disabled={salvando || opcoes.length === 0}>
          {salvando ? "Salvando…" : transacao ? "Salvar alterações" : "Adicionar transação"}
        </button>
      </div>
    </form>
  );
}
