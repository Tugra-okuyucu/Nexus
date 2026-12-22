import base64
import unittest
from unittest.mock import Mock, patch
import urllib.error
import nexus as nx

class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.rows = {"dil":"Türkçe"}
        self.gh = nx.GitHub("not_a_credential")
        self.meta = dict(id=nx.REPO_ID, full_name=nx.REPO, private=True,
                         visibility="private", default_branch="main", archived=False)
        self.item = dict(type="file", path="memory/USER.md", sha="a"*40, encoding="base64",
            content=base64.b64encode(nx.dump("USER", self.rows).encode()).decode())

    def test_update(self):
        more=nx.modify(self.rows, "add","saat","Sabah")
        more=nx.modify(more, "edit","saat","Akşam")
        self.assertEqual("Akşam", more["saat"])
        self.assertEqual(nx.modify(more,"forget","saat"),self.rows)
        self.assertEqual(nx.parse("USER", nx.dump("USER", more)),more)

    def test_bad_operation(self):
        for op in ("edit","forget"):
            with self.assertRaises(ValueError):
                nx.modify({},op,"eksik","Yeni")
        with self.assertRaises(ValueError):
            nx.modify(self.rows,"add","dil","İngilizce")

    def test_private_only(self):
        for case in (dict(private=False),dict(visibility="public"),dict(id=1),dict(archived=True),
                     dict(full_name="someone/else"),dict(default_branch="test")):
            self.gh.api=Mock(return_value={**self.meta,**case})
            with self.assertRaises(ValueError):
                self.gh.write("USER",self.rows,"a"*40)
            self.gh.api.assert_called_once_with("")

    def test_safety(self):
        for x in ("mail@example.org","parola örneği","iki\nsatır","1234567890123",
                  "https://example.org", "Tedavi bilgisi", "a"*361, "<b>yanlış"):
            with self.assertRaises(ValueError):
                nx.validate("deneme",x)
        with self.assertRaises(ValueError):
            nx.path_for("../.github")
        with self.assertRaises(ValueError):
            nx.parse("USER",nx.dump("USER",self.rows)+"- **dil** — Tekrar\n")

    def test_roundtrip(self):
        self.gh.api=Mock(side_effect=[self.meta,{"content":{"sha":"a"*40},"commit":{"sha":"b"*40}},
                                      self.meta,self.item])
        self.assertEqual(self.gh.write("USER",self.rows,"c"*40),"b"*40)
        path,body=self.gh.api.call_args_list[1].args
        self.assertEqual(path,"/contents/memory/USER.md")
        self.assertEqual(body["sha"],"c"*40)
        self.assertEqual(body["content"],self.item["content"])
        self.assertNotIn("Türkçe",body["message"])

    def test_verification_mismatch(self):
        self.gh.api=Mock(side_effect=[self.meta,{"content":{"sha":"c"*40}},
                                      self.meta,self.item])
        with self.assertRaises(ValueError):
            self.gh.write("USER",self.rows,"b"*40)
        self.assertEqual(self.gh.api.call_count,4)

    def test_conflict_no_retry(self):
        self.gh.opener.open=Mock(side_effect=urllib.error.HTTPError("test",409,"conflict",{},None))
        with self.assertRaisesRegex(ValueError,"409"):
            self.gh.api("/contents/memory/USER.md",{})
        self.gh.opener.open.assert_called_once()

    def test_cancel(self):
        with patch("sys.argv",["nexus.py","forget","USER","dil"]),patch("sys.stdin.isatty",return_value=True), \
            patch("nexus.credential",return_value="dummy"),patch("nexus.GitHub.read",return_value=(self.rows,"a"*40)), \
            patch("nexus.GitHub.write") as write,patch("builtins.input",return_value="hayır"):
            nx.run()
            write.assert_not_called()

if __name__ == "__main__":
    unittest.main()
