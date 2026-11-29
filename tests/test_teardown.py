import runpy
import sys

from infrai import InfraiClient


def test_teardown_deletes_schedule_before_explicit_bucket(monkeypatch):
    calls = []
    monkeypatch.setenv('INFRAI_API_KEY', 'test')
    monkeypatch.setattr(sys, 'argv', ['register_cleanup.py', '--teardown', 'job-123', '--delete-bucket', 'test-media'])
    monkeypatch.setattr(InfraiClient, '_request', lambda self, method, path, **kwargs: calls.append((method, path)) or {})
    runpy.run_module('register_cleanup', run_name='__main__')
    assert calls == [('DELETE', '/v1/cron/delete/job-123'), ('DELETE', '/v1/storage/bucket/delete/test-media')]


def test_teardown_preserves_bucket_by_default(monkeypatch):
    calls = []
    monkeypatch.setenv('INFRAI_API_KEY', 'test')
    monkeypatch.setattr(sys, 'argv', ['register_cleanup.py', '--teardown', 'job-123'])
    monkeypatch.setattr(InfraiClient, '_request', lambda self, method, path, **kwargs: calls.append(path) or {})
    runpy.run_module('register_cleanup', run_name='__main__')
    assert calls == ['/v1/cron/delete/job-123']
