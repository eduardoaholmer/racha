import { AssinaturasCard } from "./AssinaturasCard";
import { CartoesCard } from "./CartoesCard";
import { ContasPagarCard } from "./ContasPagarCard";
import { DestaquesCard } from "./DestaquesCard";
import { DivisaoCard } from "./DivisaoCard";
import { MoradiaCard } from "./MoradiaCard";
import { SaldoPrevistoCard } from "./SaldoPrevistoCard";

export function VisaoGeralPage() {
  return (
    <div className="visao">
      <div className="visao-esq">
        <SaldoPrevistoCard />
        <div className="grade-2">
          <DivisaoCard />
          <CartoesCard />
        </div>
        <DestaquesCard />
      </div>
      <div className="visao-dir">
        <ContasPagarCard />
        <MoradiaCard />
        <AssinaturasCard />
      </div>
    </div>
  );
}
