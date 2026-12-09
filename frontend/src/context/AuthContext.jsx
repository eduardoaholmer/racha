import { createContext, useCallback, useContext, useEffect, useState } from "react";
import * as authApi from "../api/auth";
import { obterLar } from "../api/lar";
import { limparDadosLocais } from "../lib/pwa";

const AuthContext = createContext(null);
const CHAVE_PERFIL = "perfil";

// Só nome, ids e cores: o suficiente para desenhar o app offline, nada financeiro.
function guardarPerfil(perfil) {
  try {
    localStorage.setItem(CHAVE_PERFIL, JSON.stringify(perfil));
  } catch {
    /* sem armazenamento */
  }
}

function lerPerfil() {
  try {
    return JSON.parse(localStorage.getItem(CHAVE_PERFIL));
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [usuario, setUsuario] = useState(null);
  const [lar, setLar] = useState(null);
  const [carregando, setCarregando] = useState(true);

  const recarregar = useCallback(async () => {
    try {
      const eu = await authApi.obterUsuarioAtual();
      const meuLar = eu.lar_id ? await obterLar() : null;
      setUsuario(eu);
      setLar(meuLar);
      guardarPerfil({ usuario: eu, lar: meuLar });
      return eu;
    } catch (e) {
      // Sem rede e sem cache: abre com o último perfil conhecido em vez de mandar para o login.
      const salvo = e.rede ? lerPerfil() : null;
      if (!salvo) throw e;
      setUsuario(salvo.usuario);
      setLar(salvo.lar);
      return salvo.usuario;
    }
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
    localStorage.removeItem(CHAVE_PERFIL);
    limparDadosLocais();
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
    if (!m) return { nome: id === usuario?.id ? "Você" : "—", cor: "#c5f05a", eu: id === usuario?.id };
    return { nome: m.eu ? "Você" : m.nome, cor: m.cor, eu: m.eu, nomeReal: m.nome };
  };
}
