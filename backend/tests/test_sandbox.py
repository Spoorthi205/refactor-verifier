from app.config import TEST_TIMEOUT_SECONDS
from app.sandbox import SubprocessRunner, docker_command, get_runner

TEST = "def test_ok():\n    assert True\n"


def test_runner_reports_pass_and_names():
    result = SubprocessRunner().run_pytest({"test_a.py": TEST}, TEST_TIMEOUT_SECONDS)
    assert result["status"] == "passed" and result["passed_names"] == ["test_a.py::test_ok"]


def test_default_runner_is_subprocess():
    assert isinstance(get_runner(), SubprocessRunner)


def test_runner_hides_secrets(monkeypatch):
    monkeypatch.setenv("SOME_TOKEN", "x")
    test = "import os\n\ndef test_hidden():\n    assert 'SOME_TOKEN' not in os.environ\n"
    assert SubprocessRunner().run_pytest({"test_a.py": test}, 20)["status"] == "passed"


def test_docker_command_has_safety_flags():
    command = docker_command("/tmp/x", "name")
    assert command[command.index("--network") + 1] == "none"
    for flag in ("--memory", "--cpus", "--read-only", "--pids-limit"):
        assert flag in command
