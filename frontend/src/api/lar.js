import { api } from "./client";

export const obterLar = () => api.get("/lar");
export const atualizarLar = (dados) => api.put("/lar", dados);
export const atualizarMinhaCor = (cor) => api.put("/lar/membros/eu", { cor });
export const criarConvite = () => api.post("/lar/convites");
export const verConvite = (codigo) => api.get(`/lar/convites/${encodeURIComponent(codigo)}`);
export const aceitarConvite = (codigo) => api.post(`/lar/convites/${encodeURIComponent(codigo)}/aceitar`);
