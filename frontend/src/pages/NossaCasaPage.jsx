import { Copy, House, UserPlus } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { atualizarLar, atualizarMinhaCor, criarConvite } from "../api/lar";
import { Card, IconeCirculo } from "../components/ui/Card";
import { Avatar, CabecalhoPagina, Segmentado } from "../components/ui/Controles";
import { useAuth } from "../context/AuthContext";
import { avisarAlteracao } from "../lib/useDados";

function Convidar() {
  const [convite, setConvite] = useState(null);
  const [erro, setErro] = useState(null);
  const [copiado, setCopiado] = useState(false);
  const { recarregar } = useAuth();
  const link = convite ? `${window.location.origin}/convite/${convite.codigo}` : "";

  async function gerar() {
    setErro(null);
    try {
      setConvite(await criarConvite());
      await recarregar();
    } catch (e) {
      setErro(e.message);
    }
  }

  async function copiar() {
    try {
      await navigator.clipboard.writeText(link);
      setCopiado(true);
      setTimeout(() => setCopiado(false), 2000);
    } catch {
      setCopiado(false);
    }
  }

  return (
    <Card>
      <div className="card-cab">
        <div className="card-cab-texto">
          <h2 className="card-titulo">Convidar quem mora com você</h2>
          <p className="rotulo" style={{ lineHeight: 1.5 }}>
            A outra pessoa cria a própria conta e entra pelo link. Vocês passam a ver as contas da casa e o total da renda
            de cada um no mês (é o que permite dividir). Gastos pessoais continuam visíveis só para quem lançou.
          </p>
        </div>
        <IconeCirculo icone={UserPlus} />
      </div>
      {erro && <p className="mensagem-erro">{erro}</p>}
      {convite ? (
        <div className="pilha" style={{ gap: 12 }}>
          <span className="rotulo">Código do convite</span>
          <strong className="valor" style={{ fontSize: 32, letterSpacing: "0.12em" }}>{convite.codigo}</strong>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
            <code style={{ fontSize: 13, padding: "8px 10px", background: "var(--soft)", borderRadius: 8, wordBreak: "break-all" }}>
              {link}
            </code>
            <button type="button" className="btn btn-p" onClick={copiar}>
              <Copy size={14} aria-hidden="true" /> {copiado ? "Copiado" : "Copiar link"}
            </button>
          </div>
          <span className="rotulo">Vale por 7 dias e pode ser usado uma vez.</span>
        </div>
      ) : (
        <button type="button" className="btn btn-primario" style={{ alignSelf: "flex-start" }} onClick={gerar}>
          Gerar convite
        </button>
      )}
    </Card>
  );
}

function EntrarComCodigo() {
  const [codigo, setCodigo] = useState("");
  const navigate = useNavigate();
  return (
    <Card>
      <h2 className="card-titulo">Recebeu um convite?</h2>
      <form
        style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "flex-end" }}
        onSubmit={(e) => {
          e.preventDefault();
          navigate(`/convite/${codigo.trim().toUpperCase()}`);
        }}
      >
        <label className="campo" style={{ flex: "1 1 200px" }}>
          Código
          <input value={codigo} onChange={(e) => setCodigo(e.target.value)} required minLength={6} maxLength={16} />
        </label>
        <button type="submit" className="btn">Continuar</button>
      </form>
    </Card>
  );
}

function ConfiguracoesDoLar() {
  const { lar, eu, recarregar } = useAuth();
  const [f, setF] = useState({ nome: lar.nome, regra_divisao: lar.regra_divisao, meta_reserva: lar.meta_reserva ?? "" });
  const [msg, setMsg] = useState(null);

  async function salvar(e) {
    e.preventDefault();
    setMsg(null);
    try {
      await atualizarLar({ ...f, meta_reserva: f.meta_reserva === "" ? null : f.meta_reserva });
      await recarregar();
      avisarAlteracao();
      setMsg({ ok: true, texto: "Salvo." });
    } catch (err) {
      setMsg({ ok: false, texto: err.message });
    }
  }

  async function mudarCor(cor) {
    await atualizarMinhaCor(cor);
    await recarregar();
    avisarAlteracao();
  }

  return (
    <>
      <Card>
        <div className="card-cab">
          <h2 className="card-titulo">Quem mora aqui</h2>
          <IconeCirculo icone={House} />
        </div>
        <ul className="pilha" style={{ listStyle: "none", padding: 0, margin: 0, gap: 12 }}>
          {lar.membros.map((m) => (
            <li key={m.usuario_id} style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <Avatar nome={m.nome} cor={m.cor} />
              <span style={{ flex: 1, fontWeight: 600 }}>
                {m.nome}
                {m.eu && <span className="muted" style={{ fontWeight: 400 }}> (você)</span>}
              </span>
              {m.eu && (
                <label className="campo" style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
                  Sua cor
                  <input
                    type="color"
                    value={eu.cor}
                    onChange={(e) => mudarCor(e.target.value)}
                    style={{ width: 44, padding: 2, minHeight: 36 }}
                  />
                </label>
              )}
            </li>
          ))}
        </ul>
      </Card>
      <Card>
        <h2 className="card-titulo">Como dividimos</h2>
        <form className="pilha" style={{ gap: 16 }} onSubmit={salvar}>
          {msg && <p className={msg.ok ? "pilula pilula-positiva" : "mensagem-erro"}>{msg.texto}</p>}
          <label className="campo">
            Nome da casa
            <input value={f.nome} onChange={(e) => setF({ ...f, nome: e.target.value })} required minLength={2} />
          </label>
          <div className="campo">
            Regra da divisão
            <Segmentado
              rotulo="Regra da divisão"
              valor={f.regra_divisao}
              aoMudar={(v) => setF({ ...f, regra_divisao: v })}
              opcoes={[
                { valor: "METADE", rotulo: "Meio a meio" },
                { valor: "PROPORCIONAL_RENDA", rotulo: "Proporcional à renda" },
              ]}
            />
            <span className="campo-ajuda">
              {f.regra_divisao === "METADE"
                ? "Cada um arca com 50% das contas da casa."
                : "Quem ganha mais arca com uma parte maior, na proporção da renda do mês."}
            </span>
          </div>
          <label className="campo">
            Meta da reserva <span className="campo-ajuda">opcional</span>
            <input
              type="number"
              min="0"
              step="0.01"
              value={f.meta_reserva}
              onChange={(e) => setF({ ...f, meta_reserva: e.target.value })}
            />
          </label>
          <div className="form-acoes">
            <button type="submit" className="btn btn-primario">Salvar</button>
          </div>
        </form>
      </Card>
    </>
  );
}

export function NossaCasaPage() {
  const { lar } = useAuth();
  return (
    <>
      <CabecalhoPagina titulo="Nossa casa" subtitulo="Quem divide as contas com você e como a divisão é feita." />
      <div className="grade-2" style={{ alignItems: "start" }}>
        {/* Posições fixas: o convite gerado não some quando o lar passa a existir. */}
        {lar && <ConfiguracoesDoLar />}
        {(!lar || lar.membros.length < 2) && <Convidar />}
        {!lar && <EntrarComCodigo />}
      </div>
    </>
  );
}
