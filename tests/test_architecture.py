"""Keep the runtime import graph acyclic and the compiler independent of operations."""
import ast
import unittest
from graphlib import TopologicalSorter
from importlib.util import resolve_name

from tests.support import ROOT


def package_imports():
    modules = {}
    for file in (ROOT / "router").rglob("*.py"):
        parts = file.relative_to(ROOT).with_suffix("").parts
        name = ".".join(parts[:-1] if parts[-1] == "__init__" else parts)
        modules[name] = file

    graph = {name: set() for name in modules}
    for name, file in modules.items():
        package = name if file.name == "__init__.py" else name.rpartition(".")[0]
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                graph[name].update(alias.name for alias in node.names if alias.name in modules)
            elif isinstance(node, ast.ImportFrom):
                base = resolve_name("." * node.level + (node.module or ""), package)
                for alias in node.names:
                    child = f"{base}.{alias.name}"
                    if child in modules:
                        graph[name].add(child)
                    elif base in modules:
                        graph[name].add(base)
    return graph


class ArchitectureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.imports = package_imports()

    def test_runtime_imports_are_acyclic(self):
        # CycleError includes the module chain, including function-local imports.
        tuple(TopologicalSorter(self.imports).static_order())

    def test_compatibility_module_is_only_an_entry_point(self):
        for name, imports in self.imports.items():
            self.assertNotIn("router.core", imports, name)
        self.assertFalse(self.imports["router.repository"])

    def test_compiler_and_record_checks_have_separate_dependencies(self):
        operations = {"router.academic", "router.catalog", "router.channels", "router.cli",
                      "router.receipts", "router.releases", "router.validation"}
        forbidden = {
            "router.compiler": operations,
            "router.routing": operations | {"router.compiler", "router.design"},
            "router.academic": (operations - {"router.academic"}) | {"router.compiler", "router.design"},
        }
        for start, excluded in forbidden.items():
            visited = set()
            todo = [start]
            while todo:
                current = todo.pop()
                visited.add(current)
                todo.extend(self.imports[current] - visited)
            self.assertFalse(visited & excluded, f"{start} reaches {visited & excluded}")
