"""
Unit tests for Deterministic Tools (MathEngine, ASTParserTool, CodeSandbox)
"""

from gliacore.tools.math_engine import MathEngine
from gliacore.tools.ast_parser import ASTParserTool
from gliacore.tools.code_sandbox import CodeSandbox


def test_math_engine_evaluate():
    engine = MathEngine()
    res = engine.evaluate_expression("25 * 4 + 180 / 3")
    assert res["success"] is True
    assert res["numeric"] == 160.0


def test_math_engine_solve():
    engine = MathEngine()
    res = engine.solve_equation("3*x - 15 = 0", var_str="x")
    assert res["success"] is True
    assert res["solutions"] == ["5"]


def test_ast_parser_valid_code():
    code = """
def multiply(a: int, b: int) -> int:
    return a * b
"""
    res = ASTParserTool.validate_syntax(code)
    assert res["valid"] is True
    assert res["error"] is None

    struct = ASTParserTool.extract_structure(code)
    assert struct["success"] is True
    assert "multiply" in struct["functions"]


def test_ast_parser_syntax_error():
    broken_code = "def broken(a, b: return a +"
    res = ASTParserTool.validate_syntax(broken_code)
    assert res["valid"] is False
    assert res["error"] is not None
    assert res["line"] is not None


def test_code_sandbox_execution():
    code = """
def test_func():
    return 42

result = test_func()
print(f"Output: {result}")
"""
    res = CodeSandbox.run_isolated(code)
    assert res["success"] is True
    assert "Output: 42" in res["stdout"]
    assert "result" in res["locals_keys"]


def test_math_engine_blocks_code_execution():
    """Verify MathEngine rejects arbitrary Python code injection payloads."""
    engine = MathEngine()
    payloads = [
        "__import__('os').system('echo pwned')",
        "__import__('math').sqrt(16)",
        "open('pyproject.toml').read()",
        "(1).__class__.__base__.__subclasses__()",
        "eval('1 + 1')",
    ]
    for payload in payloads:
        res_eval = engine.evaluate_expression(payload)
        assert res_eval["success"] is False

        res_solve = engine.solve_equation(payload)
        assert res_solve["success"] is False

        res_eq = engine.verify_equality(payload, "0")
        assert res_eq["success"] is False

    bad_var = engine.solve_equation("x - 1 = 0", var_str="__import__")
    assert bad_var["success"] is False


def test_math_engine_valid_symbolic_and_trig():
    """Verify MathEngine still supports ^ power syntax, Eq(), functions, and equality checks."""
    engine = MathEngine()
    poly = engine.solve_equation("3*x^2 - 12 = 0")
    assert poly["success"] is True
    assert sorted(poly["solutions"]) == ["-2", "2"]

    eq_res = engine.solve_equation("Eq(2*x + 10, 24)")
    assert eq_res["success"] is True
    assert eq_res["solutions"] == ["7"]

    trig = engine.evaluate_expression("sin(pi/2) + sqrt(16)")
    assert trig["success"] is True
    assert trig["numeric"] == 5.0

    verif = engine.verify_equality("2*(x + 1)", "2*x + 2")
    assert verif["success"] is True
    assert verif["is_equal"] is True
