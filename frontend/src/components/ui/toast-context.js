import { createContext, useContext } from "react";

export const ToastContext = createContext(() => {});

/** Mostra uma notificação curta: toast("Salvo") ou toast("Falhou", "erro"). */
export function useToast() {
  return useContext(ToastContext);
}
