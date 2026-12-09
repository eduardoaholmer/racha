import { Plus } from "lucide-react";
import { useState } from "react";
import { atualizarUsuario } from "../api/auth";
import { excluirTransacao, listarTransacoes } from "../api/transacoes";
import { FormContaFixa, FormLancamento } from "../components/AdicionarModal";
import { Card, EstadoCard } from "../components/ui/Card";
import { BotaoExcluir, CabecalhoPagina, Modal } from "../components/ui/Controles";
import { useAuth } from "../context/AuthContext";
import { useMes } from "../context/MesContext";
import { formatarData, formatarMoeda, mesParaTexto } from "../lib/formato";
import { avisarAlteracao, useDados } from "../lib/useDados";
import { TabelaContasFixas } from "./ContasDaCasaPage";

function OrcamentoDiaADia() {
  const { usuario, recarregar } = useAuth();
  const [valor, setValor] = useState(usuario.orcamento_dia_a_dia);
  const [salvo, setSalvo] = useState(false);

  async function salvar(e) {
    e.preventDefault();
    await atualizarUsuario({ nome: usuario.nome, orcamento_dia_a_dia: valor || "0" });
    await recarregar();
    avisarAlteracao();
    setSalvo(true);
    setTimeout(() => setSalvo(false), 2000);
  }

  return (
    <Card>
      <h2 className="card-titulo">Orçamento do dia a dia</h2>
      <p className="rotulo" style={{ lineHeight: 1.5 }}>
        Quanto você costuma gastar por mês com mercado, transporte e afins. O saldo previsto desconta esse valor desde o
        começo do mês, ou o que você já gastou, se for maior.
      </p>
      <form style={{ display: "flex", gap: 10, alignItems: "flex-end", flexWrap: "wrap" }} onSubmit={salvar}>
        <label className="campo" style={{ flex: "1 1 180px" }}>
          Valor mensal
          <input type="number" min="0" step="0.01" value={valor} onChange={(e) => setValor(e.target.value)} />
        </label>
        <button type="submit" className="btn btn-primario">{salvo ? "Salvo" : "Salvar"}</button>
      </form>
    </Card>
  );
}

function EntradasDoMes() {
  const { mes } = useMes();
  const lista = useDados(() => listarTransacoes({ mes, tipo: "RECEITA" }), [mes]);
  const { mes: nomeMes } = mesParaTexto(mes);
  return (
    <Card>
      <h2 className="card-titulo">Entradas de {nomeMes.toLowerCase()}</h2>
      <EstadoCard {...lista} />
      {lista.dados &&
        (lista.dados.length === 0 ? (
          <p className="vazio">Nenhuma entrada neste mês.</p>
        ) : (
          <table className="linhas">
            <tbody>
              {lista.dados.map((t) => (
                <tr key={t.id}>
                  <th scope="row">
                    {t.descricao}
                    <span className="linha-sub" style={{ display: "block" }}>
                      {formatarData(t.data)} · {t.categoria.nome}
                      {t.recorrencia_id ? " · fixa" : ""}
                    </span>
                  </th>
                  <td>
                    <div className="acoes" style={{ alignItems: "center" }}>
                      <span className="num receita">{formatarMoeda(t.valor)}</span>
                      <BotaoExcluir
                        rotulo="Remover"
                        aoConfirmar={async () => {
                          await excluirTransacao(t.id);
                          avisarAlteracao();
                        }}
                      />
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ))}
    </Card>
  );
}

export function NossaRendaPage() {
  const [modal, setModal] = useState(null);
  const fechar = () => setModal(null);
  return (
    <>
      <CabecalhoPagina titulo="Nossa renda" subtitulo="Salário e outras entradas. Seu parceiro vê só o total do mês.">
        <button type="button" className="btn" onClick={() => setModal("avulsa")}>
          <Plus size={16} aria-hidden="true" /> Entrada avulsa
        </button>
        <button type="button" className="btn btn-primario" onClick={() => setModal("fixa")}>
          <Plus size={16} aria-hidden="true" /> Renda fixa
        </button>
      </CabecalhoPagina>
      <div className="grade-2" style={{ alignItems: "start" }}>
        <EntradasDoMes />
        <OrcamentoDiaADia />
      </div>
      <TabelaContasFixas tipo="RECEITA" titulo="Rendas fixas" vazio="Cadastre seu salário como renda fixa para ele entrar todo mês." />
      {modal === "fixa" && (
        <Modal titulo="Nova renda fixa" aoFechar={fechar}>
          <FormContaFixa tipoPadrao="RECEITA" aoSalvar={fechar} aoCancelar={fechar} />
        </Modal>
      )}
      {modal === "avulsa" && (
        <Modal titulo="Entrada avulsa" aoFechar={fechar}>
          <FormLancamento modo="receita" aoSalvar={fechar} aoCancelar={fechar} />
        </Modal>
      )}
    </>
  );
}
