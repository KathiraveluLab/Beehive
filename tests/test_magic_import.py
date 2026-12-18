import importlib
import sys


def test_app_imports_without_python_magic(monkeypatch):
    """The app must still start when python-magic is not installed."""
    monkeypatch.setitem(sys.modules, "magic", None)

    # Re-import app with magic unavailable, then put the original module back
    # so later tests keep using the shared app instance.
    original_app = sys.modules.pop("app", None)
    try:
        imported_app = importlib.import_module("app")

        assert imported_app.app is not None
        assert imported_app.magic is None
    finally:
        if original_app is not None:
            sys.modules["app"] = original_app
        else:
            sys.modules.pop("app", None)
