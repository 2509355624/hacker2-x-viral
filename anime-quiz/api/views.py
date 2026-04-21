# -*- coding: utf-8 -*-
import json
import re
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse

from .ai_service import call_ai, AIServiceError
from .prompt_builder import build_avatar_messages, build_quiz_messages, AVATAR_SYSTEM_PROMPT
from .characters_data import CHARACTERS_DATA
from .tos_service import upload_avatar_to_tos, delete_avatar_from_tos, TosServiceError


ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'webp', 'gif'}
MAX_FILE_SIZE = 5 * 1024 * 1024


def determine_level(total_score: int) -> str:
    if total_score <= 60:
        return "麻瓜"
    elif total_score <= 100:
        return "入门见习生"
    elif total_score <= 140:
        return "中级觉醒者"
    elif total_score <= 180:
        return "高阶术士"
    else:
        return "次元大祭司"


def select_candidate_characters(user_dimension_vector: list) -> list:
    normalized = [v / 3 for v in user_dimension_vector]

    def calc_distance(char: dict) -> float:
        return sum((cv - nv) ** 2 for cv, nv in zip(char['vector'], normalized)) ** 0.5

    scored = [{'char': c, 'distance': calc_distance(c)} for c in CHARACTERS_DATA]
    scored.sort(key=lambda x: x['distance'])

    return [
        {
            'id': item['char']['id'],
            'name': item['char']['name'],
            'source': item['char']['source'],
            'rarity': item['char']['rarity'],
            'tags': item['char']['tags'],
            'description': item['char']['description'],
            'image_path': item['char'].get('image_path', '')
        }
        for item in scored[:5]
    ]


def calculate_dimensions(answers: list) -> dict:
    """
    汇总所有答题的多维度分数
    每道题的 scores 对象可能同时包含多个维度的贡献值
    """
    dimensions = {"D1": 0, "D2": 0, "D3": 0, "D4": 0, "D5": 0}
    for answer in answers:
        for dim, score in answer.get("scores", {}).items():
            if dim in dimensions:
                dimensions[dim] += score
    return dimensions


def collect_personality_tags(answers: list) -> dict:
    """
    汇总所有答题的性格标签及出现频率
    高频标签代表该用户性格的核心特征，传给AI作为画像补充
    """
    tag_counter = {}
    for answer in answers:
        for tag in answer.get("tags", []):
            tag_counter[tag] = tag_counter.get(tag, 0) + 1
    # 按频率降序排列，取前8个最显著标签
    sorted_tags = sorted(tag_counter.items(), key=lambda x: x[1], reverse=True)
    return [tag for tag, _ in sorted_tags[:8]]


def calculate_quiz_score(dimensions: dict) -> int:
    """答题总分 = 所有维度得分之和"""
    return sum(dimensions.values())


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


