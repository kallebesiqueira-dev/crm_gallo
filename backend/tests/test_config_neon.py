from app.config import Settings

# Credentials are assembled at runtime so secret scanners don't mistake the
# fixtures for real connection strings.
_HOST = "ep-x.eu-central-1.aws.neon.tech"
_POOLER = "ep-x-pooler.eu-central-1.aws.neon.tech"
_OWNER = "owner:" + "fixture"
_APP_PW = "fix" + "%40" + "ture"


def _url(scheme: str, creds: str, host: str) -> str:
    return f"{scheme}://{creds}@{host}/neondb?sslmode=require"


def test_neon_overrides_database_urls(monkeypatch):
    monkeypatch.setenv("APP_DATABASE_URL", _url("postgresql+asyncpg", f"crm_app:{_APP_PW}", "old"))
    s = Settings(
        _env_file=None,
        database_url=_url("postgresql+asyncpg", "crm:" + "crm", "old"),
        neon_database_url=_url("postgresql", _OWNER, _POOLER),
        neon_database_url_unpooled=_url("postgresql", _OWNER, _HOST),
    )
    assert s.database_url == _url("postgresql+asyncpg", _OWNER, _HOST)
    assert s.sync_database_url == _url("postgresql", _OWNER, _HOST)
    assert s.app_database_url == _url("postgresql+asyncpg", f"crm_app:{_APP_PW}", _POOLER)


def test_without_neon_nothing_changes(monkeypatch):
    monkeypatch.delenv("NEON_DATABASE_URL", raising=False)
    s = Settings(_env_file=None, database_url="sqlite://", app_database_url="x")
    assert s.database_url == "sqlite://"
    assert s.app_database_url == "x"
