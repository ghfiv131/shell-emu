"""Тесты формирования PlantUML и сохранения SVG."""

import os
import tempfile
import unittest
from unittest import mock

from tests.test_testrepo import FAKE_SVG, run_cli
from depgraph import plantuml
from depgraph.errors import DepgraphError
from depgraph.graph import build_graph
from depgraph.plantuml import encode, render_svg, to_plantuml

SVG = b'<?xml version="1.0"?><svg xmlns="http://www.w3.org/2000/svg"/>'


def graph_of(edges, root="A"):
    """Построить граф по словарю рёбер."""
    return build_graph(root, lambda vertex: edges.get(vertex, []))


class PlantUmlTextTest(unittest.TestCase):
    """Текст диаграммы."""

    def test_structure(self):
        """Узлы, рёбра, выделение корня, рамка @startuml/@enduml."""
        text = to_plantuml(graph_of({"A": ["B"]}))
        self.assertTrue(text.startswith("@startuml\n"))
        self.assertTrue(text.endswith("@enduml\n"))
        self.assertIn('rectangle "A" as n0 #LightBlue', text)
        self.assertIn('rectangle "B" as n1\n', text)
        self.assertIn("n0 --> n1", text)

    def test_cycle_edges_red(self):
        """Рёбра цикла выделены красным, остальные - обычные."""
        text = to_plantuml(graph_of({"A": ["B", "C"], "B": ["A"]}))
        self.assertIn("n0 -[#Red]-> n1", text)
        self.assertIn("n1 -[#Red]-> n0", text)
        self.assertIn("n0 --> n2", text)

    def test_reverse_direction(self):
        """В обратном графе стрелка по-прежнему «зависит от»."""
        text = to_plantuml(graph_of({"D": ["B"]}, root="D"), reverse=True)
        self.assertIn("n1 --> n0", text)
        self.assertIn("Reverse dependencies of D", text)


class RenderTest(unittest.TestCase):
    """Кодирование и получение SVG."""

    def test_encode_reference(self):
        """Эталонный пример из документации PlantUML."""
        self.assertEqual(encode("Bob -> Alice : hello"),
                         "SyfFKj2rKt3CoKnELR1Io4ZDoSa70000")

    def test_render(self):
        """Запрос к серверу и проверка ответа."""
        with mock.patch.object(plantuml, "download",
                               return_value=SVG) as download:
            self.assertEqual(render_svg("@startuml\n@enduml", "http://s/"),
                             SVG)
        self.assertTrue(download.call_args[0][0].startswith("http://s/svg/"))

    def test_not_svg(self):
        """Ответ не SVG - ошибка."""
        with mock.patch.object(plantuml, "download", return_value=b"<html>"):
            with self.assertRaises(DepgraphError):
                render_svg("x")


class CliTest(unittest.TestCase):
    """Сохранение файлов приложением."""

    def test_files_saved(self):
        """Сохраняются .puml и .svg с именем из параметра output."""
        with tempfile.TemporaryDirectory() as tmp:
            config = os.path.join(tmp, "c.csv")
            output = os.path.join(tmp, "graph.svg")
            repo = os.path.join(os.getcwd(), "testrepos", "cycle.txt")
            with open(config, "w", encoding="utf-8") as file:
                file.write(f"key,value\npackage,A\nrepository,{repo}\n"
                           f"test_mode,true\nversion,latest\n"
                           f"output,{output}\n")
            code, out, _ = run_cli(config)
            self.assertEqual(code, 0)
            self.assertIn("1 cycles", out)
            with open(output, "rb") as file:
                self.assertEqual(file.read(), FAKE_SVG)
            self.assertTrue(os.path.exists(os.path.join(tmp, "graph.puml")))


if __name__ == "__main__":
    unittest.main()
