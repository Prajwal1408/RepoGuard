import pytest

from app.services.github_guard import parse_github_repo_url


@pytest.mark.parametrize(
    ("raw_url", "expected"),
    [
        ("https://github.com/octocat/Hello-World", ("octocat", "Hello-World")),
        ("https://github.com/octocat/Hello-World/", ("octocat", "Hello-World")),
        ("https://github.com/octocat/Hello-World.git", ("octocat", "Hello-World")),
        ("https://github.com/octocat/Hello-World.git/", ("octocat", "Hello-World")),
    ],
)
def test_parse_github_repo_url_accepts_repository_urls(raw_url, expected):
    assert parse_github_repo_url(raw_url) == expected


@pytest.mark.parametrize(
    ("raw_url", "message"),
    [
        ("http://github.com/octocat/repo", "https"),
        ("ftp://github.com/octocat/repo", "https"),
        ("https://github.com.evil.example/octocat/repo", "github.com"),
        ("https://localhost/octocat/repo", "Localhost"),
        ("https://anything.localhost/octocat/repo", "Localhost"),
        ("https://127.0.0.1/octocat/repo", "IP addresses"),
        ("https://10.0.0.1/octocat/repo", "IP addresses"),
        ("https://[::1]/octocat/repo", "IP addresses"),
        ("https://user:pass@github.com/octocat/repo", "credentials"),
        ("https://user@github.com/octocat/repo", "credentials"),
        ("https://github.com:443/octocat/repo", "port"),
        ("https://github.com/octocat/repo?x=1", "query or fragment"),
        ("https://github.com/octocat/repo#section", "query or fragment"),
        ("https://github.com/octocat/../repo", "Path traversal"),
        ("https://github.com/octocat/%2e%2e/repo", "Path traversal"),
        ("https://github.com/octocat/repo/extra", "form"),
        ("https://github.com/octocat", "form"),
        ("https://github.com//repo", "form"),
        ("https://github.com/octocat/re%2Fpo", "Percent-encoded"),
    ],
)
def test_parse_github_repo_url_rejects_invalid_urls(raw_url, message):
    with pytest.raises(ValueError, match=message):
        parse_github_repo_url(raw_url)


@pytest.mark.parametrize("raw_url", ["", None])
def test_parse_github_repo_url_requires_a_url(raw_url):
    with pytest.raises(ValueError, match="required"):
        parse_github_repo_url(raw_url)
