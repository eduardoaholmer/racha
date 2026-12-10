import { useEffect } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { AssistentePage } from "./pages/AssistentePage";
import { AutomacoesPage } from "./pages/AutomacoesPage";
import { ContaPage } from "./pages/ContaPage";
import { CartoesPage } from "./pages/CartoesPage";
import { CategoriasPage } from "./pages/CategoriasPage";
import { ContasDaCasaPage } from "./pages/ContasDaCasaPage";
import { ContasDoMesPage } from "./pages/ContasDoMesPage";
import { ConvitePage } from "./pages/ConvitePage";
import { useToast } from "./context/ToastContext";
import { iniciarPwa } from "./lib/pwa";
import { ImportarPage } from "./pages/ImportarPage";
import { LoginPage } from "./pages/LoginPage";
import { NossaCasaPage } from "./pages/NossaCasaPage";
import { NotificacoesPage } from "./pages/NotificacoesPage";
import { NossaRendaPage } from "./pages/NossaRendaPage";
import { NossaReservaPage } from "./pages/NossaReservaPage";
import { RegisterPage } from "./pages/RegisterPage";
import { TransacoesPage } from "./pages/TransacoesPage";
import { VisaoGeralPage } from "./pages/visao-geral/VisaoGeralPage";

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
