"""仅为 GitHub 官方 API 的 HTTPS 请求添加认证。"""
import os
from urllib.request import Request


def make_request(url: str, user_agent: str) -> Request:
    req = Request(url, headers={"User-Agent": user_agent})
    if req.type == "https" and req.host == "api.github.com":
        req.add_header("Accept", "application/vnd.github+json")
        token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if token:
            # 即使 GitHub 将请求重定向至其他站点，也不向后续请求传递令牌。
            req.add_unredirected_header("Authorization", f"Bearer {token}")
    return req
