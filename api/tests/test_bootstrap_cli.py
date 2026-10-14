import pytest

from database import bootstrap


def test_invalid_password_is_not_disclosed(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["bootstrap", "--username", "admin", "--email", "admin@example.org", "--name", "Alice", "--surname", "Martin"])
    monkeypatch.setattr(bootstrap.getpass, "getpass", lambda _: "short")
    with pytest.raises(SystemExit) as error:
        bootstrap.main()
    assert error.value.code == 2
    output = capsys.readouterr().err
    assert "at least 8 characters" in output
    assert "short" not in output
    assert "Traceback" not in output
