import { ArrowRight } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { registrar } from "../api/auth";
import { AuthLayout } from "../components/AuthLayout";
import { useToast } from "../components/ui/toast-context";
import { useAuth } from "../context/auth";

export function RegisterPage() {
  const { login } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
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
    } catch (erro) {
      setErro(erro.message);
      setEnviando(false);
      return;
    }
    try {
      await login(email, senha);
      toast("Conta criada. Comece cadastrando suas categorias.");
      navigate("/categorias");
    } catch {
      navigate("/login");
    }
  }

  return (
    <AuthLayout titulo="Crie sua conta" subtitulo="Leva menos de um minuto. Seus dados ficam só com você.">
      <form className="formulario" onSubmit={handleSubmit}>
        {erro && (
          <p className="alerta" role="alert">
            {erro}
          </p>
        )}
        <label className="campo">
          <span>Nome</span>
          <input
            autoComplete="name"
            value={nome}
            onChange={(e) => setNome(e.target.value)}
            required
            minLength={2}
            maxLength={120}
          />
        </label>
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
            autoComplete="new-password"
            value={senha}
            onChange={(e) => setSenha(e.target.value)}
            required
            minLength={8}
            maxLength={72}
            aria-describedby="dica-senha"
          />
          <small id="dica-senha">Pelo menos 8 caracteres.</small>
        </label>
        <button type="submit" className="botao primario largo" disabled={enviando}>
          {enviando ? "Criando conta…" : "Criar conta"}
          <ArrowRight size={18} />
        </button>
      </form>

      <p className="auth-alternativa">
        Já tem conta? <Link to="/login">Entrar</Link>
      </p>
    </AuthLayout>
  );
}
