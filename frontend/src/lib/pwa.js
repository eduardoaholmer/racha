import { registerSW } from "virtual:pwa-register";
import { limparFila } from "./fila";

let eventoInstalacao = null;
let iniciado = false;
const ouvintes = new Set();

/** Registra o service worker. `aoAtualizar(atualizar)` é chamado quando há versão nova esperando. */
export function iniciarPwa({ aoAtualizar } = {}) {
  if (iniciado) return; // StrictMode roda efeitos duas vezes em dev; o SW só pode ser registrado uma vez.
  iniciado = true;
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    eventoInstalacao = e;
    ouvintes.forEach((f) => f(true));
  });
  window.addEventListener("appinstalled", () => {
    eventoInstalacao = null;
    ouvintes.forEach((f) => f(false));
  });
  if (!("serviceWorker" in navigator)) return;
  const atualizar = registerSW({
    // Em desenvolvimento o SW muda a cada edição; o aviso de versão nova só faz sentido em produção.
    onNeedRefresh: () => !import.meta.env.DEV && aoAtualizar?.(() => atualizar(true)),
  });
}

export function podeInstalar() {
  return Boolean(eventoInstalacao);
}

export function aoMudarInstalacao(f) {
  ouvintes.add(f);
  return () => ouvintes.delete(f);
}

export async function instalar() {
  if (!eventoInstalacao) return false;
  eventoInstalacao.prompt();
  const { outcome } = await eventoInstalacao.userChoice;
  eventoInstalacao = null;
  ouvintes.forEach((f) => f(false));
  return outcome === "accepted";
}

/** Ao sair: apaga dados financeiros guardados no aparelho (cache da API, arquivo compartilhado e fila). */
export async function limparDadosLocais() {
  try {
    navigator.serviceWorker?.controller?.postMessage({ tipo: "LIMPAR_DADOS" });
    const nomes = await caches.keys();
    await Promise.all(nomes.filter((n) => n.startsWith("racha-api") || n === "racha-compartilhado").map((n) => caches.delete(n)));
    await limparFila();
  } catch {
    /* sem Cache Storage/IndexedDB (modo privado): nada guardado */
  }
}
