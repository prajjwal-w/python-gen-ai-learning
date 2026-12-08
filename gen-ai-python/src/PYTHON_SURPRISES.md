# Five Python Surprises for a Go Developer

Coming from Go, a few Python conventions and behaviours took some
getting used to. Here are five surprises and how they were handled
during the learning process.

1.  **Type hints do not make Python statically typed**\
    Python allows type annotations such as `value: int` and
    `str | None`, but it does not enforce them at runtime. I treated
    annotations as documentation and tooling support, and used tests and
    validation where runtime guarantees were needed.

2.  **Indentation defines code blocks**\
    Unlike Go's braces, Python uses consistent indentation to define
    functions, loops, conditionals, and classes. I followed the standard
    four-space convention and relied on formatting and linting tools to
    catch inconsistent indentation.

3.  **`None` is explicit and common**\
    Python uses `None` to represent the absence of a value. For optional
    values, annotations such as `AsyncEngine | None` make that
    possibility visible. I handled these cases with explicit `is None`
    checks before using the value.

4.  **Decorators can change how functions behave**\
    Syntax such as `@field_validator(...)` is not just an annotation; it
    applies a decorator to a function. While working with Pydantic v2, a
    validator-signature error showed that the decorated function must
    follow the library's expected method signature. I checked the
    Pydantic v2 API and adjusted the validator accordingly.

5.  **Imports and package exports need deliberate organisation**\
    Python packages use `__init__.py` to define package-level behaviour,
    and importing a name does not automatically mean it is part of the
    intended public API. A Ruff `F401` warning for an imported but
    unused symbol highlighted this. I either removed unnecessary imports
    or explicitly exposed intended public names through `__all__`.

## Takeaway

Python is more flexible and relies more on runtime behaviour and tooling
than Go. Type hints, tests, Pydantic validation, and Ruff help bring
structure and catch mistakes early while keeping the language's
flexibility.
