# ADR 0018: Banco no Cloud SQL

- **Status:** Proposto
- **Data:** 2026-12-02

## Contexto

O Postgres roda em container numa VM e2-micro do nível gratuito (`infra/database.tf`), numa zona só
(`us-central1-a`), com um disco `pd-standard` e um `pg_dump` diário às 06:00 UTC para o bucket
`smart-soccer-hub-backups`, que guarda 14 dias (`infra/db-cloud-init.yaml`). Funciona e não custa
nada, mas:

- **a perda máxima é de 24 h** (RPO): entre um dump e outro, nada mais é guardado;
- **ninguém fica sabendo se o backup falhar:** o cron escreve no log da VM, sem alerta;
- **o restore nunca foi testado:** não há prova de que um dump volta inteiro;
- **a VM é um ponto único:** a zona, o disco e o próprio Docker. Reiniciar a VM derruba a API até o
  container subir, e a atualização do COS é por conta dele;
- **o banco passou a guardar o que as pessoas escrevem** (as conversas do chat, ADR 0015), além das
  contas e sessões (ADR 0004). Perder um dia agora é perder conversas.

Os números de hoje: a API roda em até 2 instâncias no Cloud Run, e o job `soccer-hub-migrate` roda o
`alembic upgrade head` (o servidor no Cloud Run não migra: o `command` do serviço sobe só a API). O
banco tem poucos MB (`users`, `sessions`, `conversas` e `alembic_version`).

## Decisão

1. **O Postgres vai para o Cloud SQL** (`infra/cloudsql.tf`): instância `soccer-hub-pg`,
   `POSTGRES_18` (a mesma versão maior da VM, `postgres:18.6-alpine`), edição **Enterprise** no tier
   **`db-f1-micro`** (núcleo compartilhado, 0,6 GB), zonal, em `us-central1`, com disco SSD de 10 GB
   (crescimento automático até 20 GB).
2. **Backup e recuperação:** backup automático diário às 06:00 UTC (7 guardados) e **recuperação a
   qualquer ponto (PITR)** com 7 dias de logs de transação. O RPO cai de 24 h para minutos, e o
   backup passa a ser do Google, visível no console e no `gcloud sql backups list`.
3. **Proteção:** `deletion_protection` no Terraform e no GCP (`deletion_protection_enabled`),
   `prevent_destroy` na instância, no banco e no segredo, e `deletion_policy = "ABANDON"` no banco e
   no usuário. Manutenção aos domingos, 07:00 UTC (04:00 em Brasília), na trilha `stable`. O Query
   Insights fica ligado (gratuito na Enterprise).
4. **Rede sem VPC nova:** IP público **sem nenhuma rede autorizada**, com o `ssl_mode` em
   `TRUSTED_CLIENT_CERTIFICATE_REQUIRED`. Ninguém conecta direto; a API e o job usam o **conector
   embutido do Cloud Run** (o volume `cloud_sql_instance`, com o socket em
   `/cloudsql/smart-soccer-hub:us-central1:soccer-hub-pg`), e quem administra usa o
   `cloud-sql-proxy`. Os dois autorizam pelo IAM (`roles/cloudsql.client`, dado à conta da API, que
   é também a do job) e usam certificado de cliente.
5. **A senha nunca vai para o state:** ela é um `ephemeral "random_password"`, enviada ao usuário
   (`password_wo`) e ao segredo novo `database-url-cloudsql` (`secret_data_wo`) como argumentos
   write-only, no mesmo apply. Trocar a senha é incrementar `local.cloudsql_senha_versao`. O segredo
   `database-url` da VM fica como está, para a volta.
6. **A virada é uma linha:** `local.banco` (`"vm"` ou `"cloudsql"`, no `cloudsql.tf`) escolhe o
   `DATABASE_URL` e liga o volume do Cloud SQL na API e no job. A VM, o disco, o bucket e o cron de
   backup ficam até um PR de limpeza, depois de o Cloud SQL se provar.
7. **O pool fica explícito** (`db.py`): `pool_size = 5` e `max_overflow = 3`, até 8 conexões por
   instância. O `max_connections` do `db-f1-micro` é 25 (declarado na instância): 2 × 8 da API + 1 do
   job + 3 reservadas ao superusuário + o admin cabem. Na VM (40), também.

## Custo

