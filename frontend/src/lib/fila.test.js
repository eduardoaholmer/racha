import "fake-indexeddb/auto";
import { beforeEach, describe, expect, it } from "vitest";
import { enfileirar, limparFila, listarFila, sincronizarFila } from "./fila";

const item = (id, criado) => ({ client_id: id, corpo: { client_id: id, descricao: id } , criado });

describe("fila offline", () => {
  beforeEach(() => limparFila());

  it("envia na ordem de criação e esvazia a fila", async () => {
    await enfileirar(item("a"));
    await new Promise((r) => setTimeout(r, 2));
    await enfileirar(item("b"));
    const enviados = [];
    const r = await sincronizarFila(async (corpo) => enviados.push(corpo.client_id));
    expect(enviados).toEqual(["a", "b"]);
    expect(r).toEqual({ enviados: 2, restantes: 0 });
  });

  it("para no primeiro erro de rede e mantém o resto para depois", async () => {
    await enfileirar(item("a"));
    await enfileirar(item("b"));
    const r = await sincronizarFila(async () => {
      throw Object.assign(new Error("offline"), { rede: true });
    });
    expect(r).toEqual({ enviados: 0, restantes: 2 });
    expect((await listarFila()).every((i) => !i.erro)).toBe(true);
  });

  it("erro de validação marca o item e não trava os demais", async () => {
    await enfileirar(item("ruim"));
    await new Promise((r) => setTimeout(r, 2));
    await enfileirar(item("bom"));
    const r = await sincronizarFila(async (corpo) => {
      if (corpo.client_id === "ruim") throw new Error("Categoria inválida");
    });
    expect(r).toEqual({ enviados: 1, restantes: 1 });
    const [restante] = await listarFila();
    expect(restante.client_id).toBe("ruim");
    expect(restante.erro).toBe("Categoria inválida");
  });
});
