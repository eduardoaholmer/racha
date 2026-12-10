import { Download, ShieldCheck, Trash2 } from "lucide-react";
import { useState } from "react";
import { api } from "../api/client";
import { Card } from "../components/ui/Card";
import { CabecalhoPagina } from "../components/ui/Controles";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

export function ContaPage() {
  const { usuario, parceiro, logout } = useAuth();
  const avisar = useToast();
  const [baixando, setBaixando] = useState(false);
  const [confirmando, setConfirmando] = useState(false);
  const [senha, setSenha] = useState("");
  const [apagando, setApagando] = useState(false);

  async function exportar() {
    setBaixando(true);
    try {
      const dados = await api.get("/conta/exportar");
      const url = URL.createObjectURL(new Blob([JSON.stringify(dados, null, 2)], { type: "application/json" }));
      const link = Object.assign(document.createElement("a"), { href: url, download: `racha-dados-${new Date().toISOString().slice(0, 10)}.json` });
      link.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      avisar(e.message, { tipo: "erro" });
    } finally {
      setBaixando(false);
    }
  }

  async function apagar(e) {
    e.preventDefault();
    setApagando(true);
    try {
      await api.delete("/conta", { senha });
      logout();
    } catch (err) {
      avisar(err.message, { tipo: "erro" });
      setApagando(false);
    }
  }

  return (
    <>
      <CabecalhoPagina titulo="Conta e privacidade" subtitulo={usuario?.email} />
      <div className="pilha" style={{ gap: 16 }}>
        <Card>
          <h2 className="card-titulo"><ShieldCheck size={18} aria-hidden="true" /> Como seus dados são tratados</h2>
          <ul className="lista-simples">
            <li>Gastos pessoais só aparecem para você. Os da casa aparecem para os dois.</li>
            <li>O assistente e a categorização rodam no nosso servidor, sem enviar nada para serviços de IA.</li>
            <li>Os logs registram rota e tempo de resposta, nunca descrição, valor ou e-mail.</li>
            <li>Ao sair, o app apaga deste aparelho os dados guardados para uso offline.</li>
          </ul>
        </Card>
        <Card>
          <h2 className="card-titulo">Baixar meus dados</h2>
          <p className="linha-sub">Um arquivo JSON com tudo o que você vê no app: lançamentos, contas fixas, cartões, regras e importações.</p>
          <div className="form-acoes">
            <button type="button" className="btn" onClick={exportar} disabled={baixando}>
              <Download size={16} aria-hidden="true" /> {baixando ? "Gerando…" : "Baixar JSON"}
            </button>
          </div>
        </Card>
        <Card>
          <h2 className="card-titulo">Apagar minha conta</h2>
          <p className="linha-sub">
            Seus dados pessoais são apagados de vez.
            {parceiro ? ` As contas da casa que você lançou continuam com ${parceiro.nome.split(" ")[0]}, porque fazem parte do histórico de vocês.` : " Como não há mais ninguém na casa, ela também é apagada."}
          </p>
          {confirmando ? (
            <form className="pilha" style={{ gap: 12 }} onSubmit={apagar}>
              <label className="campo">
                Digite sua senha para confirmar
                <input type="password" value={senha} onChange={(e) => setSenha(e.target.value)} autoComplete="current-password" required />
              </label>
              <div className="form-acoes">
                <button type="button" className="btn" onClick={() => setConfirmando(false)}>Cancelar</button>
                <button type="submit" className="btn btn-perigo" disabled={!senha || apagando}>
                  <Trash2 size={16} aria-hidden="true" /> {apagando ? "Apagando…" : "Apagar para sempre"}
                </button>
              </div>
            </form>
          ) : (
            <div className="form-acoes">
              <button type="button" className="btn btn-perigo" onClick={() => setConfirmando(true)}>Apagar minha conta</button>
            </div>
          )}
        </Card>
      </div>
    </>
  );
}
