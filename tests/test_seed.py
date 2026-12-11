import importlib

import pytest


@pytest.fixture
def seed_module(tmp_path, monkeypatch):
    monkeypatch.setenv('DATABASE_PATH', str(tmp_path / 'seed.db'))
    import database
    importlib.reload(database)
    import seed
    importlib.reload(seed)
    return seed


def _owner_email(seed_module):
    import database as db
    conn = db.get_connection()
    row = conn.execute("SELECT email, role FROM users WHERE username = 'owner'").fetchone()
    conn.close()
    return row['email'], row['role']


def test_owner_gets_the_demo_email_by_default(seed_module, monkeypatch):
    monkeypatch.delenv('SEED_OWNER_EMAIL', raising=False)
    seed_module.main()
    assert _owner_email(seed_module) == ('owner@library.demo', 'owner')


def test_owner_email_can_be_set_from_the_environment(seed_module, monkeypatch):
    monkeypatch.setenv('SEED_OWNER_EMAIL', '  Me@Example.com ')
    seed_module.main()
    assert _owner_email(seed_module) == ('me@example.com', 'owner')


def test_invalid_owner_email_falls_back_to_the_demo_address(seed_module, monkeypatch):
    monkeypatch.setenv('SEED_OWNER_EMAIL', 'not-an-email')
    seed_module.main()
    assert _owner_email(seed_module) == ('owner@library.demo', 'owner')
