"""Keep source inspection and the effective public memory API in agreement."""
import ast
from collections import Counter
import inspect

from shunollo_core.memory.base import AbstractMemory


def test_host_methods_have_one_declaration_each():
    definition = ast.parse(inspect.getsource(AbstractMemory)).body[0]
    names = Counter(
        node.name for node in definition.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    )
    assert {name for name, count in names.items() if count > 1} == set()


def test_published_feedback_and_audit_defaults():
    for name in ("get_audit_logs", "get_recent_cluster_feedback"):
        assert name in AbstractMemory.__abstractmethods__
        signature = inspect.signature(getattr(AbstractMemory, name))
        assert signature.parameters["limit"].default == 100
