import { describe, expect, it } from "vitest";
import { contraste, textoSobre } from "./cores";
import { centavosParaDecimal } from "../components/LancamentoRapido";

describe("cores", () => {
  it("escolhe texto escuro sobre lima e branco sobre grafite", () => {
    expect(textoSobre("#c5f05a")).toBe("#10130a");
    expect(textoSobre("#1b1d23")).toBe("#ffffff");
    expect(textoSobre("cor-invalida")).toBe("#ffffff");
  });
  it("tokens principais passam AA (4.5:1) nos dois temas", () => {
    expect(contraste("#eef1f5", "#0d0f12")).toBeGreaterThan(4.5); // texto escuro
    expect(contraste("#98a1b0", "#15181d")).toBeGreaterThan(4.5); // muted sobre card escuro
    expect(contraste("#14161b", "#f4f3ee")).toBeGreaterThan(4.5); // texto claro
    expect(contraste("#5d6370", "#ffffff")).toBeGreaterThan(4.5); // muted sobre card claro
    expect(contraste("#4d7c0f", "#ffffff")).toBeGreaterThan(4.5); // destaque em texto no claro
    expect(contraste("#10130a", "#c5f05a")).toBeGreaterThan(4.5); // texto do botão principal
  });
});

describe("teclado do lançamento rápido", () => {
  it("converte centavos digitados em decimal", () => {
    expect(centavosParaDecimal(1234)).toBe("12.34");
    expect(centavosParaDecimal(5)).toBe("0.05");
  });
});
