import { api } from "./client";

export const obterConfigNotificacoes = () => api.get("/notificacoes/config");
export const inscreverAparelho = (inscricao) => api.post("/notificacoes/inscricoes", inscricao);
export const cancelarAparelho = (endpoint) => api.delete("/notificacoes/inscricoes", { endpoint });
export const obterPreferencias = () => api.get("/notificacoes/preferencias");
export const salvarPreferencias = (dados) => api.put("/notificacoes/preferencias", dados);
export const testarNotificacao = () => api.post("/notificacoes/teste");
export const historicoNotificacoes = () => api.get("/notificacoes/historico");
export const estadoCalendario = () => api.get("/calendario/link");
export const gerarLinkCalendario = () => api.post("/calendario/link");
export const revogarLinkCalendario = () => api.delete("/calendario/link");