Preços de tabela do `us-central1` (conferir na [página de preços](https://cloud.google.com/sql/pricing)
antes do apply). O Cloud SQL não tem nível gratuito, e o núcleo compartilhado não tem desconto por uso
contínuo.

| Item                                            | Mensal (US$)     |
| ----------------------------------------------- | ---------------- |
| `db-f1-micro` (US$ 0,0105/h × 730 h)            | ~7,70            |
| SSD, 10 GB × US$ 0,17                           | 1,70             |
| Backups e logs do PITR (US$ 0,08/GB, poucos MB) | < 0,50           |
| Saída de rede para o Cloud Run (mesma região)   | 0                |
| **Total**                                       | **~10 (~R$ 60)** |

Com `db-g1-small` (1,7 GB, 50 conexões), seriam ~US$ 28/mês. Durante a transição, a VM segue no nível
gratuito; a limpeza não muda a conta.

## Plano de migração

Quem roda é quem administra o projeto (dono), com `gcloud`, `terraform` 1.16.5, o
[`cloud-sql-proxy`](https://cloud.google.com/sql/docs/postgres/sql-proxy) v2 e os clientes do Postgres
18 (`pg_restore` e `psql`; ou a imagem `postgres:18.6-alpine`). O `alembic` com o psycopg assíncrono
não roda no Windows: use Linux, macOS, WSL ou o Cloud Shell.

### 1. Preparar (sem parada)

```sh
cd plataforma/infra
terraform init                  # baixa o provider random (o lockfile já tem os hashes)
terraform plan                  # só criações: API do sqladmin, instância, banco, usuário,
                                # segredo e versão, 2 permissões. API e job: sem mudança.
terraform apply                 # a instância leva ~10 min
gcloud sql instances describe soccer-hub-pg \
  --format='value(state,databaseVersion,settings.tier,settings.edition)'
```

Se o `plan` mostrar mudança na API ou no job com `banco = "vm"`, pare: o código não descreve o que
está no ar.

### 2. Ensaiar o restore (sem parada)

O ensaio prova o caminho e, de quebra, o backup da VM, que nunca foi testado.

```sh
gcloud sql databases create soccer_hub_ensaio --instance=soccer-hub-pg
gcloud storage ls gs://smart-soccer-hub-backups/soccer_hub/ | tail -1      # o dump mais recente
gcloud storage cp gs://smart-soccer-hub-backups/soccer_hub/<STAMP>.dump ./ensaio.dump

cloud-sql-proxy smart-soccer-hub:us-central1:soccer-hub-pg --port 6543 &   # outro terminal
export PGHOST=127.0.0.1 PGPORT=6543 PGUSER=soccer_hub
export PGPASSWORD="$(gcloud secrets versions access latest --secret=database-url-cloudsql \
  | sed -E 's#^[^/]+//[^:]+:([^@]+)@.*#\1#')"

pg_restore --dbname=soccer_hub_ensaio --no-owner --no-privileges \
  --single-transaction --exit-on-error ensaio.dump
psql -d soccer_hub_ensaio -c 'SELECT count(*) FROM users' -c 'SELECT version_num FROM alembic_version'
gcloud sql databases delete soccer_hub_ensaio --instance=soccer-hub-pg
```

### 3. A janela (~30 min, avisada antes)

**3.1. Congelar a VM.** O banco passa a só leitura: o site segue no ar, mas login e gravação de
conversa falham até a virada (a gravação da conversa já não derruba o chat, ADR 0015).

```sh
VM="gcloud compute ssh soccer-hub-db --zone=us-central1-a --tunnel-through-iap --command"
$VM "docker exec postgres psql -U soccer_hub -d soccer_hub \
  -c 'ALTER DATABASE soccer_hub SET default_transaction_read_only = on' \
  -c \"SELECT pg_terminate_backend(pid) FROM pg_stat_activity
       WHERE datname = 'soccer_hub' AND pid <> pg_backend_pid()\""
```

**3.2. Dump pela própria VM**, com o script do backup (o mesmo `pg_dump -Fc`), e as contagens:

```sh
$VM "sudo systemctl start postgres-backup.service && \
     sudo journalctl -u postgres-backup.service -n 3 --no-pager"     # mostra soccer_hub/<STAMP>.dump
gcloud storage cp gs://smart-soccer-hub-backups/soccer_hub/<STAMP>.dump ./soccer_hub.dump

CONTAGEM="SELECT 'users', count(*)::text FROM users UNION ALL
          SELECT 'sessions', count(*)::text FROM sessions UNION ALL
          SELECT 'conversas', count(*)::text FROM conversas UNION ALL
          SELECT 'alembic', version_num FROM alembic_version"
$VM "docker exec postgres psql -U soccer_hub -d soccer_hub -Atc \"$CONTAGEM\"" > vm.txt
```

**3.3. Restaurar no Cloud SQL** (com o proxy e as variáveis do passo 2):

```sh
pg_restore --dbname=soccer_hub --no-owner --no-privileges \
  --single-transaction --exit-on-error soccer_hub.dump
psql -d soccer_hub -c 'ANALYZE'
psql -d soccer_hub -Atc "$CONTAGEM" > cloudsql.txt
diff vm.txt cloudsql.txt && echo iguais
```

**3.4. Conferir o schema com o Alembic**, de `plataforma/apps/api`:

```sh
export DATABASE_URL="postgresql+psycopg://soccer_hub:$PGPASSWORD@127.0.0.1:6543/soccer_hub"
uv run --locked alembic current       # o head
uv run --locked alembic check         # "No new upgrade operations detected."
unset DATABASE_URL
```

**3.5. Virar.** No `infra/cloudsql.tf`, `banco = "cloudsql"`, e:

```sh
terraform plan     # só a API e o job mudam: o volume /cloudsql e o DATABASE_URL
terraform apply
gcloud run jobs execute soccer-hub-migrate --region=us-central1 --wait   # nada a migrar; prova o job
```

**3.6. Verificar:**

```sh
curl -s https://soccer-hub-api-259292887756.us-central1.run.app/api/health
# {"status":"ok","database":"ok"}
gcloud run services logs read soccer-hub-api --region=us-central1 --limit=50
```

No site: entrar com o Google, abrir uma conversa antiga, fazer uma pergunta nova e ver que ela
aparece na lista. A virada vai num PR (o código é o estado), e a VM fica congelada, como reserva.

### 4. Voltar (rollback)

- **Antes de o Cloud SQL receber escrita que importe** (na janela ou logo depois): `banco = "vm"`,
  `terraform apply`, e descongelar a VM. O que foi escrito no Cloud SQL depois da virada se perde.

  ```sh
  $VM "docker exec postgres psql -U soccer_hub -d soccer_hub \
    -c 'ALTER DATABASE soccer_hub RESET default_transaction_read_only'"
  ```

- **Depois de dias no Cloud SQL:** o caminho inverso. Congelar o Cloud SQL (o mesmo
  `default_transaction_read_only = on`, pelo proxy), `pg_dump -Fc` pelo proxy, copiar para a VM
  (`gcloud compute scp --tunnel-through-iap`), `pg_restore --clean --if-exists` dentro do container,
  descongelar a VM, `banco = "vm"` e `terraform apply`.

### 5. Limpar (um PR à parte, depois de duas semanas estável)

Antes: ver ao menos um backup automático (`gcloud sql backups list --instance=soccer-hub-pg`) e testar
uma restauração de verdade, clonando a instância num ponto do tempo
(`gcloud sql instances clone soccer-hub-pg soccer-hub-pg-teste --point-in-time=...`) e apagando o
clone depois. Então, no Terraform:

- tirar a VM (`deletion_protection = false` e o `prevent_destroy` antes), o disco `pgdata` (com um
  snapshot antes, se quiser guardar), o `db-cloud-init.yaml` (e com ele o cron de backup), as regras
  de firewall do Postgres e do SSH, a conta `soccer-hub-db` e as permissões dela;
- tirar os segredos `db-password` e `database-url`, a `local.banco` e o ramo `"vm"`;
- tirar o `vpc_access` da API e do job (só o banco da VM o usava) e, se nada mais usar, a rede;
- o bucket de backups sai depois que o último dump expirar (14 dias), ou fica com uma cópia final.

## Alternativas consideradas

- **Manter a VM e consertar o backup** (alerta de falha, restore testado, arquivamento de WAL): grátis,
  mas é operar um banco à mão, numa zona só, com a manutenção por nossa conta.
- **`db-g1-small`:** o dobro de conexões e de memória, por ~US$ 28/mês. O banco é pequeno e o pool
  cabe no `db-f1-micro`; subir é trocar `local.cloudsql_tier`, com um reinício de ~1 min.
- **Enterprise Plus ou alta disponibilidade (REGIONAL):** SLA e failover, por várias vezes o custo. O
  núcleo compartilhado não tem SLA, mas a VM também não tinha.
- **IP privado (Private Service Access):** uma faixa reservada, o peering e a API do Service
  Networking para chegar ao mesmo ponto: sem rede autorizada, o IP público só aceita conectores.
- **Autenticação do banco pelo IAM:** sem senha nenhuma, mas o conector do Cloud Run não faz o login
  automático pelo IAM, e o Cloud SQL Python Connector não tem o psycopg assíncrono (só asyncpg). Seria
  um token de 1 h como senha, renovado num hook do SQLAlchemy, e as tabelas restauradas com outro
  dono. Com a senha write-only fora do state, o ganho não paga a mudança agora.
- **Outro provedor (Neon, Supabase, AlloyDB):** mais um fornecedor ou mais custo, para um banco de
  poucos MB.

## Consequências

- O RPO cai de 24 h para minutos (PITR), e o backup e o restore passam a ser do Google, testáveis
  com um clone.
- **A plataforma deixa de custar zero:** ~US$ 10/mês. Vale pôr um orçamento com alerta no faturamento
  (manual, como no ADR 0006).
- A manutenção do Postgres (versões menores, segurança) é do Google, na janela de domingo, com um
  reinício de segundos a minutos; o `pool_pre_ping` refaz as conexões.
- O `max_connections` (25) passa a ser o teto real: subir o `max_instance_count` da API ou o pool
  pede subir o tier antes.
- A conta da API ganha `roles/cloudsql.client` no projeto (o Cloud SQL não tem permissão por
  instância); hoje é a única instância.
- O valor do segredo `database-url-cloudsql` é escrito pelo Terraform, ao contrário dos outros, mas
  como write-only, fora do state.
- O alerta de falha de backup continua por fazer: no Cloud SQL, um alerta do Cloud Monitoring sobre
  as operações de backup.
- A ordenação de texto pode mudar levemente (a imagem alpine usa o musl; o Cloud SQL, glibc/ICU): os
  índices são recriados no restore, então não há índice corrompido, só ordens de `ORDER BY` em texto
  que podem diferir.
