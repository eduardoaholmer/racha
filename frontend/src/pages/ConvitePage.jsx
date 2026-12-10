import { House } from "lucide-react";
import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { aceitarConvite, verConvite } from "../api/lar";
import { Card, EstadoCard, IconeCirculo } from "../components/ui/Card";
import { useAuth } from "../context/AuthContext";
import { avisarAlteracao, useDados } from "../lib/useDados";

export function ConvitePage() {
  const { codigo } = useParams();
  const { recarregar } = useAuth();
  const navigate = useNavigate();
  const convite = useDados(() => verConvite(codigo), [codigo]);
  const [erro, setErro] = useState(null);
  const [enviando, setEnviando] = useState(false);

  async function aceitar() {
    setEnviando(true);
    setErro(null);
    try {
      await aceitarConvite(codigo);
      await recarregar();
      avisarAlteracao();
      navigate("/", { replace: true });
    } catch (e) {
      setErro(e.message);
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div style={{ maxWidth: 520 }}>
      <Card>
        <div className="card-cab">
          <h2 className="card-titulo">Convite para uma casa</h2>
          <IconeCirculo icone={House} />
        </div>
        <EstadoCard {...convite} linhas={2} />
        {convite.dados && (
          <>
            <p style={{ fontSize: 15, lineHeight: 1.5 }}>
              <strong>{convite.dados.convidado_por}</strong> chamou você para dividir as contas de{" "}
              <strong>{convite.dados.lar_nome}</strong>.
            </p>
            <p className="rotulo" style={{ lineHeight: 1.5 }}>
              Vocês vão ver as contas da casa e o total da renda de cada um no mês. Seus gastos pessoais continuam só
              seus.
            </p>
            {erro && <p className="mensagem-erro">{erro}</p>}
            {convite.dados.valido ? (
              <button type="button" className="btn btn-primario" style={{ alignSelf: "flex-start" }} onClick={aceitar} disabled={enviando}>
                Entrar na casa
              </button>
            ) : (
              <p className="mensagem-erro">{convite.dados.motivo}</p>
            )}
          </>
        )}
      </Card>
    </div>
  );
}
