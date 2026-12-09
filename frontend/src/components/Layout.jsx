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
          <Outlet />
        </main>
        <BarraAbas />
      </div>
      </FilaProvider>
    </MesProvider>
  );
}
