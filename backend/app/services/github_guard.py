import ipaddress
from urllib.parse import unquote, urlsplit


def parse_github_repo_url(raw_url: str) -> tuple[str, str]:
    """Parse a canonical GitHub repository URL into its owner and repository."""
    if not isinstance(raw_url, str) or not raw_url:
        raise ValueError("A GitHub repository URL is required")

    try:
        parsed = urlsplit(raw_url)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise ValueError("Invalid GitHub repository URL") from exc

    if parsed.scheme.lower() != "https":
        raise ValueError("GitHub repository URLs must use https")
    if parsed.username is not None or parsed.password is not None or "@" in parsed.netloc:
        raise ValueError("GitHub repository URLs must not contain credentials")
    if port is not None:
        raise ValueError("GitHub repository URLs must not specify a port")
    if hostname is None:
        raise ValueError("GitHub repository URL must include a host")

    normalized_host = hostname.lower()
    if normalized_host == "localhost" or normalized_host.endswith(".localhost"):
        raise ValueError("Localhost is not a valid GitHub host")
    try:
        address = ipaddress.ip_address(normalized_host)
    except ValueError:
        address = None
    if address is not None and (address.is_private or address.is_loopback):
        raise ValueError("Private and loopback IP addresses are not allowed")
    if normalized_host != "github.com":
        raise ValueError("GitHub repository URLs must use github.com")

    if parsed.query or parsed.fragment:
        raise ValueError("GitHub repository URLs must not include a query or fragment")

    path = parsed.path.rstrip("/")
    if "\\" in path:
        raise ValueError("Path traversal is not allowed in GitHub repository URLs")
    decoded_path = unquote(path)
    if any(segment in {".", ".."} for segment in decoded_path.split("/")):
        raise ValueError("Path traversal is not allowed in GitHub repository URLs")

    segments = path.lstrip("/").split("/")
    if len(segments) != 2 or not all(segments):
        raise ValueError("GitHub repository URL must have the form /<owner>/<repo>")

    owner, repo = segments
    if repo.endswith(".git"):
        repo = repo[:-4]
    if not owner or not repo or owner in {".", ".."} or repo in {".", ".."}:
        raise ValueError("GitHub repository URL must include a valid owner and repository")
    if "%" in owner or "%" in repo:
        raise ValueError("Percent-encoded owner and repository names are not allowed")

    return owner, repo
