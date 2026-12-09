import { createContext, useCallback, useContext, useEffect, useState } from "react";
import * as authApi from "../api/auth";
import { obterLar } from "../api/lar";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [usuario, setUsuario] = useState(null);
  const [lar, setLar] = useState(null);
  const [carregando, setCarregando] = useState(true);

  const recarregar = useCallback(async () => {
    const eu = await authApi.obterUsuarioAtual();
    setUsuario(eu);
    setLar(eu.lar_id ? await obterLar() : null);
    return eu;
  }, []);

  useEffect(() => {
    if (!localStorage.getItem("token")) {
      setCarregando(false);
      return;
    }
    recarregar()
      .catch(() => setUsuario(null))
      .finally(() => setCarregando(false));
  }, [recarregar]);

  async function login(email, senha) {
    const { access_token } = await authApi.login(email, senha);
    localStorage.setItem("token", access_token);
    await recarregar();
  }

  function logout() {
    localStorage.removeItem("token");
    setUsuario(null);
    setLar(null);
  }

  const eu = lar?.membros.find((m) => m.eu) ?? null;
  const parceiro = lar?.membros.find((m) => !m.eu) ?? null;

  return (
    <AuthContext.Provider value={{ usuario, lar, eu, parceiro, carregando, login, logout, recarregar }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}

/** Nome e cor de um membro do lar pelo id; "Você" para quem está logado. */
export function useMembro() {
  const { lar, usuario } = useAuth();
  return (id) => {
    const m = lar?.membros.find((x) => x.usuario_id === id);
    if (!m) return { nome: id === usuario?.id ? "Você" : "—", cor: "var(--accent)", eu: id === usuario?.id };
    return { nome: m.eu ? "Você" : m.nome, cor: m.cor, eu: m.eu, nomeReal: m.nome };
  };
}
