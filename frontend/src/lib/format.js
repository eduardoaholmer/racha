const MOEDA = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const MOEDA_COMPACTA = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
  notation: "compact",
  maximumFractionDigits: 1,
});
const PERCENTUAL = new Intl.NumberFormat("pt-BR", { style: "percent", maximumFractionDigits: 0 });

const MESES = [
  "janeiro",
  "fevereiro",
  "março",
  "abril",
  "maio",
  "junho",
  "julho",
  "agosto",
  "setembro",
  "outubro",
  "novembro",
  "dezembro",
];
const DIAS_SEMANA = ["domingo", "segunda", "terça", "quarta", "quinta", "sexta", "sábado"];

/** Formata um valor numérico ou decimal em texto como moeda brasileira: R$ 1.234,56. */
export function formatarMoeda(valor) {
  return MOEDA.format(Number(valor) || 0);
}

/** Moeda em notação curta para eixos de gráfico: R$ 6,2 mil. */
export function formatarMoedaCompacta(valor) {
  return MOEDA_COMPACTA.format(Number(valor) || 0);
}

export function formatarPercentual(fracao) {
  return PERCENTUAL.format(fracao);
}

/** Lê uma data YYYY-MM-DD sem converter fuso horário. */
export function lerData(texto) {
  const [ano, mes, dia] = texto.split("-").map(Number);
  return { ano, mes, dia };
}

/** 09/12/2026 */
export function formatarData(texto) {
  const { ano, mes, dia } = lerData(texto);
  return `${String(dia).padStart(2, "0")}/${String(mes).padStart(2, "0")}/${ano}`;
}

/** terça, 9 de dezembro */
export function formatarDiaPorExtenso(texto) {
  const { ano, mes, dia } = lerData(texto);
  const semana = DIAS_SEMANA[new Date(Date.UTC(ano, mes - 1, dia)).getUTCDay()];
  return `${semana}, ${dia} de ${MESES[mes - 1]}`;
}

/** Período no formato do filtro: "2026-12". */
export function mesAtual(hoje = new Date()) {
  return `${hoje.getFullYear()}-${String(hoje.getMonth() + 1).padStart(2, "0")}`;
}

export function hojeISO(hoje = new Date()) {
  return `${mesAtual(hoje)}-${String(hoje.getDate()).padStart(2, "0")}`;
}

export function separarPeriodo(periodo) {
  const [ano, mes] = periodo.split("-").map(Number);
  return { ano, mes };
}

export function deslocarPeriodo(periodo, deslocamento) {
  const { ano, mes } = separarPeriodo(periodo);
  const indice = ano * 12 + (mes - 1) + deslocamento;
  const novoAno = Math.floor(indice / 12);
  const novoMes = (indice % 12) + 1;
  return `${novoAno}-${String(novoMes).padStart(2, "0")}`;
}

/** dezembro de 2026 */
export function nomePeriodo(periodo) {
  const { ano, mes } = separarPeriodo(periodo);
  return `${MESES[mes - 1]} de ${ano}`;
}

/** dez */
export function nomeMesCurto(mes) {
  return MESES[mes - 1].slice(0, 3);
}

export function nomeMes(mes) {
  return MESES[mes - 1];
}

/**
 * Converte o que a pessoa digitou em um valor decimal com duas casas para a API.
 * Aceita "1.234,56", "1234,56", "1234.56" e "R$ 12". Devolve null se não for válido.
 */
export function lerValor(texto) {
  let limpo = String(texto).replace(/[R$\s]/g, "");
  if (!limpo) return null;
  if (limpo.includes(",")) {
    limpo = limpo.replace(/\./g, "").replace(",", ".");
  } else if (/^\d{1,3}(\.\d{3})+$/.test(limpo)) {
    limpo = limpo.replace(/\./g, "");
  }
  if (!/^\d+(\.\d{1,2})?$/.test(limpo)) return null;
  const valor = Number(limpo);
  if (!Number.isFinite(valor) || valor <= 0) return null;
  return valor.toFixed(2);
}

/** Valor da API (1234.5) para o campo do formulário (1234,50). */
export function valorParaCampo(valor) {
  return Number(valor).toFixed(2).replace(".", ",");
}

/** Variação relativa entre dois valores, ou null se a base for zero. */
export function variacao(atual, anterior) {
  const base = Number(anterior);
  if (!base) return null;
  return (Number(atual) - base) / Math.abs(base);
}
