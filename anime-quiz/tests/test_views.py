# -*- coding: utf-8 -*-
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
os.environ['ALLOWED_HOSTS'] = 'localhost,127.0.0.1,testserver,0.0.0.0'
os.environ['DEBUG'] = 'True'

import django
from django.conf import settings
if not settings.configured:
    django.setup()
else:
    from importlib import reload
    from importlib import import_module
    import config.settings as config_settings
    reload(config_settings)
    from django.conf import settings
    settings.ALLOWED_HOSTS = ['localhost', '127.0.0.1', 'testserver', '0.0.0.0']

from django.test import Client


def test_homepage():
    print("\n[TEST] Homepage access...")
    client = Client()
    response = client.get('/')
    assert response.status_code == 200, f"Status code not 200: {response.status_code}"
    content = response.content.decode('utf-8')
    assert '识界测定' in content, "Homepage content missing"
    print("[OK] Homepage accessible")


def test_analyze_avatar_no_file():
    print("\n[TEST] analyze-avatar with no file...")
    client = Client()
    response = client.post('/api/analyze-avatar/')
    assert response.status_code == 400, f"Status code not 400: {response.status_code}"
    data = json.loads(response.content)
    assert data['success'] == False, "Should return failure"
    print("[OK] Returns 400 when no file")


def test_analyze_quiz_invalid_json():
    print("\n[TEST] analyze-quiz with invalid JSON...")
    client = Client()
    response = client.post(
        '/api/analyze-quiz/',
        data='not json',
        content_type='application/json'
    )
    assert response.status_code == 500, f"Status code not 500: {response.status_code}"
    print("[OK] Returns 500 for invalid JSON")


def test_analyze_quiz_missing_params():
    print("\n[TEST] analyze-quiz with missing params...")
    client = Client()
    response = client.post(
        '/api/analyze-quiz/',
        data=json.dumps({}),
        content_type='application/json'
    )
    assert response.status_code == 400, f"Status code not 400: {response.status_code}"
    print("[OK] Returns 400 for missing params")


if __name__ == "__main__":
    test_homepage()
    test_analyze_avatar_no_file()
    test_analyze_quiz_invalid_json()
    test_analyze_quiz_missing_params()
    print("\nAll view tests passed!")
