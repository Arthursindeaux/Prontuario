import { useNavigate } from "react-router-dom";
import { Box, Button, Center, Paper, Stack, Text, Title } from "@mantine/core";
import { useAuth } from "../lib/auth";

/**
 * Placeholder mínimo dos painéis por papel. Ainda NÃO é o dashboard real —
 * só confirma o ciclo: logar por e-mail → cair no painel certo. Mantém o
 * tema do login (fundo #F5F7FA, azul da marca #2563EB).
 */
export function PainelPlaceholder({ titulo }: { titulo: string }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <Box mih="100vh" bg="#F5F7FA">
      <Center mih="100vh" p="md">
        <Paper
          withBorder
          shadow="sm"
          radius={12}
          p="xl"
          w="100%"
          maw={420}
          style={{ borderColor: "#E9ECEF" }}
        >
          <Stack gap="md">
            <Title order={2} fw={700} c="brand.6">
              {titulo}
            </Title>
            {user && (
              <Text c="dimmed" size="lg">
                {user.name}
              </Text>
            )}
            <Button
              variant="light"
              radius="md"
              size="md"
              fw={700}
              onClick={handleLogout}
            >
              Sair
            </Button>
          </Stack>
        </Paper>
      </Center>
    </Box>
  );
}
