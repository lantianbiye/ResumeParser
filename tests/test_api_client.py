import json
from unittest.mock import patch
from src.api_client import (
    build_system_prompt,
    build_text_user_message,
    build_image_user_message,
    parse_api_response,
    extract_resumes,
)
from src.models import Resume


def test_build_system_prompt():
    prompt = build_system_prompt()
    assert "简历信息提取助手" in prompt
    assert "多简历识别" in prompt
    assert "字段提取规则" in prompt
    assert "返回格式" in prompt
    assert "JSON数组" in prompt


def test_build_text_user_message():
    msg = build_text_user_message("这是一份测试简历")
    assert "简历内容中提取信息" in msg
    assert "测试简历" in msg


def test_parse_api_response_single_resume():
    response_data = [
        {
            "page_range": "1",
            "name": "张三",
            "gender": "男",
            "age": 28,
            "birthplace": "广东省深圳",
            "phone": "13800138000",
            "email": "test@test.com",
            "first_degree": "本科",
            "first_school": "深圳大学",
            "first_major": "软件工程",
            "highest_degree": "硕士",
            "highest_school": "清华大学",
            "highest_major": "计算机科学",
            "highest_graduation": "2024-06",
            "school_type": "985",
            "research_topic": "深度学习",
            "work_summary": "3年后端开发经验",
            "is_first_page": "否",
        }
    ]
    resumes = parse_api_response(response_data, "test.pdf")
    assert len(resumes) == 1
    r = resumes[0]
    assert isinstance(r, Resume)
    assert r.name == "张三"
    assert r.gender == "男"
    assert r.age == 28
    assert r.highest_degree == "硕士"
    assert r.school_type == "985"
    assert r.source_file == "test.pdf"
    assert r.resume_index == 1
    assert r.page_range == "1"


def test_parse_api_response_multiple_resumes():
    response_data = [
        {"page_range": "1-2", "name": "张三", "gender": "男", "age": 28, "birthplace": "", "phone": "", "email": "", "first_degree": "", "first_school": "", "first_major": "", "highest_degree": "", "highest_school": "", "highest_major": "", "highest_graduation": "", "school_type": "", "research_topic": "", "work_summary": "", "is_first_page": ""},
        {"page_range": "3", "name": "李四", "gender": "女", "age": 25, "birthplace": "", "phone": "", "email": "", "first_degree": "", "first_school": "", "first_major": "", "highest_degree": "", "highest_school": "", "highest_major": "", "highest_graduation": "", "school_type": "", "research_topic": "", "work_summary": "", "is_first_page": ""},
    ]
    resumes = parse_api_response(response_data, "multi.pdf")
    assert len(resumes) == 2
    assert resumes[0].name == "张三"
    assert resumes[0].resume_index == 1
    assert resumes[0].page_range == "1-2"
    assert resumes[1].name == "李四"
    assert resumes[1].resume_index == 2
    assert resumes[1].page_range == "3"


def test_parse_api_response_empty_fields():
    response_data = [
        {
            "page_range": "1",
            "name": "",
            "gender": "",
            "age": None,
            "birthplace": "",
            "phone": "",
            "email": "",
            "first_degree": "",
            "first_school": "",
            "first_major": "",
            "highest_degree": "",
            "highest_school": "",
            "highest_major": "",
            "highest_graduation": "",
            "school_type": "",
            "research_topic": "",
            "work_summary": "",
            "is_first_page": "",
        }
    ]
    resumes = parse_api_response(response_data, "empty.pdf")
    assert len(resumes) == 1
    r = resumes[0]
    assert r.name == ""
    assert r.age is None


@patch("src.api_client._call_qwen_api")
def test_extract_resumes_text_mode(mock_call):
    mock_call.return_value = json.dumps([
        {
            "page_range": "1",
            "name": "王五",
            "gender": "男",
            "age": 30,
            "birthplace": "北京",
            "phone": "13900001111",
            "email": "wang@test.com",
            "first_degree": "本科",
            "first_school": "北京大学",
            "first_major": "数学",
            "highest_degree": "博士",
            "highest_school": "北京大学",
            "highest_major": "统计学",
            "highest_graduation": "2023-07",
            "school_type": "985",
            "research_topic": "贝叶斯推断",
            "work_summary": "5年数据分析经验",
            "is_first_page": "否",
        }
    ])
    resumes = extract_resumes("简历文本内容...", None, "text", "wang.pdf")
    assert len(resumes) == 1
    assert resumes[0].name == "王五"


