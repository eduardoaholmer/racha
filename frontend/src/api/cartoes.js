import { api } from "./client";

export const listarCartoes = () => api.get("/cartoes");
export const obterResumoCartoes = (mes) => api.get(`/cartoes/resumo?mes=${mes}`);
export const criarCartao = (dados) => api.post("/cartoes", dados);
export const atualizarCartao = (id, dados) => api.put(`/cartoes/${id}`, dados);
export const excluirCartao = (id) => api.delete(`/cartoes/${id}`);
export const comprasDaFatura = (cartaoId, mes) => api.get(`/faturas/${cartaoId}/${mes}`);
export const pagarFatura = (cartaoId, mes) => api.post(`/faturas/${cartaoId}/${mes}/pagar`);
export const desfazerPagamentoFatura = (cartaoId, mes) => api.delete(`/faturas/${cartaoId}/${mes}/pagar`);
