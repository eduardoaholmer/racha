import { api } from "./client";

export const listarRecorrencias = (tipo) => api.get(`/recorrencias${tipo ? `?tipo=${tipo}` : ""}`);
export const criarRecorrencia = (dados) => api.post("/recorrencias", dados);
export const atualizarRecorrencia = (id, dados) => api.put(`/recorrencias/${id}`, dados);
export const excluirRecorrencia = (id) => api.delete(`/recorrencias/${id}`);
