/**
 * Fila offline de lançamentos (IndexedDB).
 *
 * Cada item leva um `client_id` gerado no aparelho. O backend trata `client_id` como chave de
 * idempotência: se o envio cair depois de o servidor gravar, reenviar devolve o mesmo lançamento
 * (200) em vez de duplicar. Por isso a fila pode reenviar sem medo.
 */
const BANCO = "racha";
const LOJA = "fila";

function abrir() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(BANCO, 1);
    req.onupgradeneeded = () => req.result.createObjectStore(LOJA, { keyPath: "client_id" });
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function operar(modo, fazer) {
  const db = await abrir();
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(LOJA, modo);
      const req = fazer(tx.objectStore(LOJA));
      tx.oncomplete = () => resolve(req?.result);
      tx.onerror = () => reject(tx.error);
    });
  } finally {
    db.close();
  }
}

export const enfileirar = (item) => operar("readwrite", (loja) => loja.put({ ...item, criado_em: Date.now() }));
export const listarFila = () => operar("readonly", (loja) => loja.getAll());
export const removerDaFila = (clientId) => operar("readwrite", (loja) => loja.delete(clientId));
export const limparFila = () => operar("readwrite", (loja) => loja.clear());

/**
 * Envia a fila na ordem em que foi criada. Para no primeiro erro de rede (ainda offline).
 * Um erro de validação (4xx) não vai se resolver sozinho: o item é marcado com o erro e mantido
 * para a pessoa decidir; os demais seguem.
 * `enviar(corpo)` deve lançar um erro com `rede: true` quando a falha for de conexão.
 */
export async function sincronizarFila(enviar) {
  const itens = (await listarFila()).sort((a, b) => a.criado_em - b.criado_em);
  let enviados = 0;
  for (const item of itens) {
    if (item.erro) continue;
    try {
      await enviar(item.corpo);
      await removerDaFila(item.client_id);
      enviados += 1;
    } catch (e) {
      if (e.rede) break;
      await operar("readwrite", (loja) => loja.put({ ...item, erro: e.message }));
    }
  }
  return { enviados, restantes: (await listarFila()).length };
}
