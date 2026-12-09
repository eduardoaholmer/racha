import { describe, expect, it } from "vitest";
import {
  deslocarPeriodo,
  formatarData,
  formatarDiaPorExtenso,
  formatarMoeda,
  hojeISO,
  lerValor,
  mesAtual,
  nomePeriodo,
  valorParaCampo,
  variacao,
} from "./format";

// O Intl usa espaço não separável entre "R$" e o número.
const semEspacoEspecial = (texto) => texto.replace(/ /g, " ");

describe("formatarMoeda", () => {
  it("usa o padrão brasileiro", () => {
    expect(semEspacoEspecial(formatarMoeda("2549.5"))).toBe("R$ 2.549,50");
    expect(semEspacoEspecial(formatarMoeda(-300))).toBe("-R$ 300,00");
    expect(semEspacoEspecial(formatarMoeda(undefined))).toBe("R$ 0,00");
  });
});

describe("datas e períodos", () => {
  it("formata sem depender do fuso horário", () => {
    expect(formatarData("2026-12-01")).toBe("01/12/2026");
    expect(formatarDiaPorExtenso("2026-12-09")).toBe("quarta, 9 de dezembro");
  });

  it("desloca meses atravessando o ano", () => {
    expect(deslocarPeriodo("2026-01", -1)).toBe("2025-12");
    expect(deslocarPeriodo("2025-12", 1)).toBe("2026-01");
    expect(deslocarPeriodo("2026-03", -14)).toBe("2025-01");
  });

  it("descreve o período e o dia atual", () => {
    const data = new Date(2026, 1, 7);
    expect(mesAtual(data)).toBe("2026-02");
    expect(hojeISO(data)).toBe("2026-02-07");
    expect(nomePeriodo("2026-03")).toBe("março de 2026");
  });
});

describe("lerValor", () => {
  it.each([
    ["1.234,56", "1234.56"],
    ["1234,5", "1234.50"],
    ["1234.56", "1234.56"],
    ["1.500", "1500.00"],
    ["R$ 12", "12.00"],
    ["0,01", "0.01"],
  ])("converte %s", (entrada, esperado) => {
    expect(lerValor(entrada)).toBe(esperado);
  });

  it.each(["", "0", "-5", "12,345", "abc", "1,2,3"])("rejeita %j", (entrada) => {
    expect(lerValor(entrada)).toBeNull();
  });

  it("volta ao formato do campo", () => {
    expect(valorParaCampo("1234.5")).toBe("1234,50");
  });
});

describe("variacao", () => {
  it("calcula a variação relativa", () => {
    expect(variacao(110, 100)).toBeCloseTo(0.1);
    expect(variacao(50, -100)).toBeCloseTo(1.5);
    expect(variacao(10, 0)).toBeNull();
  });
});
