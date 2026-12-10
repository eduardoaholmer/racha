import { api } from "./client";

export const obterContasAPagar = (mes) => api.get(`/contas-a-pagar?mes=${mes}`);
export const obterAlertas = () => api.get("/contas-a-pagar/alertas");
export const obterSaldoPrevisto = (mes) => api.get(`/saldo-previsto?mes=${mes}`);
export const obterDivisao = (mes) => api.get(`/divisao?mes=${mes}`);
export const registrarAcerto = (mes) => api.post(`/acertos?mes=${mes}`);
export const obterMoradia = (mes, base) => api.get(`/moradia?mes=${mes}&base=${base}`);
export const obterReserva = () => api.get("/reserva");
export const obterDestaques = (mes) => api.get(`/destaques?mes=${mes}`);
export const obterResumo = (mes) => api.get(`/dashboard/resumo?mes=${mes}`);
export const obterGastosPorCategoria = (mes) => api.get(`/dashboard/gastos-por-categoria?mes=${mes}`);
