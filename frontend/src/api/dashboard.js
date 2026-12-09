import { api } from "./client";

function queryMes(ano, mes) {
  const params = new URLSearchParams();
  if (ano && mes) {
    params.set("ano", ano);
    params.set("mes", mes);
  }
  return params;
}

export function obterResumo(ano, mes, signal) {
  const query = queryMes(ano, mes).toString();
  return api.get(`/dashboard/resumo${query && `?${query}`}`, signal);
}

export function obterGastosPorCategoria(ano, mes, signal) {
  const query = queryMes(ano, mes).toString();
  return api.get(`/dashboard/gastos-por-categoria${query && `?${query}`}`, signal);
}

export function obterUltimasMovimentacoes(ano, mes, limite, signal) {
  const params = queryMes(ano, mes);
  params.set("limite", limite);
  return api.get(`/dashboard/ultimas-movimentacoes?${params}`, signal);
}

export function obterEvolucao(ano, mes, meses, signal) {
  const params = queryMes(ano, mes);
  params.set("meses", meses);
  return api.get(`/dashboard/evolucao?${params}`, signal);
}
