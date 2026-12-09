import { ChevronLeft, ChevronRight } from "lucide-react";
import { deslocarPeriodo, mesAtual, nomePeriodo } from "../../lib/format";

export function MonthPicker({ valor, aoMudar }) {
  const atual = mesAtual();
  return (
    <div className="seletor-mes" role="group" aria-label="Mês de referência">
      <button
        type="button"
        className="botao-icone"
        onClick={() => aoMudar(deslocarPeriodo(valor, -1))}
        aria-label="Mês anterior"
      >
        <ChevronLeft size={18} />
      </button>
      <label className="seletor-mes-rotulo">
        <span aria-live="polite">{nomePeriodo(valor)}</span>
        <input
          type="month"
          value={valor}
          onChange={(evento) => evento.target.value && aoMudar(evento.target.value)}
          aria-label="Escolher mês"
        />
      </label>
      <button
        type="button"
        className="botao-icone"
        onClick={() => aoMudar(deslocarPeriodo(valor, 1))}
        aria-label="Próximo mês"
      >
        <ChevronRight size={18} />
      </button>
      {valor !== atual && (
        <button type="button" className="seletor-mes-hoje" onClick={() => aoMudar(atual)}>
          Mês atual
        </button>
      )}
    </div>
  );
}
