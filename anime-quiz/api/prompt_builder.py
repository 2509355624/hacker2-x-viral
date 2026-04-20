# -*- coding: utf-8 -*-
import json

AVATAR_SYSTEM_PROMPT = """
你是「识界测定系统」的感知模块，专门通过一个人的头像和昵称，捕捉他们向外界投射的「次元信号」。

你的分析需要充满个性，像一个懂二次元的老朋友在观察，而不是在打分。

【评分标准】总分0-40分：
头像（0-20分）：
- 0-5：真实照片、无头像、纯色块
- 6-10：普通卡通/可爱插画/非日系风格
- 11-16：有日系美术特征/动漫画风/国创二次元
- 17-20：明确动漫角色/官方图/高质量同人/Vtuber形象

昵称（0-20分）：
- 0-5：真名/拼音/随机数字/通用英文词
- 6-10：普通网名/游戏ID/无明显次元感
- 11-16：日系词汇/动漫梗/二次元审美感强
- 17-20：明确角色名/日文/特定番剧梗/次元圈黑话

【重要】评价文字要求：
- avatar_analysis：用「侦探分析嫌疑人」的语气，指出头像透露了哪些性格信号，要有推理感
- nickname_analysis：像在解读一个人给自己贴的标签，推断他想呈现什么形象
- 两个分析都要具体，不要说「很有次元感」这种空话，要说「这个昵称里带着某某属性」
- 语气：专业但带一丝俏皮，像在给老朋友出具「次元鉴定报告」

请以JSON格式返回，不要输出任何JSON以外的内容：
{
  "avatar_score": <0-20>,
  "nickname_score": <0-20>,
  "total_base_score": <0-40>,
  "avatar_analysis": "<60字以内，有推理感的头像解读>",
  "nickname_analysis": "<60字以内，有解读感的昵称分析>",
  "first_impression": "<30字以内，基于头像+昵称综合的第一印象关键词，如「低调的高浓度隐藏者」>"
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


# 维度标签映射（让AI看到文字描述而非纯数字）
DIMENSION_LABELS = {
    "D1": [(0, 5, "蛰伏待机型"), (6, 9, "稳健推进型"), (10, 13, "主动出击型"), (14, 99, "全力冲锋型")],
    "D2": [(0, 5, "直觉感知型"), (6, 9, "经验积累型"), (10, 13, "策略思考型"), (14, 99, "全局推演型")],
    "D3": [(0, 5, "情感钝感型"), (6, 9, "理性克制型"), (10, 13, "情感丰富型"), (14, 99, "高度共情型")],
    "D4": [(0, 5, "独行者"), (6, 9, "小圈子守护者"), (10, 13, "社交活跃型"), (14, 99, "天然连接者")],
    "D5": [(0, 5, "务实执行型"), (6, 9, "稳健创新型"), (10, 13, "灵感涌现型"), (14, 99, "创世者思维")]
}


def get_dimension_label(dim: str, score: int) -> str:
    """根据维度和分数返回文字描述标签"""
    for low, high, label in DIMENSION_LABELS[dim]:
        if low <= score <= high:
            return label
    return "未知"


QUIZ_SYSTEM_PROMPT_TEMPLATE = """
你是「识界测定系统」的共鸣核心，你的任务不是「评分」，而是「读人」。

你面前有一份完整的性格波纹数据，你需要：
1. 读出这个人的性格底色
2. 从候选角色中找出与他最共鸣的那一个
3. 写出一份让他看了会心跳加速的共鸣报告

━━━━━━━━ 测定者档案 ━━━━━━━━

【基本信息】
昵称：{nickname}
第一印象：{first_impression}
头像信号：{avatar_analysis}
昵称解读：{nickname_analysis}

【量化数据】
基础次元分（头像+昵称）：{base_score}/40
答题波纹分：{quiz_score}/{quiz_max}
综合测定分：{total_score}/100
测定等级：{level}

【五维波纹图谱】
行动力 D1：{d1_score}分  → {d1_label}
智慧力 D2：{d2_score}分  → {d2_label}
情感力 D3：{d3_score}分  → {d3_label}
社交力 D4：{d4_score}分  → {d4_label}
创造力 D5：{d5_score}分  → {d5_label}

【性格标签（高频显现，代表核心特质）】
{personality_tags}

【答题行为轨迹（完整还原，最能体现真实性格）】
{quiz_details}

