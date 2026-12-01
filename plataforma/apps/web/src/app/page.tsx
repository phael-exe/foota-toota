import { TelaInicio } from "@/components/telas/inicio";

export default async function HomePage({
  searchParams,
}: {
  searchParams: Promise<{ login?: string }>;
}) {
  const { login } = await searchParams;
  return <TelaInicio loginFalhou={login === "falhou"} />;
}
