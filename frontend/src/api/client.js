const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");
let accessToken = null;

export function definirToken(token) {
  accessToken = token;
}

function mensagemErro(erro) {
  const campos = erro?.error?.fields ?? erro?.detail;
  if (Array.isArray(campos) && campos.length) {
    return campos.map(({ loc, msg }) => `${loc.at(-1)} — ${msg}`).join(" ");
  }
  return erro?.error?.message ?? erro?.detail ?? "Não foi possível concluir a requisição.";
}

async function request(path, { method = "GET", body, form = false, autenticado = true, signal } = {}) {
  const headers = {};
  const token = autenticado ? accessToken : null;
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (body && !form) headers["Content-Type"] = "application/json";

  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: form ? body : body ? JSON.stringify(body) : undefined,
      signal,
    });
  } catch (erro) {
    if (erro.name === "AbortError") throw erro;
    throw new Error("Não foi possível conectar à API. Tente novamente.", { cause: erro });
  }

  if (response.status === 401 && token && token === accessToken) {
    definirToken(null);
    if (window.location.pathname !== "/login") {
      window.location.replace("/login");
    }
    throw new Error("Sessão expirada. Faça login novamente.");
  }

  if (!response.ok) {
    const erro = await response.json().catch(() => null);
    throw new Error(mensagemErro(erro));
  }

  if (response.status === 204) return null;
  return response.json();
}

export const api = {
  get: (path, signal) => request(path, { signal }),
  post: (path, body, autenticado = true) => request(path, { method: "POST", body, autenticado }),
  put: (path, body) => request(path, { method: "PUT", body }),
  delete: (path) => request(path, { method: "DELETE" }),
  postForm: (path, body) => request(path, { method: "POST", body, form: true, autenticado: false }),
};
