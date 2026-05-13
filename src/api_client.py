import base64
import json
import logging
import os
import time
from openai import OpenAI
from src.models import Resume

logger = logging.getLogger(__name__)

API_KEY = os.environ.get("QWEN_API_KEY", "")
BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"


class ResumeParseError(Exception):
    pass


def build_system_prompt() -> str:
    return """你是一名专业的简历信息提取助手。请从以下简历内容中提取指定字段。
严格遵守以下规则：

【多简历识别】
- 内容中可能包含多份简历（如多个人的简历连续排列），请识别出每份简历
- 通过检测不同的姓名+联系方式组合来判断简历边界
- 属于同一人的多页内容应合并为一份简历
- 内容中若有[第N页]标记，在page_range中标明每份简历占用的页码范围

【字段提取规则】
1. 只提取简历中明确写出的信息，未提及的字段留空（空字符串""）
2. 不要编造、推测或补充任何信息
3. 学历字段只能从"专科、本科、硕士、博士、其它"中选择
4. 学校性质只能从"985、211、双一流、普通、国外大学"中选择，以最高性质为准（如同时是211和双一流，填"211"）
5. 年龄字段：若简历中提及出生日期，计算截至2026年的周岁年龄；若只提及年龄则直接提取；否则留空
6. 籍贯：若只给出城市，补充对应省份（如"深圳"->"广东省深圳"）；去除中间空格
7. 毕业时间：统一转换为YYYY-MM格式（如2024-06）
8. 工作经历概括：用2-3句话概括主要工作经历，不要逐条罗列
9. 是否为简历首页：判断简历内容是否完整，若明显只有第一页则为"是"，反之为"否"

【返回格式】
必须返回JSON数组，每个元素对应一份简历。即使只有一份简历也用数组包裹：
[
  {
    "page_range": "1-2",
    "name": "...",
    "gender": "...",
    "age": 0,
    ...
  },
  ...
]

每个元素的字段名：
page_range, name, gender, age, birthplace, phone, email,
first_degree, first_school, first_major,
highest_degree, highest_school, highest_major, highest_graduation, school_type,
research_topic, work_summary, is_first_page"""


def build_text_user_message(text: str) -> str:
    return f"请从以下简历内容中提取信息：\n\n{text}"


def build_image_user_message() -> str:
    return "请从以下简历图片中提取信息。请识别每页内容，判断是否包含多份简历。"


def _call_qwen_api(
    messages: list,
    model: str = "qwen-plus",
    max_tokens: int = 4096,
    temperature: float = 0.1,
    timeout: int = 60
) -> str:
    """Call Qwen API with OpenAI-compatible client."""
    if not API_KEY:
        raise ResumeParseError("QWEN_API_KEY environment variable not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature,
        timeout=timeout,
    )
    content = response.choices[0].message.content
    if content is None:
        raise ResumeParseError("API returned empty response")
    return content


_FIELD_NAMES = [
    "page_range", "name", "gender", "age", "birthplace", "phone", "email",
    "first_degree", "first_school", "first_major",
    "highest_degree", "highest_school", "highest_major",
    "highest_graduation", "school_type",
    "research_topic", "work_summary", "is_first_page",
]


def parse_api_response(response_data: list, source_file: str) -> list[Resume]:
    """Parse model JSON response into list[Resume]."""
    resumes = []
    for i, item in enumerate(response_data):
        r = Resume(
            source_file=source_file,
            resume_index=i + 1,
        )
        for field in _FIELD_NAMES:
            value = item.get(field, "")
            if field == "age":
                value = value if isinstance(value, int) else None
                setattr(r, field, value)
            else:
                setattr(r, field, value if value is not None else "")
        resumes.append(r)
    return resumes


def _extract_json_from_response(content: str) -> list:
    """Extract JSON array from model response, handling markdown code blocks."""
    content = content.strip()
    if content.startswith("```"):
        lines = content.split("\n")
        content = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
    return json.loads(content)


def _try_parse_with_retry(messages: list, model: str, max_retries: int = 3) -> list:
    """Call API and parse JSON with retry logic."""
    last_error = None
    for attempt in range(max_retries):
        try:
            content = _call_qwen_api(messages, model=model)
            return _extract_json_from_response(content)
        except ResumeParseError:
            raise
        except json.JSONDecodeError as e:
            last_error = e
            logger.warning(f"JSON parse failed (attempt {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)
        except Exception as e:
            last_error = e
            logger.warning(f"API call failed (attempt {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)
    raise ResumeParseError(f"All {max_retries} attempts failed. Last error: {last_error}")


def extract_resumes(
    text: str | None,
    images: list | None,
    mode: str,
    source_file: str,
) -> list[Resume]:
    """Main entry: extract resumes from text or images. Returns list[Resume]."""
    system_prompt = build_system_prompt()

    if mode == "text" and text:
        logger.info(f"Extracting resumes from text ({len(text)} chars): {source_file}")
        user_message = build_text_user_message(text)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]
        try:
            response_data = _try_parse_with_retry(messages, model="qwen-plus")
            return parse_api_response(response_data, source_file)
        except Exception as e:
            logger.error(f"Text extraction failed for {source_file}: {e}")
            return [_create_failed_resume(source_file, str(e))]

    elif mode == "image" and images:
        logger.info(f"Extracting resumes from images ({len(images)} pages): {source_file}")
        content_parts = [{"type": "text", "text": build_image_user_message()}]
        for img_bytes in images:
            b64 = base64.b64encode(img_bytes).decode("utf-8")
            content_parts.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{b64}"}
            })
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": content_parts},
        ]
        try:
            response_data = _try_parse_with_retry(messages, model="qwen-vl-plus")
            return parse_api_response(response_data, source_file)
        except Exception as e:
            logger.error(f"Image extraction failed for {source_file}: {e}")
            return [_create_failed_resume(source_file, str(e))]

    else:
        err_msg = f"No content to parse: mode={mode}, has_text={text is not None}, has_images={images is not None}"
        logger.error(err_msg)
        return [_create_failed_resume(source_file, err_msg)]


def _create_failed_resume(source_file: str, error_msg: str) -> Resume:
    return Resume(source_file=source_file, parse_status="failed", error_msg=error_msg)
