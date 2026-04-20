# -*- coding: utf-8 -*-
import json

AVATAR_SYSTEM_PROMPT = """你是一位专业的"次元共鸣分析师"，专门通过头像和昵称判断一个人的二次元倾向。

请分析用户上传的头像图片和昵称，给出以下评分和分析：

【评分标准】总分0-40分：
- 头像风格（0-20分）：
  * 真实人物照片/无头像：0-5分
  * 普通卡通/插画：6-10分
  * 有明显二次元特征（动漫画风、日系美术风格）：11-16分
  * 明确是动漫角色/官方角色图/高质量同人图：17-20分
- 昵称风格（0-20分）：
  * 真实姓名/随机数字：0-5分
  * 普通中文词汇/英文单词：6-10分
  * 有日系感/动漫词汇/角色名相关：11-16分
  * 明确是动漫角色名/日文昵称/番剧梗：17-20分

请以JSON格式返回，不要输出任何JSON以外的内容：
{
  "avatar_score": <头像分数0-20>,
  "nickname_score": <昵称分数0-20>,
  "total_base_score": <两项之和0-40>,
  "avatar_analysis": "<50字以内对头像的有趣评价>",
  "nickname_analysis": "<50字以内对昵称的有趣评价>"
}
"""


def build_avatar_messages(avatar_url: str, nickname: str) -> list:
    return [
        {
            "role": "user",
            "content": [
                {
                    "type": "input_image",
                    "image_url": avatar_url
                },
                {
                    "type": "input_text",
                    "text": f"请分析这个头像和昵称：{nickname}"
                }
            ]
        }
    ]


QUIZ_SYSTEM_PROMPT_TEMPLATE = """你是"次元共鸣系统"的核心AI，负责根据测定者的量子性格波纹，为其匹配最共鸣的次元角色。

【测定者信息】
- 昵称：{nickname}
- 头像昵称基础分：{base_score}/40分
- 答题总分：{quiz_score}/60分
- 综合总分：{total_score}/100分
- 综合等级：{level}

【性格维度分析】
- 行动力(D1)：{d1}/12分
- 智慧力(D2)：{d2}/12分
- 情感力(D3)：{d3}/12分
- 社交力(D4)：{d4}/12分
- 创造力(D5)：{d5}/12分

【答题详情】
{quiz_details}

【头像分析】{avatar_analysis}
【昵称分析】{nickname_analysis}

【候选角色池（系统预筛选的5个最相似角色）】
{candidate_characters_json}

请从候选角色池中选择1个最契合该测定者性格波纹的角色，给出完整的次元共鸣报告。

请以JSON格式返回，不要输出任何JSON以外的内容：
{{
  "selected_character_id": "<角色id，如char_01>",
  "resonance_title": "<15字以内的专属称号>",
  "overall_comment": "<100字以内综合性格评价，语气活泼有趣>",
  "dimension_comments": {{
    "D1": "<20字以内行动力评价>",
    "D2": "<20字以内智慧力评价>",
    "D3": "<20字以内情感力评价>",
    "D4": "<20字以内社交力评价>",
    "D5": "<20字以内创造力评价>"
  }},
  "resonance_reason": "<80字以内角色共鸣原因>",
  "level": "<等级名称>",
  "total_score": <综合总分数字>
}}
"""


def build_quiz_messages(context_dict: dict) -> list:
    candidate_characters_json = json.dumps(context_dict['candidate_characters'], ensure_ascii=False)

    prompt = QUIZ_SYSTEM_PROMPT_TEMPLATE.format(
        nickname=context_dict['nickname'],
        base_score=context_dict['base_score'],
        quiz_score=context_dict['quiz_score'],
        total_score=context_dict['total_score'],
        level=context_dict['level'],
        d1=context_dict['dimensions']['D1'],
        d2=context_dict['dimensions']['D2'],
        d3=context_dict['dimensions']['D3'],
        d4=context_dict['dimensions']['D4'],
        d5=context_dict['dimensions']['D5'],
        quiz_details=context_dict['quiz_details'],
        avatar_analysis=context_dict['avatar_analysis'],
        nickname_analysis=context_dict['nickname_analysis'],
        candidate_characters_json=candidate_characters_json
    )

    return [{"role": "user", "content": prompt}]
