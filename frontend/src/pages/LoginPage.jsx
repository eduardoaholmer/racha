import { ArrowRight, Sparkles } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AuthLayout } from "../components/AuthLayout";
import { useAuth } from "../context/auth";
import { DEMO_HABILITADA, EMAIL_DEMO, SENHA_DEMO } from "../lib/demo";

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [erro, setErro] = useState(null);
  const [enviando, setEnviando] = useState(null);

  async function entrar(credenciais, origem) {
    setErro(null);
    setEnviando(origem);
    try {
      await login(credenciais.email, credenciais.senha);
      navigate("/");
    } catch (erro) {
      setErro(erro.message);
      setEnviando(null);
    }
  }

  function handleSubmit(evento) {
    evento.preventDefault();
    entrar({ email, senha }, "formulario");
  }

  return (
    <AuthLayout titulo="Bem-vindo de volta" subtitulo="Entre para acompanhar suas receitas e despesas.">
      {DEMO_HABILITADA && (
        <>
          <button
            type="button"
            className="botao demo"
            onClick={() => entrar({ email: EMAIL_DEMO, senha: SENHA_DEMO }, "demo")}
            disabled={enviando !== null}
          >
            <Sparkles size={18} />
            {enviando === "demo" ? "Abrindo a demonstração…" : "Explorar com dados de demonstração"}
          </button>
          <div className="divisor">
            <span>ou entre com sua conta</span>
          </div>
        </>
      )}

      <form className="formulario" onSubmit={handleSubmit}>
        {erro && (
          <p className="alerta" role="alert">
            {erro}
          </p>
        )}
        <label className="campo">
          <span>E-mail</span>
          <input
            type="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="voce@exemplo.com"
            required
          />
        </label>
        <label className="campo">
          <span>Senha</span>
          <input
            type="password"
            autoComplete="current-password"
            value={senha}
            onChange={(e) => setSenha(e.target.value)}
            required
          />
        </label>
        <button type="submit" className="botao primario largo" disabled={enviando !== null}>
          {enviando === "formulario" ? "Entrando…" : "Entrar"}
          <ArrowRight size={18} />
        </button>
      </form>

      <p className="auth-alternativa">
        Ainda não tem conta? <Link to="/cadastro">Crie uma agora</Link>
      </p>
    </AuthLayout>
  );
}
