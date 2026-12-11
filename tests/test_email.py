import importlib

import pytest
import requests


class _Resp:
    def __init__(self, ok, status=200, text=''):
        self.ok = ok
        self.status_code = status
        self.text = text


@pytest.fixture
def mailer(client, monkeypatch):
    import app as app_module
    importlib.reload(app_module)
    monkeypatch.setattr(app_module, 'SENDGRID_API_KEY', 'sg-key')
    monkeypatch.setattr(app_module, 'SENDGRID_FROM', 'lib@example.com')
    monkeypatch.setattr(app_module, 'RESEND_API_KEY', 'resend-key')
    return app_module


def _record(monkeypatch, mailer, sendgrid_ok, resend_ok=True):
    urls = []

    def fake_post(url, **kwargs):
        urls.append(url)
        if 'sendgrid' in url:
            return _Resp(sendgrid_ok, 401, 'Maximum credits exceeded')
        return _Resp(resend_ok, 200 if resend_ok else 403)

    monkeypatch.setattr(mailer.requests, 'post', fake_post)
    return urls


def test_sendgrid_success_does_not_touch_resend(mailer, monkeypatch):
    urls = _record(monkeypatch, mailer, sendgrid_ok=True)
    assert mailer.send_email('a@example.com', 'Hi', '<p>x</p>') is True
    assert urls == ['https://api.sendgrid.com/v3/mail/send']


def test_falls_back_to_resend_when_sendgrid_refuses(mailer, monkeypatch):
    urls = _record(monkeypatch, mailer, sendgrid_ok=False)
    assert mailer.send_email('a@example.com', 'Hi', '<p>x</p>') is True
    assert urls == ['https://api.sendgrid.com/v3/mail/send', 'https://api.resend.com/emails']


def test_returns_false_when_every_provider_fails(mailer, monkeypatch):
    _record(monkeypatch, mailer, sendgrid_ok=False, resend_ok=False)
    assert mailer.send_email('a@example.com', 'Hi', '<p>x</p>') is False


def test_network_error_on_sendgrid_still_falls_back(mailer, monkeypatch):
    urls = []

    def fake_post(url, **kwargs):
        urls.append(url)
        if 'sendgrid' in url:
            raise requests.ConnectionError('down')
        return _Resp(True)

    monkeypatch.setattr(mailer.requests, 'post', fake_post)
    assert mailer.send_email('a@example.com', 'Hi', '<p>x</p>') is True
    assert urls[-1] == 'https://api.resend.com/emails'
