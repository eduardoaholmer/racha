import { createContext, useContext, useEffect, useState } from "react";
import * as authApi from "../api/auth";
import { definirToken } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [usuario, setUsuario] = useState(null);

  useEffect(() => {
    try {
      window.localStorage.removeItem("token");
    } catch {
      // O navegador pode bloquear o armazenamento local.
    }
  }, []);

  async function login(email, senha) {
    const { access_token } = await authApi.login(email, senha);
    definirToken(access_token);
    try {
      setUsuario(await authApi.obterUsuarioAtual());
    } catch (erro) {
      definirToken(null);
      setUsuario(null);
      throw erro;
    }
  }

  function logout() {
    definirToken(null);
    setUsuario(null);
  }

  return (
    <AuthContext.Provider value={{ usuario, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
