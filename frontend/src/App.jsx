import { lazy, useEffect } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { ConvitePage } from "./pages/ConvitePage";
import { useToast } from "./context/ToastContext";
import { iniciarPwa } from "./lib/pwa";
import { LoginPage } from "./pages/LoginPage";
import { RegisterPage } from "./pages/RegisterPage";
import { VisaoGeralPage } from "./pages/visao-geral/VisaoGeralPage";

// Login e Visão geral vêm no bundle inicial; as outras telas carregam sob demanda.
const AssistentePage = lazy(() => import("./pages/AssistentePage").then((m) => ({ default: m.AssistentePage })));
const AutomacoesPage = lazy(() => import("./pages/AutomacoesPage").then((m) => ({ default: m.AutomacoesPage })));
const ContaPage = lazy(() => import("./pages/ContaPage").then((m) => ({ default: m.ContaPage })));
const CartoesPage = lazy(() => import("./pages/CartoesPage").then((m) => ({ default: m.CartoesPage })));
const CategoriasPage = lazy(() => import("./pages/CategoriasPage").then((m) => ({ default: m.CategoriasPage })));
const ContasDaCasaPage = lazy(() => import("./pages/ContasDaCasaPage").then((m) => ({ default: m.ContasDaCasaPage })));
const ContasDoMesPage = lazy(() => import("./pages/ContasDoMesPage").then((m) => ({ default: m.ContasDoMesPage })));
const ImportarPage = lazy(() => import("./pages/ImportarPage").then((m) => ({ default: m.ImportarPage })));
const NossaCasaPage = lazy(() => import("./pages/NossaCasaPage").then((m) => ({ default: m.NossaCasaPage })));
const NotificacoesPage = lazy(() => import("./pages/NotificacoesPage").then((m) => ({ default: m.NotificacoesPage })));
const NossaRendaPage = lazy(() => import("./pages/NossaRendaPage").then((m) => ({ default: m.NossaRendaPage })));
const NossaReservaPage = lazy(() => import("./pages/NossaReservaPage").then((m) => ({ default: m.NossaReservaPage })));
const TransacoesPage = lazy(() => import("./pages/TransacoesPage").then((m) => ({ default: m.TransacoesPage })));

function usePwa() {
  const avisar = useToast();
  useEffect(() => {
    iniciarPwa({
      aoAtualizar: (atualizar) =>
        avisar("Nova versão do Racha disponível", { duracao: 0, acao: { rotulo: "Atualizar", fazer: atualizar } }),
    });
  }, [avisar]);
}

export default function App() {
  usePwa();
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/cadastro" element={<RegisterPage />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<Layout />}>
          <Route path="/" element={<VisaoGeralPage />} />
          <Route path="/transacoes" element={<TransacoesPage />} />
          <Route path="/cartoes" element={<CartoesPage />} />
          <Route path="/casa" element={<NossaCasaPage />} />
          <Route path="/reserva" element={<NossaReservaPage />} />
          <Route path="/renda" element={<NossaRendaPage />} />
          <Route path="/categorias" element={<CategoriasPage />} />
          <Route path="/contas" element={<ContasDaCasaPage />} />
          <Route path="/contas-do-mes" element={<ContasDoMesPage />} />
          <Route path="/importar" element={<ImportarPage />} />
          <Route path="/avisos" element={<NotificacoesPage />} />
          <Route path="/automacoes" element={<AutomacoesPage />} />
          <Route path="/pergunte" element={<AssistentePage />} />
          <Route path="/conta" element={<ContaPage />} />
          <Route path="/convite/:codigo" element={<ConvitePage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
