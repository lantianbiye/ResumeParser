from dataclasses import dataclass


@dataclass
class Resume:
    name: str = ""
    gender: str = ""
    age: int | None = None
    birthplace: str = ""
    phone: str = ""
    email: str = ""
    first_degree: str = ""
    first_school: str = ""
    first_major: str = ""
    highest_degree: str = ""
    highest_school: str = ""
    highest_major: str = ""
    highest_graduation: str = ""
    school_type: str = ""
    research_topic: str = ""
    work_summary: str = ""
    is_first_page: str = ""
    source_file: str = ""
    resume_index: int = 1
    page_range: str = ""
    parse_status: str = "success"
    error_msg: str = ""
