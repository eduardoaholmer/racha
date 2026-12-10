import { Suspense } from "react";
import { Outlet } from "react-router-dom";
import { FilaProvider } from "../context/FilaContext";
import { MesProvider } from "../context/MesContext";
import { BarraAbas } from "./BarraAbas";
import { CabecalhoMes } from "./CabecalhoMes";
import { Sidebar } from "./Sidebar";

export function Layout() {
  return (
    <MesProvider>
      <FilaProvider>
      <div className="app">
        <Sidebar />
        <main className="principal">
          <CabecalhoMes />
          <Suspense fallback={<div className="carregando-pagina" aria-busy="true" aria-label="Carregando" />}>
            <Outlet />
          </Suspense>
        </main>
        <BarraAbas />
      </div>
      </FilaProvider>
    </MesProvider>
  );
}
