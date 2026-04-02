import pytest
from backend.services.medical_service import MedicalService

def test_add_basic_html_formatting_paragraphs():
    text = "Dòng 1\n\nDòng 2"
    expected = "<p>Dòng 1</p>\n<p>Dòng 2</p>"
    assert MedicalService._add_basic_html_formatting(text) == expected

def test_add_basic_html_formatting_bold():
    text = "Đây là **văn bản đậm**"
    expected = "<p>Đây là <b>văn bản đậm</b></p>"
    assert MedicalService._add_basic_html_formatting(text) == expected

def test_add_basic_html_formatting_list():
    text = "Danh sách:\n- Item 1\n- Item 2"
    result = MedicalService._add_basic_html_formatting(text)
    assert "<h3>Danh sách</h3>" in result
    assert "<ul><li>Item 1</li><li>Item 2</li></ul>" in result

def test_add_basic_html_formatting_code_block():
    text = "```python\nprint('hello')\n```"
    # Code block nên được giữ nguyên
    assert MedicalService._add_basic_html_formatting(text) == text
