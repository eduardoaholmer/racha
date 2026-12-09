import { Plus } from "lucide-react";
import { useState } from "react";
import { atualizarCategoria, criarCategoria, excluirCategoria, listarCategorias } from "../api/categorias";
import { Card, EstadoCard } from "../components/ui/Card";
import { BotaoExcluir, CabecalhoPagina, Modal } from "../components/ui/Controles";
import { ICONES, IconeCategoria } from "../components/ui/Icone";
import { useAuth } from "../context/AuthContext";
import { avisarAlteracao, useDados } from "../lib/useDados";

const PAPEIS = {
  NENHUM: { rotulo: "Comum", ajuda: "" },
  MORADIA: { rotulo: "Moradia", ajuda: "Entra no card Moradia (aluguel, condomínio, luz…)." },
  RESERVA: { rotulo: "Reserva", ajuda: "Despesa paga aqui é dinheiro guardado; receita é resgate." },
};

function FormCategoria({ inicial, aoFechar }) {
  const { lar } = useAuth();
  const [f, setF] = useState({
    nome: inicial?.nome ?? "",
    tipo: inicial?.tipo ?? "DESPESA",
    papel: inicial?.papel ?? "NENHUM",
    icone: inicial?.icone ?? "",
    da_casa: inicial?.da_casa ?? false,
  });
  const [erro, setErro] = useState(null);
  const mudar = (c) => (e) => setF({ ...f, [c]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

  async function salvar(e) {
    e.preventDefault();
    setErro(null);
    const corpo = { ...f, icone: f.icone || null };
    try {
      if (inicial) await atualizarCategoria(inicial.id, { nome: corpo.nome, papel: corpo.papel, icone: corpo.icone });
      else await criarCategoria(corpo);
      avisarAlteracao();
      aoFechar();
    } catch (err) {
      setErro(err.message);
    }
  }

  return (
    <Modal titulo={inicial ? "Editar categoria" : "Nova categoria"} aoFechar={aoFechar}>
      <form className="pilha" style={{ gap: 16 }} onSubmit={salvar}>
        {erro && <p className="mensagem-erro">{erro}</p>}
        <div className="form-grade">
          <label className="campo">
            Nome
            <input value={f.nome} onChange={mudar("nome")} required minLength={2} maxLength={80} />
          </label>
          <label className="campo">
            Tipo
            <select value={f.tipo} onChange={mudar("tipo")} disabled={Boolean(inicial)}>
              <option value="DESPESA">Despesa</option>
              <option value="RECEITA">Receita</option>
            </select>
          </label>
          <label className="campo">
            Papel
            <select value={f.papel} onChange={mudar("papel")}>
              {Object.entries(PAPEIS).map(([v, p]) => (
                <option key={v} value={v}>
                  {p.rotulo}
                </option>
              ))}
            </select>
            {PAPEIS[f.papel].ajuda && <span className="campo-ajuda">{PAPEIS[f.papel].ajuda}</span>}
          </label>
          <label className="campo">
            Ícone
            <select value={f.icone} onChange={mudar("icone")}>
              <option value="">Nenhum</option>
              {Object.entries(ICONES).map(([v, i]) => (
                <option key={v} value={v}>
                  {i.nome}
                </option>
              ))}
            </select>
          </label>
        </div>
        {lar && !inicial && (
          <label className="campo campo-check">
            <input type="checkbox" checked={f.da_casa} onChange={mudar("da_casa")} />
            Categoria da casa (os dois usam)
          </label>
        )}
        <div className="form-acoes">
          <button type="button" className="btn" onClick={aoFechar}>Cancelar</button>
          <button type="submit" className="btn btn-primario">Salvar</button>
        </div>
      </form>
    </Modal>
  );
}

export function CategoriasPage() {
  const lista = useDados(() => listarCategorias(), []);
  const [form, setForm] = useState(null);

  return (
    <>
      <CabecalhoPagina titulo="Categorias" subtitulo="O papel diz se a categoria conta como moradia ou reserva.">
        <button type="button" className="btn btn-primario" onClick={() => setForm("nova")}>
          <Plus size={16} aria-hidden="true" /> Nova categoria
        </button>
      </CabecalhoPagina>
      <Card>
        <EstadoCard {...lista} />
        {lista.dados &&
          (lista.dados.length === 0 ? (
            <p className="vazio">Nenhuma categoria. Comece por Salário (receita), Moradia e Mercado (despesas).</p>
          ) : (
            <div className="tabela-caixa">
              <table className="tabela">
                <thead>
                  <tr>
                    <th>Categoria</th>
                    <th>Tipo</th>
                    <th>Papel</th>
                    <th className="dir">Ações</th>
                  </tr>
                </thead>
                <tbody>
                  {lista.dados.map((c) => (
                    <tr key={c.id}>
                      <td>
                        <span className="item-icone">
                          <span className="icone-quadrado">
                            <IconeCategoria nome={c.icone} />
                          </span>
                          <span style={{ fontWeight: 600 }}>{c.nome}</span>
                          {c.da_casa && <span className="pilula pilula-p pilula-neutra">casa</span>}
                        </span>
                      </td>
                      <td className={c.tipo === "RECEITA" ? "receita" : undefined}>{c.tipo === "RECEITA" ? "Receita" : "Despesa"}</td>
                      <td>{PAPEIS[c.papel].rotulo}</td>
                      <td>
                        <div className="acoes">
                          <button type="button" className="btn btn-p btn-fantasma" onClick={() => setForm(c)}>
                            Editar
                          </button>
                          <BotaoExcluir
                            aoConfirmar={async () => {
                              await excluirCategoria(c.id);
                              avisarAlteracao();
                            }}
                          />
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ))}
      </Card>
      {form && <FormCategoria inicial={form === "nova" ? null : form} aoFechar={() => setForm(null)} />}
    </>
  );
}
