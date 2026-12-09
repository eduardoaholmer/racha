import { Outlet } from "react-router-dom";
import { MesProvider } from "../context/MesContext";
import { CabecalhoMes } from "./CabecalhoMes";
import { Sidebar } from "./Sidebar";

export function Layout() {
  return (
    <MesProvider>
      <div className="app">
        <Sidebar />
        <main className="principal">
          <CabecalhoMes />
          <Outlet />
        </main>
      </div>
    </MesProvider>
  );
}