@patch("src.api_client._call_qwen_api")
def test_extract_resumes_retry_on_failure(mock_call):
    from src.api_client import ResumeParseError
    mock_call.side_effect = [
        Exception("Network error"),
        json.dumps([
            {"page_range": "1", "name": "赵六", "gender": "", "age": None, "birthplace": "", "phone": "", "email": "", "first_degree": "", "first_school": "", "first_major": "", "highest_degree": "", "highest_school": "", "highest_major": "", "highest_graduation": "", "school_type": "", "research_topic": "", "work_summary": "", "is_first_page": ""}
        ]),
    ]
    resumes = extract_resumes("内容", None, "text", "zhao.pdf")
    assert mock_call.call_count == 2
    assert len(resumes) == 1
    assert resumes[0].name == "赵六"


@patch("src.api_client._call_qwen_api")
def test_extract_resumes_all_failures_create_failed_resume(mock_call):
    mock_call.side_effect = Exception("Persistent error")
    resumes = extract_resumes("内容", None, "text", "fail.pdf")
    assert len(resumes) == 1
    assert resumes[0].parse_status == "failed"
    assert "Persistent error" in resumes[0].error_msg
    assert resumes[0].source_file == "fail.pdf"


def test_build_image_user_message():
    msg = build_image_user_message()
    assert "简历图片" in msg
    assert "多份简历" in msg


def test_parse_api_response_age_absent():
    """Age field absent from JSON should result in None, not empty string."""
    response_data = [
        {
            "page_range": "1",
            "name": "测试",
            "gender": "",
            "birthplace": "",
            "phone": "",
            "email": "",
            "first_degree": "",
            "first_school": "",
            "first_major": "",
            "highest_degree": "",
            "highest_school": "",
            "highest_major": "",
            "highest_graduation": "",
            "school_type": "",
            "research_topic": "",
            "work_summary": "",
            "is_first_page": "",
        }
    ]
    resumes = parse_api_response(response_data, "noage.pdf")
    assert resumes[0].age is None


def test_parse_api_response_age_as_zero():
    """Age value 0 should be preserved as int."""
    response_data = [
        {
            "page_range": "1", "name": "", "gender": "", "age": 0,
            "birthplace": "", "phone": "", "email": "",
            "first_degree": "", "first_school": "", "first_major": "",
            "highest_degree": "", "highest_school": "", "highest_major": "",
            "highest_graduation": "", "school_type": "",
            "research_topic": "", "work_summary": "", "is_first_page": "",
        }
    ]
    resumes = parse_api_response(response_data, "zeroage.pdf")
    assert resumes[0].age == 0


def test_extract_json_from_response_plain():
    from src.api_client import _extract_json_from_response
    result = _extract_json_from_response('[{"name": "test"}]')
    assert result == [{"name": "test"}]


def test_extract_json_from_response_markdown():
    from src.api_client import _extract_json_from_response
    result = _extract_json_from_response('```json\n[{"name": "test"}]\n```')
    assert result == [{"name": "test"}]


@patch("src.api_client.API_KEY", "")
def test_call_qwen_api_no_key():
    from src.api_client import _call_qwen_api, ResumeParseError
    try:
        _call_qwen_api([{"role": "user", "content": "hi"}])
        assert False, "Should have raised"
    except ResumeParseError as e:
        assert "QWEN_API_KEY" in str(e)


@patch("src.api_client._call_qwen_api")
def test_extract_resumes_text_mode_uses_qwen_plus(mock_call):
    mock_call.return_value = json.dumps([
        {"page_range": "1", "name": "测试", "gender": "", "age": None, "birthplace": "", "phone": "", "email": "", "first_degree": "", "first_school": "", "first_major": "", "highest_degree": "", "highest_school": "", "highest_major": "", "highest_graduation": "", "school_type": "", "research_topic": "", "work_summary": "", "is_first_page": ""}
    ])
    extract_resumes("测试文本", None, "text", "test.pdf")
    assert mock_call.call_args[1]["model"] == "qwen-plus"


@patch("src.api_client._call_qwen_api")
def test_extract_resumes_image_mode_uses_qwen_vl_plus(mock_call):
    mock_call.return_value = json.dumps([
        {"page_range": "1", "name": "测试", "gender": "", "age": None, "birthplace": "", "phone": "", "email": "", "first_degree": "", "first_school": "", "first_major": "", "highest_degree": "", "highest_school": "", "highest_major": "", "highest_graduation": "", "school_type": "", "research_topic": "", "work_summary": "", "is_first_page": ""}
    ])
    fake_images = [b"\x89PNG\r\n\x1a\n"]
    extract_resumes(None, fake_images, "image", "test.pdf")
    assert mock_call.call_args[1]["model"] == "qwen-vl-plus"
