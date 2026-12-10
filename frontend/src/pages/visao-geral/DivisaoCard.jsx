import { Check, Scale, UserPlus } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { obterDivisao, registrarAcerto } from "../../api/painel";
import { Card, EstadoCard, IconeCirculo } from "../../components/ui/Card";
import { Avatar } from "../../components/ui/Controles";
import { Valor } from "../../components/ui/Valor";
import { useAuth } from "../../context/AuthContext";
import { useMes } from "../../context/MesContext";
import { textoSobre } from "../../lib/cores";
import { formatarMoeda, formatarPct } from "../../lib/formato";
import { avisarAlteracao, useDados } from "../../lib/useDados";

const MAX_LINHAS = 7;

function SemParceiro() {
  return (
    <Card reserva={620}>
      <div className="card-cab">
        <h2 className="card-titulo">Divisão da casa</h2>
        <IconeCirculo icone={Scale} />
      </div>
      <p className="rotulo" style={{ lineHeight: 1.5 }}>
        Convide quem mora com você para dividir as contas da casa. Cada um tem o próprio login e as contas pessoais
        continuam só suas.
      </p>
      <Link className="btn btn-primario" to="/casa" style={{ alignSelf: "flex-start", textDecoration: "none" }}>
        <UserPlus size={16} aria-hidden="true" /> Convidar
      </Link>
    </Card>
  );
}

function Divisao() {
  const { mes } = useMes();
  const { dados, erro, carregando, recarregar } = useDados(() => obterDivisao(mes), [mes]);
  const [acertando, setAcertando] = useState(false);

  async function marcarFeito() {
    setAcertando(true);
    try {
      await registrarAcerto(mes);
      avisarAlteracao();
    } finally {
      setAcertando(false);
    }
  }

  const [eu, parceiro] = dados?.membros ?? [];
  const porId = Object.fromEntries((dados?.membros ?? []).map((m) => [m.usuario_id, m]));
  const total = Number(dados?.total ?? 0);
  const marcaJusta = total > 0 && eu ? (Number(eu.parte_justa) / total) * 100 : 50;
  const pendente = dados?.pendente;

  return (
    <Card reserva={620}>
      <div className="card-cab">
        <div className="card-cab-texto">
          <h2 className="card-titulo">Divisão da casa</h2>
          {dados && (
            <div className="pilha">
              <span className="rotulo">Total das contas</span>
              <Valor valor={dados.total} />
            </div>
          )}
        </div>
        <IconeCirculo icone={Scale} />
      </div>

      <EstadoCard carregando={carregando} erro={erro} recarregar={recarregar} />

      {dados && (
        <>
          <div className="pilha" style={{ gap: 10 }}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
              <div className="pilha" style={{ gap: 4 }}>
                <span className="legenda-rotulo">
                  <span className="bolinha" style={{ background: eu.cor }} />
                  Você paga
                </span>
                <span className="legenda-valor num">{formatarMoeda(eu.pago)}</span>
              </div>
              <div className="pilha" style={{ gap: 4, alignItems: "flex-end" }}>
                <span className="legenda-rotulo">
                  {parceiro.nome} paga
                  <span className="bolinha" style={{ background: parceiro.cor }} />
                </span>
                <span className="legenda-valor num">{formatarMoeda(parceiro.pago)}</span>
              </div>
            </div>
            <div
              className="barra-divisao"
              role="img"
              aria-label={`Você paga ${formatarPct(eu.pct_pago, 1)} e ${parceiro.nome} paga ${formatarPct(parceiro.pct_pago, 1)}; a linha escura marca a parte justa de cada um`}
            >
              {total === 0 ? (
                <div style={{ flex: 1, background: "var(--trilho)", borderRadius: 8 }} />
              ) : (
                <>
                  {Number(eu.pago) > 0 && (
                    <div className="lado-a" style={{ flex: `${eu.pago} 1 0`, background: eu.cor, color: textoSobre(eu.cor) }}>
                      {formatarPct(eu.pct_pago, 1)}
                    </div>
                  )}
                  {Number(parceiro.pago) > 0 && (
                    <div
                      className="lado-b"
                      style={{ flex: `${parceiro.pago} 1 0`, background: parceiro.cor, color: textoSobre(parceiro.cor) }}
                    >
                      {formatarPct(parceiro.pct_pago, 1)}
                    </div>
                  )}
                  <div className="marca-justa" style={{ left: `${marcaJusta}%` }} />
                </>
              )}
            </div>
          </div>

          <div className="pilha">
            <h3 className="subtitulo">Quem paga cada conta</h3>
            {dados.linhas.length === 0 ? (
              <p className="rotulo">Nenhuma conta da casa neste mês.</p>
            ) : (
              <table className="linhas">
                <tbody>
                  {dados.linhas.slice(0, MAX_LINHAS).map((l) => (
                    <tr key={l.id}>
                      <th scope="row">
                        <div className="com-marca">
                          <svg role="img" aria-label={`${porId[l.pago_por]?.eu ? "Você" : porId[l.pago_por]?.nome} paga`} width="8" height="8" viewBox="0 0 8 8" style={{ flexShrink: 0 }}>
                            <circle cx="4" cy="4" r="4" fill={porId[l.pago_por]?.cor ?? "var(--faint)"} />
                          </svg>
                          <span>{l.descricao}</span>
                        </div>
                      </th>
                      <td className="num">{formatarMoeda(l.valor)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
            {dados.linhas.length > MAX_LINHAS && (
              <Link className="rotulo" to={`/transacoes?mes=${mes}`}>
                e mais {dados.linhas.length - MAX_LINHAS} contas
              </Link>
            )}
          </div>

          <div className="rodape-card">
            {pendente ? (
              <>
                <div className="avatares" aria-hidden="true">
                  <Avatar nome={porId[pendente.de_usuario].nome} cor={porId[pendente.de_usuario].cor} pequeno />
                  <Avatar nome={porId[pendente.para_usuario].nome} cor={porId[pendente.para_usuario].cor} pequeno />
                </div>
                <p style={{ flex: 1, minWidth: 0, fontSize: 13, lineHeight: 1.4, color: "var(--text-2)" }}>
                  {porId[pendente.de_usuario].eu
                    ? <>Você devolve <strong className="num" style={{ color: "var(--text)" }}>{formatarMoeda(pendente.valor)}</strong> para {parceiro.nome} no Pix</>
                    : <>{parceiro.nome} te devolve <strong className="num" style={{ color: "var(--text)" }}>{formatarMoeda(pendente.valor)}</strong> no Pix</>}
                </p>
                <button type="button" className="btn btn-p" onClick={marcarFeito} disabled={acertando}>
                  Marcar feito
                </button>
              </>
            ) : (
              <p className="legenda-rotulo" style={{ fontSize: 13 }}>
                <Check size={15} color="var(--positivo-texto)" aria-hidden="true" />
                {total === 0 ? "Nada para dividir ainda." : "Tudo acertado neste mês."}
              </p>
            )}
          </div>
        </>
      )}
    </Card>
  );
}

export function DivisaoCard() {
  const { parceiro } = useAuth();
  return parceiro ? <Divisao /> : <SemParceiro />;
}
