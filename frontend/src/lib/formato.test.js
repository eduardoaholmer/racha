import { describe, expect, it } from "vitest";
import {
  formatarMoeda,
  formatarPct,
  mesAbreviado,
  mesAtual,
  mesParaTexto,
  partesMoeda,
  somarMeses,
} from "./formato";

describe("formatarMoeda", () => {
  it("formata em reais com milhar e centavos", () => {
    expect(formatarMoeda("7666.22")).toBe("R$ 7.666,22");
    expect(formatarMoeda(0)).toBe("R$ 0,00");
    expect(formatarMoeda("-533.68")).toBe("− R$ 533,68");
  });
});

describe("partesMoeda", () => {
  it("separa inteiro e centavos para o valor grande", () => {
    expect(partesMoeda("5304.28")).toEqual({ negativo: false, inteiro: "5.304", centavos: "28" });
    expect(partesMoeda("-12")).toEqual({ negativo: true, inteiro: "12", centavos: "00" });
  });
});

describe("percentuais e meses", () => {
  it("arredonda percentual para inteiro", () => {
    expect(formatarPct("27.4")).toBe("27%");
    expect(formatarPct("53.5", 1)).toBe("53,5%");
  });
  it("escreve o mês por extenso e abreviado", () => {
    expect(mesParaTexto("2026-12")).toEqual({ mes: "Dezembro", ano: "2026" });
    expect(mesAbreviado("2027-01-01")).toBe("Jan 27");
    expect(mesAbreviado("2026-12-01", "2026-12")).toBe("Dez");
  });
  it("soma meses virando o ano", () => {
    expect(somarMeses("2026-12", 1)).toBe("2027-01");
    expect(somarMeses("2026-01", -1)).toBe("2025-12");
    expect(mesAtual(new Date(2026, 11, 9))).toBe("2026-12");
  });
});

import { base64UrlParaBytes } from "../pages/NotificacoesPage";

describe("chave VAPID", () => {
  it("converte base64url sem padding em bytes", () => {
    expect(Array.from(base64UrlParaBytes("AQID_-8"))).toEqual([1, 2, 3, 255, 239]);
  });
});

import { descreverRegra } from "../pages/AutomacoesPage";

describe("descrição de regra", () => {
  it("escreve a regra em português", () => {
    const regra = {
      condicoes: [{ campo: "estabelecimento", operador: "igual", valor: "uber" }, { campo: "valor", operador: "entre", valor: ["10", "50"] }],
      acoes: [{ tipo: "definir_categoria", valor: 3 }, { tipo: "marcar_casa", valor: true }],
    };
    expect(descreverRegra(regra, [{ id: 3, nome: "Transporte" }])).toBe(
      "Se estabelecimento é igual a “uber” e valor entre 10 e 50 → categoria Transporte, marcar como da casa",
    );
  });
});
