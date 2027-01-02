"""The documentation of this repo. Links to other sites are checked once a week by .github/links.sh."""

from markdown_it import MarkdownIt

from kubedryrun import ROOT


def targets(text):
    """Where the links and pictures of a Markdown text lead."""
    for token in MarkdownIt().enable("table").parse(text):
        for part in token.children or []:
            if link := part.attrs.get("href") or part.attrs.get("src"):
                yield link


def missing(page):
    """The links to files that are not there."""
    own = [link.split("#")[0] for link in targets(page.read_text()) if ":" not in link]
    return [link for link in own if link and not (page.parent / link).exists()]


def test_a_link_to_a_file_that_is_not_there_is_found(tmp_path):
    (tmp_path / "other.md").touch()
    page = tmp_path / "page.md"
    page.write_text("[a](other.md#part) [b](#here) [c](https://x.y) ![d](pictures/d.png)\n\n| [e](e.md) |\n|---|\n")
    assert missing(page) == ["pictures/d.png", "e.md"]


def test_the_documentation_only_links_to_files_that_exist():
    pages = [*ROOT.glob("*.md"), *ROOT.glob("docs/*.md")]
    assert len(pages) > 3
    assert {page.name: missing(page) for page in pages if missing(page)} == {}
