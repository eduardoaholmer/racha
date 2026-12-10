import { useAuth } from "../context/AuthContext";
import { useFila } from "../context/FilaContext";
import { useToast } from "../context/ToastContext";

/** Sair apaga os dados do aparelho, inclusive a fila offline: com lançamentos pendentes, pede confirmação. */
export function useSair() {
  const { logout } = useAuth();
  const { pendentes } = useFila();
  const avisar = useToast();
  return () => {
    if (!pendentes) return logout();
    const texto = pendentes === 1 ? "1 lançamento ainda não foi enviado" : `${pendentes} lançamentos ainda não foram enviados`;
    avisar(`${texto}. Se sair agora, ${pendentes === 1 ? "ele se perde" : "eles se perdem"}.`, {
      tipo: "erro",
      duracao: 0,
      acao: { rotulo: "Sair mesmo assim", fazer: logout },
    });
  };
}
