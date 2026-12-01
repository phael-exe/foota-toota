from soccer_hub_logs import REDACTED, redact_sensitive


def test_segredo_sai_redigido_e_metrica_de_tokens_fica() -> None:
    evento = redact_sensitive(
        None,
        "info",
        {"api_key": "sk-ant", "headers": [("authorization", "Bearer x")], "input_tokens": 120},
    )
    assert evento["api_key"] == REDACTED
    assert evento["headers"] == [("authorization", REDACTED)]
    assert evento["input_tokens"] == 120
