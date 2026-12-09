import { Plus } from "lucide-react";
import { useState } from "react";
import { atualizarCartao, criarCartao, excluirCartao, obterResumoCartoes } from "../api/cartoes";
import { CartaoVisual } from "../components/CartaoVisual";
import { FaturaModal } from "../components/FaturaModal";
import { Card, EstadoCard } from "../components/ui/Card";
import { BotaoExcluir, CabecalhoPagina, Modal } from "../components/ui/Controles";
import { useAuth } from "../context/AuthContext";
import { useMes } from "../context/MesContext";
import { formatarMoeda, mesAbreviado } from "../lib/formato";
import { avisarAlteracao, useDados } from "../lib/useDados";

const CORES = ["#1b1d23", "#4f46e5", "#0f766e", "#7c3aed", "#ea580c", "#be123c"];

function FormCartao({ inicial, aoFechar }) {
  const { lar } = useAuth();
  const [f, setF] = useState({
    nome: inicial?.nome ?? "",
    cor: inicial?.cor ?? CORES[0],
    limite: inicial?.limite ?? "",
    dia_fechamento: inicial?.dia_fechamento ?? 25,
    dia_vencimento: inicial?.dia_vencimento ?? 5,
    da_casa: inicial?.da_casa ?? false,
  });
  const [erro, setErro] = useState(null);
  const mudar = (c) => (e) => setF({ ...f, [c]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

  async function salvar(e) {
    e.preventDefault();
    setErro(null);
    const corpo = { ...f, dia_fechamento: Number(f.dia_fechamento), dia_vencimento: Number(f.dia_vencimento) };
    try {
      if (inicial) await atualizarCartao(inicial.id, corpo);
      else await criarCartao(corpo);
      avisarAlteracao();
      aoFechar();
    } catch (err) {
      setErro(err.message);
    }
  }

  return (
    <Modal titulo={inicial ? "Editar cartão" : "Novo cartão"} aoFechar={aoFechar}>
      <form className="pilha" style={{ gap: 16 }} onSubmit={salvar}>
        {erro && <p className="mensagem-erro">{erro}</p>}
        <div className="form-grade">
          <label className="campo" style={{ gridColumn: "1 / -1" }}>
            Nome
            <input value={f.nome} onChange={mudar("nome")} required minLength={2} maxLength={60} placeholder="Ex.: Cartão principal" />
          </label>
          <label className="campo">
            Limite
            <input type="number" min="0" step="0.01" value={f.limite} onChange={mudar("limite")} required />
          </label>
          <label className="campo">
            Dia do fechamento
            <input type="number" min="1" max="31" value={f.dia_fechamento} onChange={mudar("dia_fechamento")} required />
          </label>
          <label className="campo">
            Dia do vencimento
            <input type="number" min="1" max="31" value={f.dia_vencimento} onChange={mudar("dia_vencimento")} required />
          </label>
        </div>
        <fieldset className="campo" style={{ border: 0, padding: 0, margin: 0 }}>
          <legend style={{ marginBottom: 6 }}>Cor</legend>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            {CORES.map((cor) => (
              <button
                key={cor}
                type="button"
                aria-label={`Cor ${cor}`}
                aria-pressed={f.cor === cor}
                onClick={() => setF({ ...f, cor })}
                style={{
                  width: 44, height: 44, borderRadius: 12, background: cor, cursor: "pointer",
                  border: f.cor === cor ? "3px solid var(--text)" : "1px solid var(--border)",
                }}
              />
            ))}
          </div>
        </fieldset>
        {lar && (
          <label className="campo campo-check">
            <input type="checkbox" checked={f.da_casa} onChange={mudar("da_casa")} />
            Cartão da casa (os dois veem e lançam compras)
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

export function CartoesPage() {
  const { mes } = useMes();
  const { usuario } = useAuth();
  const resumo = useDados(() => obterResumoCartoes(mes), [mes]);
  const [form, setForm] = useState(null); // null | "novo" | cartão
  const [fatura, setFatura] = useState(null); // { cartao, fatura }

  return (
    <>
      <CabecalhoPagina titulo="Cartões" subtitulo="A fatura é a soma das compras entre um fechamento e outro.">
        <button type="button" className="btn btn-primario" onClick={() => setForm("novo")}>
          <Plus size={16} aria-hidden="true" /> Novo cartão
        </button>
      </CabecalhoPagina>
      <EstadoCard {...resumo} />
      {resumo.dados?.cartoes.length === 0 && (
        <Card>
          <p className="vazio">Nenhum cartão ainda. Cadastre um para lançar compras e parcelas.</p>
        </Card>
      )}
      <div className="grade-2">
        {resumo.dados?.cartoes.map((c) => (
          <Card key={c.id}>
            <div style={{ display: "flex", gap: 20, flexWrap: "wrap" }}>
              <CartaoVisual cartao={c} />
              <div className="pilha" style={{ gap: 8, flex: "1 1 160px" }}>
                <span className="rotulo">
                  Fecha dia {c.dia_fechamento} · vence dia {c.dia_vencimento}
                </span>
                <span className="rotulo">Limite {formatarMoeda(c.limite)}</span>
                <span className="rotulo">
                  Titular: {c.titular}
                  {c.da_casa ? " · da casa" : ""}
                </span>
              </div>
            </div>
            <div className="faturas-prox-grade">
              {c.proximas.map((f) => (
                <button
                  key={f.competencia}
                  type="button"
                  className="fatura-mes"
                  style={{ height: 84 }}
                  onClick={() => setFatura({ cartao: c, fatura: f })}
                >
                  <span className="fatura-mes-nome">{mesAbreviado(f.competencia, mes)}</span>
                  <span className="fatura-mes-valor">{formatarMoeda(f.valor)}</span>
                  <span className="linha-sub">{f.status}</span>
                </button>
              ))}
            </div>
            {c.usuario_id === usuario.id && (
              <div className="acoes" style={{ justifyContent: "flex-start" }}>
                <button type="button" className="btn btn-p" onClick={() => setForm(c)}>Editar</button>
                <BotaoExcluir
                  aoConfirmar={async () => {
                    await excluirCartao(c.id);
                    avisarAlteracao();
                  }}
                />
              </div>
            )}
          </Card>
        ))}
      </div>
      {form && <FormCartao inicial={form === "novo" ? null : form} aoFechar={() => setForm(null)} />}
      {fatura && <FaturaModal cartao={fatura.cartao} fatura={fatura.fatura} aoFechar={() => setFatura(null)} />}
    </>
  );
}
