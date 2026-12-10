export const API_URL = import.meta.env.VITE_API_URL || "/api";

export class ErroDeRede extends Error {
  constructor() {
    super("Sem conexão com o servidor");
    this.rede = true;
  }
}

async function request(path, { method = "GET", body, form = false } = {}) {
  const headers = {};
  const token = localStorage.getItem("token");
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (body && !form) headers["Content-Type"] = "application/json";

  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: form ? body : body ? JSON.stringify(body) : undefined,
    });
  } catch {
    // fetch só rejeita por falha de rede (offline, DNS, servidor fora do ar).
    throw new ErroDeRede();
  }

  // 401 com token = sessão vencida. Sem token (ex.: senha errada no login) segue como erro comum.
  if (response.status === 401 && token) {
    localStorage.removeItem("token");
    if (window.location.pathname !== "/login") {
      window.location.href = "/login";
    }
    throw new Error("Sessão expirada. Faça login novamente.");
  }

  if (!response.ok) {
    const erro = await response.json().catch(() => null);
    const detalhe = Array.isArray(erro?.detail) ? erro.detail.map((d) => d.msg).join("; ") : erro?.detail;
    throw Object.assign(new Error(detalhe ?? "Erro na requisição"), { status: response.status });
  }

  if (response.status === 204) return null;
  return response.json();
}

export const api = {
  get: (path) => request(path),
  post: (path, body) => request(path, { method: "POST", body }),
  put: (path, body) => request(path, { method: "PUT", body }),
  delete: (path, body) => request(path, { method: "DELETE", body }),
  postForm: (path, body) => request(path, { method: "POST", body, form: true }),
};
