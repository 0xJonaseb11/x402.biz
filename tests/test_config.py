from x402_biz.config import get_settings


def test_app_port_reads_port_env(monkeypatch):
    monkeypatch.setenv("PORT", "10000")
    get_settings.cache_clear()
    try:
        assert get_settings().app_port == 10000
    finally:
        get_settings.cache_clear()
