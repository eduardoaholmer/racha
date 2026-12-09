import {
  BookOpen,
  Briefcase,
  Car,
  Gift,
  GraduationCap,
  HeartPulse,
  House,
  Laptop,
  PiggyBank,
  Plane,
  Popcorn,
  Repeat,
  Shirt,
  ShoppingCart,
  Tag,
  TrendingUp,
  Utensils,
  Wallet,
  Zap,
} from "lucide-react";

const ICONES = [
  [/sal[aá]rio|pagamento|renda/, Wallet],
  [/freela|projeto|servi[cç]o/, Laptop],
  [/invest|rendimento|dividendo|juros/, TrendingUp],
  [/b[oô]nus|presente|pr[eê]mio/, Gift],
  [/reserva|poupan[cç]a|economia/, PiggyBank],
  [/moradia|aluguel|casa|condom/, House],
  [/aliment|mercado|supermercado/, ShoppingCart],
  [/restaurante|lanche|delivery|comida/, Utensils],
  [/transporte|combust|uber|carro|[oô]nibus/, Car],
  [/lazer|cinema|passeio|divers/, Popcorn],
  [/sa[uú]de|farm[aá]cia|m[eé]dic|academia/, HeartPulse],
  [/assinatura|streaming/, Repeat],
  [/educa|curso|escola|faculdade/, GraduationCap],
  [/livro|leitura/, BookOpen],
  [/viagem|f[eé]rias/, Plane],
  [/roupa|vestu[aá]rio/, Shirt],
  [/energia|luz|conta/, Zap],
  [/trabalho|empresa/, Briefcase],
];

/** Ícone sugerido pelo nome da categoria. */
export function iconeDaCategoria(nome = "") {
  const texto = nome.toLowerCase();
  return ICONES.find(([padrao]) => padrao.test(texto))?.[1] ?? Tag;
}

export const CATEGORIAS_SUGERIDAS = [
  { nome: "Salário", tipo: "RECEITA" },
  { nome: "Freelance", tipo: "RECEITA" },
  { nome: "Moradia", tipo: "DESPESA" },
  { nome: "Alimentação", tipo: "DESPESA" },
  { nome: "Transporte", tipo: "DESPESA" },
  { nome: "Saúde", tipo: "DESPESA" },
  { nome: "Lazer", tipo: "DESPESA" },
];

export const ROTULO_TIPO = { RECEITA: "Receita", DESPESA: "Despesa" };
