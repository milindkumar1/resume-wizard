from internships import discover
from latex_import import import_resume, tailor_template
import pytest

def listing(**changes):
    return dict(dict(active=True, is_visible=True, terms=["Summer 2027"],
                     category="Software", title="Python Intern", company_name="Example",
                     locations=["Chicago"], url="https://example.com/job", date_posted=1), **changes)

def test_filter_and_deduplicate():
    rows = [listing(), listing(), listing(active=False), listing(is_visible=False),
            listing(terms=["Summer 2026"]), listing(category="Product")]
    assert len(discover(rows, "Python")) == 1

def test_rank_and_filter():
    rows = [listing(title="Design Intern", url="https://example.com/design"), listing()]
    assert discover(rows, "Python")[0]["title"] == "Python Intern"
    assert len(discover(rows, "Python", "Chicago")) == 2
    assert not discover(rows, "Python", "Seattle")

SOURCE = r"""\\documentclass{article}
\\begin{document}
\\resumeItemListStart
\\resumeItem{Designed a dashboard}
\\resumeItem{Built {\\textbf{Python}} APIs}
\\resumeItemListEnd
\\resumeItemListStart
\\resumeItem{Wrote documentation}
\\resumeItemListEnd
\\end{document}
""".replace("\\\\", "\\")

def test_template_preservation():
    imported = import_resume(SOURCE)
    assert imported["sections"]["Experience group 1"] == ["Designed a dashboard", "Built Python APIs"]
    output = tailor_template(SOURCE, "Python APIs", "bm25")
    assert output.index("Built") < output.index("Designed")
    assert output.count(r"\resumeItem{") == 3
    assert output.endswith(SOURCE[SOURCE.index(r"\resumeItemListEnd"):])

def test_invalid_template():
    with pytest.raises(ValueError):
        import_resume(r"\resumeItem{Broken")
