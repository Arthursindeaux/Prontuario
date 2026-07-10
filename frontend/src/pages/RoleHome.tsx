import { Navigate } from "react-router-dom";
import { useAuth } from "../lib/auth";

/**
 * Destino de "/". Renderizado dentro do RequireAuth, então o usuário já
 * existe: só despacha para o painel do papel. É aqui que o switch de role
 * bate com a string exata vinda do /me/ ("doctor" / "secretary").
 */
export function RoleHome() {
  const { user } = useAuth();

  switch (user?.role) {
    case "doctor":
      return <Navigate to="/medico" replace />;
    case "secretary":
      return <Navigate to="/secretaria" replace />;
    default:
      return <Navigate to="/login" replace />;
  }
}
