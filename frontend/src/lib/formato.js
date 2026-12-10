// Valores chegam da API como texto decimal ("7666.22"). Aqui só se formata; contas ficam no backend.

const MESES = [
  "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
  "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
];
const MESES_CURTOS = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"];

const numero = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export function formatarMoeda(valor) {
  const n = Number(valor ?? 0);
  const texto = `R$ ${numero.format(Math.abs(n))}`;
  return n < 0 ? `− ${texto}` : texto;
}

export function partesMoeda(valor) {
  const n = Number(valor ?? 0);
  const [inteiro, centavos] = numero.format(Math.abs(n)).split(",");
  return { negativo: n < 0, inteiro, centavos };
}

export function formatarPct(valor, casas = 0) {
  const n = Number(valor ?? 0);
  return `${n.toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas })}%`;
}

function separar(mes) {
  const [ano, m] = String(mes).split("-").map(Number);
  return { ano, m };
}

export function mesParaTexto(mes) {
  const { ano, m } = separar(mes);
  return { mes: MESES[m - 1], ano: String(ano) };
}

/** "Jan 27"; sem o ano quando for o mesmo ano de `referencia`. */
export function mesAbreviado(data, referencia) {
  const { ano, m } = separar(data);
  if (referencia && separar(referencia).ano === ano) return MESES_CURTOS[m - 1];
  return `${MESES_CURTOS[m - 1]} ${String(ano).slice(2)}`;
}

export function somarMeses(mes, n) {
  const { ano, m } = separar(mes);
  const total = ano * 12 + (m - 1) + n;
  return `${Math.floor(total / 12)}-${String((total % 12) + 1).padStart(2, "0")}`;
}

export function mesAtual(hoje = new Date()) {
  return `${hoje.getFullYear()}-${String(hoje.getMonth() + 1).padStart(2, "0")}`;
}

export function formatarData(iso) {
  const [, m, d] = String(iso).split("-");
  return `${d}/${m}`;
}

export function hojeIso() {
  const h = new Date();
  return `${h.getFullYear()}-${String(h.getMonth() + 1).padStart(2, "0")}-${String(h.getDate()).padStart(2, "0")}`;
}
