import { api } from "./client";

export const listarRegras = () => api.get("/regras");
export const criarRegra = (dados) => api.post("/regras", dados);
export const editarRegra = (id, dados) => api.put(`/regras/${id}`, dados);
export const apagarRegra = (id) => api.delete(`/regras/${id}`);
export const aplicarRegra = (id) => api.post(`/regras/${id}/aplicar`);
export const listarSugestoes = () => api.get("/regras/sugestoes");
export const aceitarSugestao = (estabelecimento, categoriaId) => api.post("/regras/sugestoes/aceitar", { estabelecimento, categoria_id: categoriaId });
export const dispensarSugestao = (estabelecimento) => api.post("/regras/sugestoes/dispensar", { estabelecimento });
export const listarOrcamentos = (mes) => api.get(`/orcamentos?mes=${mes}`);
export const criarOrcamento = (dados) => api.post("/orcamentos", dados);
export const apagarOrcamento = (id) => api.delete(`/orcamentos/${id}`);
export const verFechamento = (mes) => api.get(`/fechamentos/${mes}`);
export const fecharMes = (mes, dados) => api.post(`/fechamentos/${mes}`, dados);
export const assinaturaParaContaFixa = (estab) => api.post(`/assinaturas/${encodeURIComponent(estab)}/conta-fixa`);
export const historicoAutomacoes = () => api.get("/automacoes/historico");
