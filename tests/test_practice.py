"""Offline tests for all five stages."""
import io
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

from src.config import validate, load_config
from src.graph import build_graph, load_order, test_repository as read_testrepo
from src.maven import MavenRepository, read_pom
from src.main import main
from src.visual import ascii_tree, mermaid

ROOT = Path(__file__).resolve().parents[1]
DIAMOND = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}


class PracticeTests(unittest.TestCase):
    """Tests for configuration, Maven, BFS, order and output."""

    def test_config(self):
        c = load_config(ROOT / "configs/junit.toml")
        self.assertEqual(c.package, "junit:junit")
        self.assertEqual(c.version, "4.13.2")

    def test_bad_parameters(self):
        data = dict(package="g:a", repository="https://example.org",
                    test_mode=False, version="1", ascii_tree=True)
        invalid = dict(package="bad", repository="", test_mode="false",
                       version="*", ascii_tree=1)
        for key, value in invalid.items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate({**data, key: value})

    def test_bad_repository(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.toml"
            path.write_text('package="g:a"\nrepository="ftp://x"\n'
                            'test_mode=false\nversion="1"\nascii_tree=true')
            with self.assertRaises(ValueError):
                load_config(path)

    def test_pom_url(self):
        payload = b'<project xmlns="http://maven.apache.org/POM/4.0.0"/>'
        with patch("src.maven.urlopen", return_value=io.BytesIO(payload)) as p:
            self.assertEqual(read_pom("https://x", "g.a:b:1").tag, "project")
            p.assert_called_once_with("https://x/g/a/b/1/b-1.pom", timeout=15)

    def test_maven(self):
        parent = '''<project><properties><v>2</v></properties>
        <dependencyManagement><dependencies><dependency><groupId>g</groupId>
        <artifactId>b</artifactId><version>${v}</version></dependency>
        </dependencies></dependencyManagement></project>'''
        child = '''<project><parent><groupId>g</groupId>
        <artifactId>p</artifactId>
        <version>1</version></parent><dependencies>
        <dependency><groupId>g</groupId><artifactId>b</artifactId></dependency>
        <dependency><groupId>g</groupId><artifactId>t</artifactId>
        <version>1</version><scope>test</scope></dependency>
        <dependency><groupId>g</groupId><artifactId>o</artifactId>
        <version>1</version><optional>true</optional></dependency>
        </dependencies></project>'''
        poms = {"g:p:1": parent, "g:a:1": child}
        repo = MavenRepository("https://x", lambda _, c: ET.fromstring(poms[c]))
        self.assertEqual(repo.neighbors("g:a:1"), ["g:b:2"])
        self.assertEqual(repo.neighbors("g:a:1"), ["g:b:2"])
        self.assertEqual(len(repo.cache), 2)

    def test_bfs(self):
        graph = build_graph("A", DIAMOND.__getitem__)
        self.assertEqual(list(graph), ["A", "B", "C", "D"])
        self.assertEqual(graph, DIAMOND)

    def test_cycles(self):
        graph = build_graph("A", {"A": ["B"], "B": ["A"]}.__getitem__)
        self.assertEqual(graph, {"A": ["B"], "B": ["A"]})
        self.assertEqual(load_order(graph), ([], ["A", "B"]))

    def test_self_loop(self):
        graph = build_graph("A", lambda _: ["A"])
        self.assertEqual(graph, {"A": ["A"]})
        self.assertIn("[repeat]", ascii_tree("A", graph))

    def test_long_chain(self):
        size = 2000
        graph = build_graph(0, lambda n: [n + 1] if n < size else [])
        self.assertEqual(len(graph), size + 1)

    def test_testrepo(self):
        self.assertEqual(read_testrepo(ROOT / "testrepos/diamond.txt"),
                         DIAMOND)

    def test_order(self):
        order, blocked = load_order(DIAMOND)
        self.assertEqual(order, ["D", "B", "C", "A"])
        self.assertFalse(blocked)

    def test_visual(self):
        self.assertIn('n0["A"]', mermaid(DIAMOND))
        self.assertIn("n2 --> n3", mermaid(DIAMOND))
        self.assertIn("D [repeat]", ascii_tree("A", DIAMOND))

    def test_cli(self):
        output = io.StringIO()
        with redirect_stdout(output):
            code = main(["-c", str(ROOT / "configs/diamond.toml")])
        self.assertEqual(code, 0)
        self.assertIn("flowchart TD", output.getvalue())

    def test_cli_error(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(main(["-c", "missing.toml"]), 2)
