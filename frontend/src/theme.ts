import { createTheme, type MantineColorsTuple } from "@mantine/core";

// Escala azul da marca. O índice 6 (primaryShade padrão do Mantine) é o
// #2563EB pedido no protótipo — usado em logo, botão e links.
const brand: MantineColorsTuple = [
  "#eff6ff",
  "#dbeafe",
  "#bfdbfe",
  "#93c5fd",
  "#60a5fa",
  "#3b82f6",
  "#2563eb", // 6 → primário
  "#1d4ed8",
  "#1e40af",
  "#1e3a8a",
];

export const theme = createTheme({
  primaryColor: "brand",
  primaryShade: 6,
  colors: { brand },
});
