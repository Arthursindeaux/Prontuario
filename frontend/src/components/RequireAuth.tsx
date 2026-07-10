import type { ReactNode } from "react";
import { Navigate } from "react-router-dom";
import { Center, Loader } from "@mantine/core";
import { useAuth } from "../lib/auth";

/**
 * Barreira de rota:
 *  - enquanto o auth carrega (bootstrap do /me/), mostra um loader;
 *  - sem usuário, manda pro /login;
 *  - com usuário, renderiza a rota protegida.
 *
 * A trava REAL de dados vive no backend (queryset + permission). Aqui é só
 * navegação: evita piscar telas internas antes de sabermos quem é a pessoa.
 */
export function RequireAuth({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <Center mih="100vh" bg="#F5F7FA">
        <Loader color="brand" />
      </Center>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
}
