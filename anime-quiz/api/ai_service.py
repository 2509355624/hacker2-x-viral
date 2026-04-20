# -*- coding: utf-8 -*-
import os


class AIServiceError(Exception):
    pass


def call_ai(messages: list) -> str:
    try:
        from openai import OpenAI

        api_key = os.environ.get('ARK_API_KEY')
        if not api_key:
            raise AIServiceError("ARK_API_KEY未配置")

        client = OpenAI(
            base_url='https://ark.cn-beijing.volces.com/api/v3',
            api_key=api_key,
        )

        model = os.environ.get('VOLC_MODEL_NAME', 'doubao-seed-2-0-pro-260215')

        response = client.responses.create(
            model=model,
            input=messages,
            extra_body={
                "thinking": {"type": "disabled"},
            },
        )

        return response.output_text

    except Exception as e:
        raise AIServiceError(f"AI服务调用失败：{str(e)}")
