import { api } from "./client";

export function listarTransacoes({ mes, tipo, categoriaId, cartaoId } = {}) {
  const params = new URLSearchParams();
  if (mes) params.set("mes", mes);
  if (tipo) params.set("tipo", tipo);
  if (categoriaId) params.set("categoria_id", categoriaId);
  if (cartaoId) params.set("cartao_id", cartaoId);
  const query = params.toString() ? `?${params.toString()}` : "";
  return api.get(`/transacoes/${query}`);
}

export const criarTransacao = (dados) => api.post("/transacoes/", dados);
export const atualizarTransacao = (id, dados) => api.put(`/transacoes/${id}`, dados);
export const excluirTransacao = (id) => api.delete(`/transacoes/${id}`);
export const pagarTransacao = (id) => api.post(`/transacoes/${id}/pagar`);
export const desfazerPagamento = (id) => api.delete(`/transacoes/${id}/pagar`);
