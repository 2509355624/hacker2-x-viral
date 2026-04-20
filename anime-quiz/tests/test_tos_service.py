# -*- coding: utf-8 -*-
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()

from api.tos_service import upload_avatar_to_tos, delete_avatar_from_tos, TosServiceError


def test_tos_configured():
    required_vars = ['VOLC_ACCESS_KEY', 'VOLC_SECRET_KEY', 'VOLC_TOS_BUCKET_NAME', 'VOLC_TOS_ENDPOINT']
    for var in required_vars:
        value = os.environ.get(var)
        if not value or f"your_volcengine_{var.lower()}_key" in value:
            print(f"[SKIP] {var} not configured with real value")
            return False
    print("[OK] All TOS config items filled")
    return True


def test_upload_small_image():
    print("\n[TEST] Upload small image to TOS...")
    test_image_data = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89'

    try:
        pre_signed_url, object_key = upload_avatar_to_tos(test_image_data, "png")
        print(f"[OK] Upload success!")
        print(f"  Object Key: {object_key}")
        print(f"  Pre-signed URL: {pre_signed_url[:80]}...")

        deleted = delete_avatar_from_tos(object_key)
        if deleted:
            print("[OK] Delete success!")
        else:
            print("[WARN] Delete returned False")

        return True
    except TosServiceError as e:
        print(f"[SKIP] TOS service unavailable: {e}")
        return False
    except Exception as e:
        print(f"[FAIL] Error: {e}")
        return False


if __name__ == "__main__":
    if test_tos_configured():
        test_upload_small_image()
