# -*- coding: utf-8 -*-
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()

from api.ai_service import call_ai, AIServiceError


def test_ai_configured():
    api_key = os.environ.get('ARK_API_KEY')
    if not api_key or api_key == "your_ark_api_key_here":
        print("[SKIP] ARK_API_KEY not configured")
        return
    print("[OK] ARK_API_KEY configured")


def test_ai_simple_call():
    print("\n[TEST] AI simple call...")
    messages = [{"role": "user", "content": "请回复'测试成功'"}]
    try:
        response = call_ai(messages)
        print(f"[OK] AI response: {response}")
    except Exception as e:
        print(f"[FAIL] Call failed: {e}")


def test_ai_with_system_prompt():
    print("\n[TEST] AI with system prompt...")
    messages = [
        {"role": "system", "content": "你是一个助手，只回复'测试成功'"},
        {"role": "user", "content": "你好"}
    ]
    try:
        response = call_ai(messages)
        print(f"[OK] AI response: {response}")
    except Exception as e:
        print(f"[FAIL] Call failed: {e}")


def test_ai_multimodal():
    print("\n[TEST] Multimodal call...")
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "input_text", "text": "请回复'多模态测试OK'"}
            ]
        }
    ]
    try:
        response = call_ai(messages)
        print(f"[OK] Multimodal response: {response}")
    except Exception as e:
        print(f"[FAIL] Call failed: {e}")


if __name__ == "__main__":
    test_ai_configured()
    test_ai_simple_call()
    test_ai_with_system_prompt()
    test_ai_multimodal()
