import { Plus } from "lucide-react";
import { useState } from "react";
import { excluirRecorrencia, listarRecorrencias } from "../api/recorrencias";
import { FormContaFixa } from "../components/AdicionarModal";
import { Card, EstadoCard } from "../components/ui/Card";
import { BotaoExcluir, CabecalhoPagina, Modal } from "../components/ui/Controles";
import { useMembro } from "../context/AuthContext";
import { formatarMoeda } from "../lib/formato";
import { avisarAlteracao, useDados } from "../lib/useDados";

/** Lista de contas fixas de um tipo; reaproveitada em Nossa renda. */
export function TabelaContasFixas({ tipo, titulo, vazio }) {
  const membro = useMembro();
  const lista = useDados(() => listarRecorrencias(tipo), [tipo]);
  const [editando, setEditando] = useState(null);

  async function excluir(id) {
    await excluirRecorrencia(id);
    avisarAlteracao();
  }

  return (
    <Card>
      <h2 className="card-titulo">{titulo}</h2>
      <EstadoCard {...lista} />
      {lista.dados &&
        (lista.dados.length === 0 ? (
          <p className="vazio">{vazio}</p>
        ) : (
          <div className="tabela-caixa">
            <table className="tabela">
              <thead>
                <tr>
                  <th>Descrição</th>
                  <th>Dia</th>
                  <th>Categoria</th>
                  <th>{tipo === "DESPESA" ? "Quem paga" : "De quem"}</th>
                  <th className="dir">Valor</th>
                  <th className="dir">Ações</th>
                </tr>
              </thead>
              <tbody>
                {lista.dados.map((r) => (
                  <tr key={r.id} style={r.ativa ? undefined : { opacity: 0.55 }}>
                    <td>
                      <strong style={{ fontWeight: 600 }}>{r.descricao}</strong>
                      <div style={{ display: "flex", gap: 6, marginTop: 4, flexWrap: "wrap" }}>
                        {r.da_casa && <span className="pilula pilula-p pilula-neutra">casa</span>}
                        {r.cartao_id && <span className="pilula pilula-p pilula-neutra">no cartão</span>}
                        {r.estimado && <span className="pilula pilula-p pilula-aviso">estimado</span>}
                        {r.destaque && <span className="pilula pilula-p pilula-accent">destaque</span>}
                        {!r.ativa && <span className="pilula pilula-p pilula-neutra">pausada</span>}
                      </div>
                    </td>
                    <td className="num">{String(r.dia_vencimento).padStart(2, "0")}</td>
                    <td>{r.categoria.nome}</td>
                    <td>
                      <span className="legenda-rotulo" style={{ fontSize: 14, color: "var(--text)" }}>
                        <span className="bolinha" style={{ background: membro(r.pago_por ?? r.usuario_id).cor }} />
                        {membro(r.pago_por ?? r.usuario_id).nome}
                      </span>
                    </td>
                    <td className="dir num">{formatarMoeda(r.valor_previsto)}</td>
                    <td>
                      <div className="acoes">
                        <button type="button" className="btn btn-p btn-fantasma" onClick={() => setEditando(r)}>
                          Editar
                        </button>
                        <BotaoExcluir aoConfirmar={() => excluir(r.id)} />
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))}
      {editando && (
        <Modal titulo="Editar conta fixa" aoFechar={() => setEditando(null)}>
          <p className="rotulo">A mudança vale para este mês em diante, nas contas ainda não pagas.</p>
          <FormContaFixa inicial={editando} aoSalvar={() => setEditando(null)} aoCancelar={() => setEditando(null)} />
        </Modal>
      )}
    </Card>
  );
}

export function ContasDaCasaPage() {
  const [nova, setNova] = useState(false);
  return (
    <>
      <CabecalhoPagina titulo="Contas da casa" subtitulo="Contas que se repetem todo mês. Cada mês ganha um lançamento a pagar.">
        <button type="button" className="btn btn-primario" onClick={() => setNova(true)}>
          <Plus size={16} aria-hidden="true" /> Nova conta fixa
        </button>
      </CabecalhoPagina>
      <TabelaContasFixas
        tipo="DESPESA"
        titulo="Contas fixas"
        vazio="Nenhuma conta fixa ainda. Cadastre aluguel, condomínio, luz, internet…"
      />
      {nova && (
        <Modal titulo="Nova conta fixa" aoFechar={() => setNova(false)}>
          <FormContaFixa aoSalvar={() => setNova(false)} aoCancelar={() => setNova(false)} />
        </Modal>
      )}
    </>
  );
}