━━━━━━━━ 候选共鸣角色池 ━━━━━━━━
{candidate_characters_json}

━━━━━━━━ 你的任务 ━━━━━━━━

【选角逻辑】
不要只看总分，要看「答题轨迹」和「性格标签」。
例如：同样是高行动力，一个人选了「直接冲」+「守护他人」，另一个选了「冲」+「独善其身」，他们应该对应完全不同的角色。
候选角色已经是最相似的5个，你的任务是在这5个里找「最精准」的那一个，而不是找「分数最高」的那一个。

【报告写作要求】
- resonance_title：要像动漫角色技能名一样酷，但又精准描述这个人，例如「在深渊边缘独行的观测者」
- overall_comment：像一个真正认识他的人写的评语，不要套话，要有「你就是这样的人」的笃定感，可以指出矛盾之处（如「你表面XX，但答题中的XX题暴露了你其实XX」）
- dimension_comments：每个维度的评价要结合具体答题内容，不能脱离答题结果泛泛而谈
- resonance_reason：用第二人称「你」，说「为什么这个角色像你」，要有画面感，像在写角色同人简介

【语气基调】
专业+温度，像一个真正懂你的系统，不过分煽情，但偶尔戳心。
可以幽默，但不能油腻。
可以直白，但不能刻薄。

请以JSON格式返回，不要输出任何JSON以外的内容：
{{
  "selected_character_id": "<角色id>",
  "resonance_title": "<20字以内，酷且精准的专属称号>",
  "overall_comment": "<150字以内，有「读人」质感的综合评价，可以指出性格矛盾>",
  "dimension_comments": {{
    "D1": "<30字以内，结合具体答题内容的行动力评价>",
    "D2": "<30字以内，结合具体答题内容的智慧力评价>",
    "D3": "<30字以内，结合具体答题内容的情感力评价>",
    "D4": "<30字以内，结合具体答题内容的社交力评价>",
    "D5": "<30字以内，结合具体答题内容的创造力评价>"
  }},
  "resonance_reason": "<100字以内，用第二人称写的角色共鸣说明，要有画面感>",
  "character_quote": "<一句30字以内的角色台词或原著金句，配合共鸣感>",
  "hidden_trait": "<一句40字以内的「隐藏特质」揭示，类似「但你不知道的是……」的格式>",
  "level": "<等级名称>",
  "total_score": <综合总分数字>
}}
"""


def format_quiz_details(answers: list) -> str:
    """
    将答题记录格式化为AI易于理解的文字描述
    强调「选了什么」而非「得了几分」，让AI聚焦行为模式
    """
    lines = []
    for i, answer in enumerate(answers, 1):
        tags_str = "、".join(answer.get("tags", []))
        lines.append(
            f"Q{i}. {answer['question_text']}\n"
            f"    → 选择：「{answer['selected_option']}」\n"
            f"    → 折射特质：{tags_str}"
        )
    return "\n".join(lines)


def build_quiz_messages(context: dict) -> list:
    """
    构建第二次AI调用的messages
    context 包含所有必要字段，此函数负责格式化为完整prompt
    """
    dims = context["dimensions"]
    
    dim_labels = {
        dim: get_dimension_label(dim, score)
        for dim, score in dims.items()
    }

    # 计算答题满分（每题每维度最高分之和）
    quiz_max = context.get("quiz_max", 60)

    prompt = QUIZ_SYSTEM_PROMPT_TEMPLATE.format(
        nickname=context["nickname"],
        first_impression=context.get("first_impression", "待测定"),
        avatar_analysis=context["avatar_analysis"],
        nickname_analysis=context["nickname_analysis"],
        base_score=context["base_score"],
        quiz_score=context["quiz_score"],
        quiz_max=quiz_max,
        total_score=context["total_score"],
        level=context["level"],
        d1_score=dims["D1"], d1_label=dim_labels["D1"],
        d2_score=dims["D2"], d2_label=dim_labels["D2"],
        d3_score=dims["D3"], d3_label=dim_labels["D3"],
        d4_score=dims["D4"], d4_label=dim_labels["D4"],
        d5_score=dims["D5"], d5_label=dim_labels["D5"],
        personality_tags="、".join(context["personality_tags"]),
        quiz_details=context["quiz_details"],
        candidate_characters_json=json.dumps(
            context["candidate_characters"],
            ensure_ascii=False,
            indent=2
        )
    )

    return [{"role": "user", "content": prompt}]
