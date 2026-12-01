"""Clientes do GCP para as tasks, com as credenciais da conexão do Airflow
(na VM, a service account dela). Só os DAGs importam este módulo."""

from __future__ import annotations

from itertools import islice

from airflow.providers.google.cloud.hooks.bigquery import BigQueryHook
from airflow.providers.google.common.hooks.base_google import GoogleBaseHook
from google.cloud import bigquery, dataflow_v1beta3, run_v2

from foota.config import API, CONEXAO, JOB_DATAFLOW, PROJETO, REGIAO


def credenciais():
    return GoogleBaseHook(gcp_conn_id=CONEXAO).get_credentials()


def cliente_bigquery() -> bigquery.Client:
    hook = BigQueryHook(gcp_conn_id=CONEXAO, use_legacy_sql=False)
    return hook.get_client(project_id=PROJETO)


def nome_servico_api() -> str:
    return f"projects/{PROJETO}/locations/{REGIAO}/services/{API}"


def url_api() -> str:
    cliente = run_v2.ServicesClient(credentials=credenciais())
    return cliente.get_service(name=nome_servico_api()).uri


def jobs_dataflow(limite: int = 50) -> list[dataflow_v1beta3.Job]:
    """Os jobs do pipeline de streaming, ativos ou não, mais recentes antes."""
    cliente = dataflow_v1beta3.JobsV1Beta3Client(credentials=credenciais())
    pedido = dataflow_v1beta3.ListJobsRequest(
        project_id=PROJETO,
        location=REGIAO,
        filter=dataflow_v1beta3.ListJobsRequest.Filter.ALL,
    )
    jobs = islice(cliente.list_jobs(request=pedido), limite)
    return [j for j in jobs if j.name == JOB_DATAFLOW]


def job_dataflow_ativo() -> dataflow_v1beta3.Job | None:
    ativos = dataflow_v1beta3.JobState
    terminais = {
        ativos.JOB_STATE_DONE,
        ativos.JOB_STATE_FAILED,
        ativos.JOB_STATE_CANCELLED,
        ativos.JOB_STATE_DRAINED,
        ativos.JOB_STATE_UPDATED,
    }
    for job in jobs_dataflow():
        if job.current_state not in terminais:
            return job
    return None


def ligar_dataflow(ligado_por: str) -> str:
    """Sobe o job do streaming pelo Flex Template, se não houver um ativo, com
    o rótulo de quem ligou (foota.janela). Devolve o id do job."""
    from foota.config import (
        ASSINATURA_EVENTOS,
        BUCKET_STREAM,
        TEMPLATE_DATAFLOW,
    )
    from foota.janela import ROTULO

    ativo = job_dataflow_ativo()
    if ativo is not None:
        print(f"o job {ativo.id} já está em {ativo.current_state.name}")
        return ativo.id
    ambiente = dataflow_v1beta3.FlexTemplateRuntimeEnvironment(
        num_workers=1,
        max_workers=1,
        machine_type="n1-standard-1",
        enable_streaming_engine=True,
        temp_location=f"gs://{BUCKET_STREAM}/dataflow/temp",
        staging_location=f"gs://{BUCKET_STREAM}/dataflow/staging",
        additional_user_labels={"projeto": "foota-toota", ROTULO: ligado_por},
    )
    pedido = dataflow_v1beta3.LaunchFlexTemplateRequest(
        project_id=PROJETO,
        location=REGIAO,
        launch_parameter=dataflow_v1beta3.LaunchFlexTemplateParameter(
            job_name=JOB_DATAFLOW,
            container_spec_gcs_path=TEMPLATE_DATAFLOW,
            parameters={
                "api_url": url_api(),
                "subscription": ASSINATURA_EVENTOS,
            },
            environment=ambiente,
        ),
    )
    cliente = dataflow_v1beta3.FlexTemplatesServiceClient(
        credentials=credenciais()
    )
    job = cliente.launch_flex_template(request=pedido).job
    print(f"job {job.id} submetido ({ROTULO}={ligado_por})")
    return job.id


def drenar_dataflow() -> str | None:
    """Drena o job ativo: termina o que já leu e encerra. Os eventos novos
    esperam na assinatura. Devolve o id do job, ou None sem job ativo."""
    ativo = job_dataflow_ativo()
    if ativo is None:
        print("nenhum job ativo")
        return None
    cliente = dataflow_v1beta3.JobsV1Beta3Client(credentials=credenciais())
    cliente.update_job(
        request=dataflow_v1beta3.UpdateJobRequest(
            project_id=PROJETO,
            location=REGIAO,
            job_id=ativo.id,
            job=dataflow_v1beta3.Job(
                requested_state=dataflow_v1beta3.JobState.JOB_STATE_DRAINED
            ),
        )
    )
    print(f"job {ativo.id} drenando")
    return ativo.id


def api_min_instancias(minimo: int) -> int:
    """Com o streaming ligado, uma instância quente da API: a primeira
    predição não espera o cold start. Desligado, volta a zero.

    É o mínimo do serviço, não o da revisão: não cria revisão a cada vez que
    a janela abre ou fecha, não exige ler a imagem no Artifact Registry e um
    deploy novo da API não o zera."""
    from google.protobuf.field_mask_pb2 import FieldMask

    cliente = run_v2.ServicesClient(credentials=credenciais())
    servico = cliente.get_service(name=nome_servico_api())
    if servico.scaling.min_instance_count == minimo:
        print(f"modelo-api já está com mínimo de {minimo} instância(s)")
        return minimo
    servico.scaling.min_instance_count = minimo
    operacao = cliente.update_service(
        service=servico,
        update_mask=FieldMask(paths=["scaling.min_instance_count"]),
    )
    operacao.result(timeout=600)
    print(f"modelo-api com mínimo de {minimo} instância(s)")
    return minimo
