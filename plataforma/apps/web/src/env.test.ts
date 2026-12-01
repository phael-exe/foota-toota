import { InvalidEnvError, parseEnv } from "./env";

it("aceita a URL interna da API", () => {
  expect(parseEnv({ API_INTERNAL_URL: "http://localhost:8000" }).API_INTERNAL_URL).toBe(
    "http://localhost:8000",
  );
});

it.each([undefined, "", "   ", "nao-e-url"])("recusa API_INTERNAL_URL %j", (value) => {
  expect(() => parseEnv({ API_INTERNAL_URL: value })).toThrow(InvalidEnvError);
});

it("trata valor vazio como ausente", () => {
  // Os env/*.env deixam vazio o que o deploy injeta: vazio precisa dar o mesmo erro de "faltando".
  const issuesOf = (value: string | undefined) => {
    try {
      parseEnv({ API_INTERNAL_URL: value });
    } catch (error) {
      return (error as InvalidEnvError).issues;
    }
  };
  expect(issuesOf("   ")).toEqual(issuesOf(undefined));
});
