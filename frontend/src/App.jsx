import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { LoginPage } from "./pages/LoginPage";
import { RegisterPage } from "./pages/RegisterPage";

// As telas internas carregam sob demanda. O gráfico só é baixado no painel.
const DashboardPage = lazy(() => import("./pages/DashboardPage"));
const TransacoesPage = lazy(() => import("./pages/TransacoesPage"));
const CategoriasPage = lazy(() => import("./pages/CategoriasPage"));

function CarregandoPagina() {
  return (
    <div className="pagina" aria-busy="true">
      <div className="skeleton" style={{ width: 240, height: 40 }} />
      <div className="skeleton" style={{ height: 168, marginTop: 28, borderRadius: 20 }} />
    </div>
  );
}

function sobDemanda(Pagina) {
  return (
    <Suspense fallback={<CarregandoPagina />}>
      <Pagina />
    </Suspense>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/cadastro" element={<RegisterPage />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<Layout />}>
          <Route path="/" element={sobDemanda(DashboardPage)} />
          <Route path="/transacoes" element={sobDemanda(TransacoesPage)} />
          <Route path="/categorias" element={sobDemanda(CategoriasPage)} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
