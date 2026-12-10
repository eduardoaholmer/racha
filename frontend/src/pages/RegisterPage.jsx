import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { registrar } from "../api/auth";
import { Marca } from "../components/Marca";
import { useAuth } from "../context/AuthContext";
import { destinoDepoisDeEntrar } from "./LoginPage";

export function RegisterPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [nome, setNome] = useState("");
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [erro, setErro] = useState(null);
  const [enviando, setEnviando] = useState(false);

  async function handleSubmit(evento) {
    evento.preventDefault();
    setErro(null);
    setEnviando(true);
    try {
      await registrar(nome, email, senha);
      await login(email, senha);
      navigate(destinoDepoisDeEntrar(location), { replace: true });
    } catch (e) {
      setErro(e.message);
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="pagina-auth">
      <form className="card form-auth" onSubmit={handleSubmit}>
        <Marca tamanho={40} />
        <h1>Criar conta</h1>
        {erro && <p className="mensagem-erro">{erro}</p>}
        <label className="campo">
          Nome
          <input autoComplete="name" value={nome} onChange={(e) => setNome(e.target.value)} required minLength={2} />
        </label>
        <label className="campo">
          E-mail
          <input type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </label>
        <label className="campo">
          Senha
          <input
            type="password"
            autoComplete="new-password"
            value={senha}
            onChange={(e) => setSenha(e.target.value)}
            required
            minLength={8}
          />
          <span className="campo-ajuda">Mínimo de 8 caracteres</span>
        </label>
        <button type="submit" className="btn btn-primario" disabled={enviando}>
          {enviando ? "Criando…" : "Criar conta"}
        </button>
        <p className="rotulo">
          Já tem conta?{" "}
          <Link to="/login" state={location.state}>
            Entrar
          </Link>
        </p>
      </form>
    </div>
  );
}
