"""
Deterministic Mathematical Intelligence Engine for NEURON
Powered by SymPy for symbolic algebra, arithmetic, and verification.
"""

import ast
from typing import Dict, Any

import sympy as sp
from sympy.parsing.sympy_parser import (
    parse_expr,
    standard_transformations,
    convert_xor,
)

_MAX_EXPR_LENGTH = 1000

_ALLOWED_AST_NODES = (
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Call,
    ast.Name,
    ast.Constant,
    ast.Load,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.Pow,
    ast.Mod,
    ast.FloorDiv,
    ast.BitXor,
    ast.UAdd,
    ast.USub,
)

_FORBIDDEN_NAMES = {
    "eval", "exec", "open", "compile", "getattr", "setattr", "delattr",
    "globals", "locals", "vars", "dir", "input", "breakpoint", "exit", "quit",
    "type", "object", "super", "classmethod", "staticmethod", "property",
    "memoryview", "bytearray", "bytes", "__import__", "__builtins__",
}

_SAFE_SYMPY_LOCALS: Dict[str, Any] = {
    "Eq": sp.Eq,
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "asin": sp.asin,
    "acos": sp.acos,
    "atan": sp.atan,
    "sinh": sp.sinh,
    "cosh": sp.cosh,
    "tanh": sp.tanh,
    "sqrt": sp.sqrt,
    "exp": sp.exp,
    "log": sp.log,
    "ln": sp.ln,
    "abs": sp.Abs,
    "Abs": sp.Abs,
    "factorial": sp.factorial,
    "floor": sp.floor,
    "ceiling": sp.ceiling,
    "Rational": sp.Rational,
    "simplify": sp.simplify,
    "expand": sp.expand,
    "factor": sp.factor,
    "pi": sp.pi,
    "E": sp.E,
    "I": sp.I,
    "oo": sp.oo,
}

_SAFE_MATH_CALLABLES = {
    "Eq", "sin", "cos", "tan", "asin", "acos", "atan",
    "sinh", "cosh", "tanh", "sqrt", "exp", "log", "ln",
    "abs", "Abs", "factorial", "floor", "ceiling", "Rational",
    "simplify", "expand", "factor",
}

_SAFE_SYMPY_GLOBALS: Dict[str, Any] = {
    "__builtins__": {},
    "Symbol": sp.Symbol,
    "Integer": sp.Integer,
    "Float": sp.Float,
    "Rational": sp.Rational,
    "Eq": sp.Eq,
}

_TRANSFORMATIONS = standard_transformations + (convert_xor,)


def _validate_math_ast(expr_str: str) -> str:
    """Validate that an expression contains only safe mathematical syntax."""
    if not isinstance(expr_str, str):
        raise ValueError("Expression must be a string")
    cleaned = expr_str.strip()
    if not cleaned:
        raise ValueError("Expression cannot be empty")
    if len(cleaned) > _MAX_EXPR_LENGTH:
        raise ValueError(f"Expression exceeds maximum length ({_MAX_EXPR_LENGTH} characters)")

    tree = ast.parse(cleaned, mode="eval")
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED_AST_NODES):
            raise ValueError(f"Disallowed expression construct: {type(node).__name__}")
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, (int, float, complex)):
                raise ValueError(f"Disallowed constant type: {type(node.value).__name__}")
        elif isinstance(node, ast.Name):
            if node.id.startswith("_") or node.id in _FORBIDDEN_NAMES:
                raise ValueError(f"Disallowed identifier: '{node.id}'")
        elif isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in _SAFE_MATH_CALLABLES:
                func_name = node.func.id if isinstance(node.func, ast.Name) else type(node.func).__name__
                raise ValueError(f"Disallowed function call: '{func_name}'")
            if node.keywords or any(isinstance(arg, ast.Starred) for arg in node.args):
                raise ValueError("Keyword and starred arguments are not allowed in math expressions")
    return cleaned


def _safe_sympify(expr_str: str, evaluate: bool = True) -> sp.Basic:
    """Parse mathematical expression safely without exposing Python eval globals."""
    cleaned = _validate_math_ast(expr_str)
    return parse_expr(
        cleaned,
        local_dict=_SAFE_SYMPY_LOCALS,
        global_dict=_SAFE_SYMPY_GLOBALS,
        transformations=_TRANSFORMATIONS,
        evaluate=evaluate,
    )


class MathEngine:
    """
    Executes symbolic mathematics, algebraic simplification, equation solving,
    and exact arithmetic verification without neural hallucination.
    """

    @staticmethod
    def evaluate_expression(expr_str: str) -> Dict[str, Any]:
        """
        Safely evaluates an algebraic or arithmetic expression using SymPy.
        Example: '25 * 14 + 180 / 4' -> 395.0
        """
        try:
            expr = _safe_sympify(expr_str, evaluate=True)
            numerical_val = float(expr.evalf()) if expr.is_real else None
            return {
                "success": True,
                "exact": str(expr),
                "numeric": numerical_val,
                "is_integer": expr.is_integer,
                "error": None
            }
        except Exception as e:
            return {
                "success": False,
                "exact": None,
                "numeric": None,
                "is_integer": False,
                "error": f"Evaluation error: {str(e)}"
            }

    @staticmethod
    def solve_equation(equation_str: str, var_str: str = "x") -> Dict[str, Any]:
        """
        Solves an equation for a variable.
        Example: '2*x + 10 - 24' (meaning 2x + 10 = 24) or 'Eq(2*x + 10, 24)'
        """
        try:
            if not isinstance(var_str, str) or not var_str.isidentifier() or var_str.startswith("_") or var_str in _FORBIDDEN_NAMES:
                raise ValueError(f"Invalid variable name: '{var_str}'")
            var = sp.Symbol(var_str)
            if "=" in equation_str and not equation_str.strip().startswith("Eq"):
                left, right = equation_str.split("=", 1)
                eq = sp.Eq(_safe_sympify(left), _safe_sympify(right))
            else:
                eq = _safe_sympify(equation_str)

            solutions = sp.solve(eq, var)
            return {
                "success": True,
                "variable": var_str,
                "solutions": [str(s) for s in solutions],
                "numeric_solutions": [float(s.evalf()) for s in solutions if s.is_real],
                "error": None
            }
        except Exception as e:
            return {
                "success": False,
                "variable": var_str,
                "solutions": [],
                "numeric_solutions": [],
                "error": f"Solver error: {str(e)}"
            }

    @staticmethod
    def verify_equality(expr1_str: str, expr2_str: str) -> Dict[str, Any]:
        """
        Verifies if two expressions are mathematically identical.
        Prevents math hallucination in reasoning verification loops.
        """
        try:
            e1 = _safe_sympify(expr1_str)
            e2 = _safe_sympify(expr2_str)
            difference = sp.simplify(e1 - e2)
            is_equal = (difference == 0)
            return {
                "success": True,
                "is_equal": bool(is_equal),
                "difference": str(difference),
                "error": None
            }
        except Exception as e:
            return {
                "success": False,
                "is_equal": False,
                "difference": None,
                "error": f"Verification error: {str(e)}"
            }
