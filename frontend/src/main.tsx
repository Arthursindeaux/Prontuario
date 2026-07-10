import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { MantineProvider } from "@mantine/core";

import "@mantine/core/styles.css";
import "./index.css";

import { theme } from "./theme";
import { AuthProvider } from "./lib/auth";
import { RequireAuth } from "./components/RequireAuth";
import { LoginPage } from "./pages/LoginPage";
import { CriarContaPage } from "./pages/CriarContaPage";
import { RoleHome } from "./pages/RoleHome";
import { MedicoPage } from "./pages/MedicoPage";
import { SecretariaPage } from "./pages/SecretariaPage";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <MantineProvider theme={theme}>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/criar-conta" element={<CriarContaPage />} />
            <Route
              path="/"
              element={
                <RequireAuth>
                  <RoleHome />
                </RequireAuth>
              }
            />
            <Route
              path="/medico"
              element={
                <RequireAuth>
                  <MedicoPage />
                </RequireAuth>
              }
            />
            <Route
              path="/secretaria"
              element={
                <RequireAuth>
                  <SecretariaPage />
                </RequireAuth>
              }
            />
          </Routes>
        </AuthProvider>
      </MantineProvider>
    </BrowserRouter>
  </StrictMode>,
);
