# -*- coding: utf-8 -*-
import os
import uuid
from dotenv import load_dotenv

load_dotenv()


class TosServiceError(Exception):
    pass


def _get_tos_client():
    try:
        import tos
        ak = os.environ.get("VOLC_ACCESS_KEY")
        sk = os.environ.get("VOLC_SECRET_KEY")
        endpoint = os.environ.get("VOLC_TOS_ENDPOINT")
        region = os.environ.get("VOLC_TOS_REGION")

        if not all([ak, sk, endpoint, region]):
            raise TosServiceError("TOS配置缺失，请检查.env文件")

        client = tos.TosClientV2(
            ak=ak,
            sk=sk,
            region=region,
            endpoint=endpoint
        )
        return client
    except ImportError:
        raise TosServiceError("请安装tos库: pip install tos")


def upload_avatar_to_tos(file_content: bytes, file_ext: str = "jpg") -> tuple:
    try:
        import tos as tos_lib

        tos_client = _get_tos_client()
        bucket_name = os.environ.get("VOLC_TOS_BUCKET_NAME")
        prefix = os.environ.get("VOLC_TOS_AVATAR_PREFIX", "temp-avatars/")
        expire_seconds = int(os.environ.get("VOLC_TOS_SIGN_EXPIRE", 3600))

        object_key = f"{prefix}{uuid.uuid4().hex}.{file_ext}"

        tos_client.put_object(bucket_name, object_key, content=file_content)

        pre_signed_url = tos_client.pre_signed_url(
            http_method=tos_lib.HttpMethodType.Http_Method_Get,
            bucket=bucket_name,
            key=object_key,
            expires=expire_seconds
        ).signed_url

        return pre_signed_url, object_key

    except Exception as e:
        raise TosServiceError(f"头像上传TOS失败：{str(e)}") from e


def delete_avatar_from_tos(object_key: str) -> bool:
    try:
        tos_client = _get_tos_client()
        bucket_name = os.environ.get("VOLC_TOS_BUCKET_NAME")
        tos_client.delete_object(bucket_name, object_key)
        return True
    except Exception as e:
        print(f"TOS临时头像删除失败：{str(e)}")
        return False
