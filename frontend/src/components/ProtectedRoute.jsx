import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export function ProtectedRoute() {
  const { usuario, carregando } = useAuth();
  const location = useLocation();

  if (carregando) return <p className="vazio">Carregando…</p>;
  // Guarda o destino (ex.: um link de convite) para voltar a ele depois de entrar.
  if (!usuario) return <Navigate to="/login" replace state={{ de: location }} />;

  return <Outlet />;
}
