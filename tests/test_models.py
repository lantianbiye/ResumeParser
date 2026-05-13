from dataclasses import fields as dc_fields
from src.models import Resume


def test_resume_default_values():
    r = Resume()
    assert r.name == ""
    assert r.gender == ""
    assert r.age is None
    assert r.birthplace == ""
    assert r.phone == ""
    assert r.email == ""
    assert r.first_degree == ""
    assert r.first_school == ""
    assert r.first_major == ""
    assert r.highest_degree == ""
    assert r.highest_school == ""
    assert r.highest_major == ""
    assert r.highest_graduation == ""
    assert r.school_type == ""
    assert r.research_topic == ""
    assert r.work_summary == ""
    assert r.is_first_page == ""
    assert r.source_file == ""
    assert r.resume_index == 1
    assert r.page_range == ""
    assert r.parse_status == "success"
    assert r.error_msg == ""


def test_resume_custom_values():
    r = Resume(
        name="张三",
        gender="男",
        age=28,
        birthplace="广东省深圳",
        phone="13800138000",
        email="zhangsan@example.com",
        highest_degree="硕士",
        highest_school="清华大学",
        highest_major="计算机科学",
        highest_graduation="2024-06",
        school_type="985",
        source_file="test.pdf",
        resume_index=2,
        page_range="3-5",
    )
    assert r.name == "张三"
    assert r.gender == "男"
    assert r.age == 28
    assert r.birthplace == "广东省深圳"
    assert r.phone == "13800138000"
    assert r.email == "zhangsan@example.com"
    assert r.highest_degree == "硕士"
    assert r.highest_school == "清华大学"
    assert r.highest_major == "计算机科学"
    assert r.highest_graduation == "2024-06"
    assert r.school_type == "985"
    assert r.source_file == "test.pdf"
    assert r.resume_index == 2
    assert r.page_range == "3-5"


def test_resume_all_fields():
    r = Resume()
    fields = [f.name for f in dc_fields(r)]
    expected = [
        "name", "gender", "age", "birthplace", "phone", "email",
        "first_degree", "first_school", "first_major",
        "highest_degree", "highest_school", "highest_major",
        "highest_graduation", "school_type",
        "research_topic", "work_summary", "is_first_page",
        "source_file", "resume_index", "page_range",
        "parse_status", "error_msg",
    ]
    for field in expected:
        assert field in fields, f"Missing field: {field}"
