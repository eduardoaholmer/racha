import { CartoesCard } from "./visao-geral/CartoesCard";
import { ContasPagarCard } from "./visao-geral/ContasPagarCard";

/** Aba "Contas" do celular: o que vence no mês e as faturas, lado a lado no desktop. */
export function ContasDoMesPage() {
  return (
    <div className="grade-2" style={{ alignItems: "start" }}>
      <ContasPagarCard />
      <CartoesCard />
    </div>
  );
}
