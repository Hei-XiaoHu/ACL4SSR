import os
import unittest
from unittest.mock import patch
from urllib.request import HTTPRedirectHandler

from github_api import make_request


class GitHubAuthTest(unittest.TestCase):
    @patch.dict(os.environ, {}, clear=True)
    def test_optional_token(self):
        url = "https://api.github.com/meta"
        self.assertFalse(make_request(url, "test").has_header("Authorization"))
        os.environ["GITHUB_TOKEN"] = "actions"
        self.assertEqual(make_request(url, "test").get_header("Authorization"), "Bearer actions")
        os.environ["GH_TOKEN"] = "local"
        self.assertEqual(make_request(url, "test").get_header("Authorization"), "Bearer local")

    @patch.dict(os.environ, {"GH_TOKEN": "test"}, clear=True)
    def test_other_hosts_and_redirects(self):
        for url in ("http://api.github.com/meta", "https://api.github.com.example.org/meta",
                    "https://raw.githubusercontent.com/test", "https://anti-ad.net/domains.txt"):
            self.assertFalse(make_request(url, "test").has_header("Authorization"), url)
        req = make_request("https://api.github.com/meta", "test")
        redirected = HTTPRedirectHandler().redirect_request(req, None, 302, "", {}, "https://example.org/")
        self.assertFalse(redirected.has_header("Authorization"))