@csrf_exempt
@require_http_methods(["POST"])
def analyze_avatar(request):
    try:
        avatar_file = request.FILES.get('avatar')
        nickname = request.POST.get('nickname', '').strip()

        if not avatar_file:
            return JsonResponse({'success': False, 'error': '请上传头像'}, status=400)

        if not nickname or len(nickname) < 2 or len(nickname) > 20:
            return JsonResponse({'success': False, 'error': '昵称长度需在2-20字符之间'}, status=400)

        file_ext = avatar_file.name.split('.')[-1].lower() if '.' in avatar_file.name else 'jpg'
        if file_ext not in ALLOWED_EXTENSIONS:
            return JsonResponse({'success': False, 'error': '只支持jpg/png/webp/gif格式'}, status=400)

        if avatar_file.size > MAX_FILE_SIZE:
            return JsonResponse({'success': False, 'error': '头像大小不能超过5MB'}, status=400)

        object_key = None
        try:
            pre_signed_url, object_key = upload_avatar_to_tos(avatar_file.read(), file_ext)

            messages = build_avatar_messages(pre_signed_url, nickname)
            messages.insert(0, {"role": "system", "content": AVATAR_SYSTEM_PROMPT})

            ai_response = call_ai(messages)

            json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', ai_response, re.DOTALL)
            if not json_match:
                return JsonResponse({'success': False, 'error': 'AI返回格式错误'}, status=500)

            result = json.loads(json_match.group())

            return JsonResponse({
                'success': True,
                'data': {
                    'avatar_score': result.get('avatar_score', 0),
                    'nickname_score': result.get('nickname_score', 0),
                    'total_base_score': result.get('total_base_score', 0),
                    'avatar_analysis': result.get('avatar_analysis', ''),
                    'nickname_analysis': result.get('nickname_analysis', ''),
                    'first_impression': result.get('first_impression', '')
                }
            })
        finally:
            if object_key:
                delete_avatar_from_tos(object_key)

    except TosServiceError as e:
        return JsonResponse({'success': False, 'error': f'头像上传失败：{str(e)}'}, status=500)
    except AIServiceError as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)
    except Exception as e:
        return JsonResponse({'success': False, 'error': f'服务器错误：{str(e)}'}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def analyze_quiz(request):
    try:
        data = json.loads(request.body)
        nickname = data.get('nickname', '').strip()
        base_score = int(data.get('base_score', 0))
        avatar_analysis = data.get('avatar_analysis', '')
        nickname_analysis = data.get('nickname_analysis', '')
        first_impression = data.get('first_impression', '')
        answers = data.get('answers', [])

        if not nickname:
            return JsonResponse({'success': False, 'error': '参数缺失'}, status=400)

        # 允许空答题（用于跳过测试）
        if not answers:
            answers = []
            # 基于头像分析结果生成维度得分
            # 这里我们使用一个简单的算法，根据头像得分和昵称得分来生成维度得分
            # 实际项目中可以使用更复杂的算法或调用AI来生成
            avatar_score = base_score // 2
            nickname_score = base_score - avatar_score
            
            # 根据头像得分和昵称得分计算维度得分
            # 头像得分影响D1（行动力）和D3（情感力）
            # 昵称得分影响D2（智慧力）和D4（社交力）
            # D5（创造力）由两者共同影响
            dimensions = {
                'D1': min(15, 8 + avatar_score // 2),  # 行动力
                'D2': min(15, 8 + nickname_score // 2),  # 智慧力
                'D3': min(15, 8 + avatar_score // 2),  # 情感力
                'D4': min(15, 8 + nickname_score // 2),  # 社交力
                'D5': min(15, 6 + (avatar_score + nickname_score) // 4)  # 创造力
            }
            
            # 基于头像分析结果生成性格标签
            personality_tags = []
            if avatar_score >= 15:
                personality_tags.extend(['二次元深度爱好者', '动漫角色控'])
            elif avatar_score >= 10:
                personality_tags.extend(['动漫爱好者', '日系审美'])
            else:
                personality_tags.extend(['二次元入门', '潜力股'])
            
            if nickname_score >= 15:
                personality_tags.extend(['次元语言大师', '梗王'])
            elif nickname_score >= 10:
                personality_tags.extend(['二次元文化爱好者', '日系词汇控'])
            else:
                personality_tags.extend(['低调内敛', '务实'])
            
            # 确保标签数量适中
            personality_tags = personality_tags[:6]
            quiz_score = sum(dimensions.values())
        else:
            # 计算维度得分和性格标签
            dimensions = calculate_dimensions(answers)
            personality_tags = collect_personality_tags(answers)
            quiz_score = sum(dimensions.values())
        quiz_details = format_quiz_details(answers)

        total_score = base_score + quiz_score
        level = determine_level(total_score)

        user_vector = [dimensions['D1'], dimensions['D2'], dimensions['D3'], dimensions['D4'], dimensions['D5']]
        candidate_characters = select_candidate_characters(user_vector)

        context_dict = {
            'nickname': nickname,
            'first_impression': first_impression,
            'base_score': base_score,
            'quiz_score': quiz_score,
            'total_score': total_score,
            'level': level,
            'dimensions': dimensions,
            'personality_tags': personality_tags,
            'quiz_details': quiz_details,
            'avatar_analysis': avatar_analysis,
            'nickname_analysis': nickname_analysis,
            'candidate_characters': candidate_characters
        }

        quiz_messages = build_quiz_messages(context_dict)

        ai_response = call_ai(quiz_messages)

        json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', ai_response, re.DOTALL)
        if not json_match:
            return JsonResponse({'success': False, 'error': 'AI返回格式错误'}, status=500)

        result = json.loads(json_match.group())

        selected_char_id = result.get('selected_character_id', 'char_01')
        selected_char = next((c for c in candidate_characters if c['id'] == selected_char_id), candidate_characters[0])

        return JsonResponse({
            'success': True,
            'data': {
                'selected_character_id': selected_char_id,
                'selected_character_name': selected_char.get('name', ''),
                'selected_character_source': selected_char.get('source', ''),
                'selected_character_image': '/static/' + selected_char.get('image_path', ''),
                'resonance_title': result.get('resonance_title', ''),
                'overall_comment': result.get('overall_comment', ''),
                'dimension_comments': result.get('dimension_comments', {}),
                'resonance_reason': result.get('resonance_reason', ''),
                'character_quote': result.get('character_quote', ''),
                'hidden_trait': result.get('hidden_trait', ''),
                'level': result.get('level', level),
                'total_score': result.get('total_score', total_score),
                'quiz_score': quiz_score,
                'dimensions': dimensions
            }
        })

    except AIServiceError as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)
    except Exception as e:
        return JsonResponse({'success': False, 'error': f'服务器错误：{str(e)}'}, status=500)