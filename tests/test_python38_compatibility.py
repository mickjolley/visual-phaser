"""Catch Python 3.8 syntax and annotation regressions on newer interpreters."""
import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIRS = (
    "visual_phaser", "tools", "tests", "converter", "cousins",
    "parental relationship", "phased files", "segsfill", "executable_py2exe",
)


def sources():
    paths = list(ROOT.glob("*.py"))
    for directory in SOURCE_DIRS:
        paths.extend((ROOT / directory).rglob("*.py"))
    return sorted(paths)


def test_sources_parse_with_python38_grammar():
    for path in sources():
        ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path), feature_version=8)


def test_evaluated_annotations_do_not_require_python39_or_310():
    failures = []
    for path in sources():
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        if any(isinstance(node, ast.ImportFrom) and node.module == "__future__"
               and any(alias.name == "annotations" for alias in node.names) for node in tree.body):
            continue
        annotations = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                args = node.args
                arguments = args.posonlyargs + args.args + args.kwonlyargs
                arguments += [arg for arg in (args.vararg, args.kwarg) if arg is not None]
                annotations.extend(arg.annotation for arg in arguments if arg.annotation is not None)
                if node.returns is not None:
                    annotations.append(node.returns)
            elif isinstance(node, (ast.Module, ast.ClassDef)):
                # Function-local variable annotations are not evaluated.
                annotations.extend(child.annotation for child in node.body if isinstance(child, ast.AnnAssign))
        for annotation in annotations:
            for node in ast.walk(annotation):
                builtin_generic = (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
                                   and node.value.id in {"list", "dict", "tuple", "set", "frozenset", "type"})
                union = isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr)
                if isinstance(node, (ast.Subscript, ast.BinOp)) and (builtin_generic or union):
                    failures.append(f"{path.relative_to(ROOT)}:{node.lineno}")
    assert not failures, "Annotations incompatible with Python 3.8: " + ", ".join(failures)
