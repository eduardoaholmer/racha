import { api } from "./client";

export function importarExtrato(arquivo, cartaoId) {
  const form = new FormData();
  form.append("arquivo", arquivo, arquivo.name);
  if (cartaoId) form.append("cartao_id", String(cartaoId));
  return api.postForm("/importacoes", form);
}

export const listarImportacoes = () => api.get("/importacoes");
export const obterImportacao = (id) => api.get(`/importacoes/${id}`);
export const desfazerImportacao = (id) => api.delete(`/importacoes/${id}`);
export const listarRevisao = () => api.get("/importacoes/revisao");
export const confirmarItem = (id, dados) => api.post(`/importacoes/itens/${id}/confirmar`, dados);
export const descartarItem = (id) => api.post(`/importacoes/itens/${id}/ignorar`);
export const obterAssinaturas = () => api.get("/assinaturas");
