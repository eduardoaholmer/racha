import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Marca } from "../components/Marca";
import { useAuth } from "../context/AuthContext";

export function destinoDepoisDeEntrar(location) {
  const de = location.state?.de;
  return de ? `${de.pathname}${de.search ?? ""}` : "/";
}

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [erro, setErro] = useState(null);
  const [enviando, setEnviando] = useState(false);

  async function handleSubmit(evento) {
    evento.preventDefault();
    setErro(null);
    setEnviando(true);
    try {
      await login(email, senha);
      navigate(destinoDepoisDeEntrar(location), { replace: true });
    } catch (e) {
      setErro(e.message);
    } finally {
      setEnviando(false);
    }
  }

  const convidado = location.state?.de?.pathname?.startsWith("/convite/");

  return (
    <div className="pagina-auth">
      <form className="card form-auth" onSubmit={handleSubmit}>
        <Marca tamanho={40} />
        <h1>Entrar</h1>
        {convidado && <p className="rotulo">Entre ou crie sua conta para aceitar o convite da casa.</p>}
        {erro && <p className="mensagem-erro">{erro}</p>}
        <label className="campo">
          E-mail
          <input type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </label>
        <label className="campo">
          Senha
          <input type="password" autoComplete="current-password" value={senha} onChange={(e) => setSenha(e.target.value)} required />
        </label>
        <button type="submit" className="btn btn-primario" disabled={enviando}>
          {enviando ? "Entrando…" : "Entrar"}
        </button>
        <p className="rotulo">
          Não tem conta?{" "}
          <Link to="/cadastro" state={location.state}>
            Cadastre-se
          </Link>
        </p>
      </form>
    </div>
  );
}
