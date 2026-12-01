import type { Metadata } from "next";
import { Pagina } from "@/components/telas/partes";

export const metadata: Metadata = {
  title: "Política de Privacidade",
  description: "Quais dados o Smart Soccer Hub guarda de quem entra com o Google e para quê.",
};

const CONTACT = "wagnervicwv@gmail.com";

export default function PrivacyPage() {
  return (
    <Pagina className="max-w-3xl gap-6">
      <h1 className="text-title-lg">Política de Privacidade</h1>
      <p className="text-body-sm text-ink-muted">Atualizada em 17/11/2026.</p>

      <section className="flex flex-col gap-2">
        <h2 className="text-title">Quais dados guardamos</h2>
        <p>
          Quando você entra com o Google, recebemos e guardamos o seu <strong>nome</strong>, o seu{" "}
          <strong>e-mail</strong>, a sua <strong>foto de perfil</strong> e o identificador da sua
          conta Google. Se você escolher um time do coração, guardamos também qual é o time. Não
          temos acesso à sua senha, aos seus e-mails nem a nenhum outro dado da sua conta.
        </p>
      </section>

      <section className="flex flex-col gap-2">
        <h2 className="text-title">As suas conversas com o assistente</h2>
        <p>
          O que você pergunta ao assistente e o que ele responde (o texto e o vídeo que ele traz)
          ficam guardados na sua conta, para você abrir as conversas antigas em qualquer
          dispositivo. Guardamos no máximo 50 conversas, e cada uma vale por 90 dias: depois disso,
          ou quando passar do limite, as mais antigas são apagadas. Você apaga uma conversa ou todas
          quando quiser, pela lista de conversas do chat. Quem administra o banco da plataforma
          consegue ler essas conversas, então não escreva ali o que não quer que seja guardado.
        </p>
      </section>

      <section className="flex flex-col gap-2">
        <h2 className="text-title">Para que usamos</h2>
        <p>
          Só para identificar quem está logado, mostrar o seu nome e a sua foto no site e
          personalizar a página do seu time. Você troca ou remove o time a qualquer momento. Também
          guardamos a sessão de login, que vence depois de 7 dias ou quando você clica em
          &quot;Sair&quot;.
        </p>
      </section>

      <section className="flex flex-col gap-2">
        <h2 className="text-title">Onde ficam e com quem compartilhamos</h2>
        <p>
          Os dados ficam no banco da plataforma, no Google Cloud. Não vendemos nem compartilhamos os
          seus dados com ninguém. O Smart Soccer Hub é um projeto acadêmico da disciplina PDM, da
          graduação em Inteligência Artificial da UFG.
        </p>
      </section>

      <section className="flex flex-col gap-2">
        <h2 className="text-title">Como apagar os seus dados</h2>
        <p>
          Para apagar a sua conta e todos os dados ligados a ela, mande um e-mail para{" "}
          <a href={`mailto:${CONTACT}`} className="underline">
            {CONTACT}
          </a>
          . Você também pode remover o acesso do Smart Soccer Hub a qualquer momento em{" "}
          <a
            href="https://myaccount.google.com/connections"
            className="underline"
            target="_blank"
            rel="noreferrer"
          >
            myaccount.google.com/connections
          </a>
          .
        </p>
      </section>
    </Pagina>
  );
}
