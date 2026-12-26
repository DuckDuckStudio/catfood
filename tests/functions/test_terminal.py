# pylint: disable=unused-argument / W0613, missing-class-docstring / C0115, too-few-public-methods / R0903

import sys
from os import PathLike
from pathlib import Path
from typing import Literal, NoReturn
from unittest.mock import Mock

import pytest

from catfood.functions import terminal
from catfood.functions.print import MSHead


class TestRunCommand:
    """
    对 `catfood.functions.terminal` 模块中的 `runCommand` 函数的测试。
    """

    @pytest.mark.parametrize("cwd", ["", b""])
    def test_runCommand_empty_cwd_raises_value_error(
        self, monkeypatch: pytest.MonkeyPatch, cwd: Literal["", b""]
    ) -> None:
        """
        `runCommand` 函数应在运行目录为空字符串时抛出 ValueError。
        """

        command = ["fcm", "get"]
        fake_run = Mock()
        monkeypatch.setattr(terminal.subprocess, "run", fake_run)

        with pytest.raises(ValueError, match="不能为空字符串"):
            terminal.runCommand(command, cwd=cwd)

        fake_run.assert_not_called()

    def test_runCommand_passes_cwd(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """
        `runCommand` 函数应将指定的运行目录传递给 `subprocess.run`。
        """

        command = ["fcm", "get"]
        fake_run = Mock(
            return_value=terminal.subprocess.CompletedProcess(
                args=command, returncode=0, stdout="", stderr=""
            )
        )

        monkeypatch.setattr(terminal.subprocess, "run", fake_run)
        ret = terminal.runCommand(command, cwd=tmp_path)

        assert ret == 0
        fake_run.assert_called_once_with(
            command, capture_output=True, text=True, check=False, cwd=tmp_path
        )

    @pytest.mark.parametrize(
        "cwd_name, create_file, error_message",
        [
            ("missing", False, "不存在"),
            ("not_a_directory", True, "不是目录"),
        ],
    )
    def test_runCommand_invalid_cwd_raises_value_error(
        self,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
        cwd_name: str,
        create_file: bool,
        error_message: str,
    ) -> None:
        """
        `runCommand` 函数应在运行路径无效时抛出 ValueError。
        """

        cwd = tmp_path / cwd_name
        if create_file:
            cwd.touch()

        fake_run = Mock()
        monkeypatch.setattr(terminal.subprocess, "run", fake_run)

        with pytest.raises(ValueError, match=error_message):
            terminal.runCommand(["fcm", "get"], cwd=cwd)

        fake_run.assert_not_called()


@pytest.mark.parametrize(
    "arg",
    [
        ["fcm", "get"],
        "fcm get"
    ]
)
def test_runCommand_success(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], arg: list[str] | str):
    def fake_run(cmd: list[str], capture_output: Literal[True], text: Literal[True], check: Literal[False], cwd: str | bytes | PathLike[str] | PathLike[bytes] | None = None):
        class Result:
            returncode = 0
            stdout: str = "你所热爱的，就是你的生活。"
            stderr: str = ""
        return Result()
    monkeypatch.setattr(terminal.subprocess, "run", fake_run)
    ret: int = terminal.runCommand(arg)
    out: str = capsys.readouterr().out
    assert ret == 0
    assert out == "你所热爱的，就是你的生活。\n"


def test_runCommand_string_quoted_argument(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    """带空格的参数应作为单个参数传递给 subprocess.run。"""

    def fake_run(cmd: list[str], capture_output: Literal[True], text: Literal[True], check: Literal[False], cwd: str | bytes | PathLike[str] | PathLike[bytes] | None = None):
        assert cmd == ["fcm", "add", "你好 世界"]

        class Result:
            returncode = 0
            stdout: str = ""
            stderr: str = ""
        return Result()

    monkeypatch.setattr(terminal.subprocess, "run", fake_run)
    ret = terminal.runCommand('fcm add "你好 世界"')
    assert ret == 0

@pytest.mark.parametrize(
    "arg",
    [
        ["fcm", "get"],
        "fcm get"
    ]
)
def test_runCommand_failure_no_retry(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], arg: list[str] | str):
    def fake_run(cmd: list[str], capture_output: Literal[True], text: Literal[True], check: Literal[False], cwd: str | bytes | PathLike[str] | PathLike[bytes] | None = None):
        class Result:
            returncode = 1
            stdout = ""
            stderr = "error"
        return Result()
    monkeypatch.setattr(terminal.subprocess, "run", fake_run)
    ret = terminal.runCommand(arg, retry=-1)
    out = capsys.readouterr().out
    assert ret == 1
    assert MSHead.Error in out
    assert "fcm" in out

@pytest.mark.parametrize(
    "arg",
    [
        ["fcm", "get"],
        "fcm get"
    ]
)
def test_runCommand_failure_no_out(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], arg: list[str] | str):
    """
    https://github.com/DuckDuckStudio/catfood/issues/43
    """

    def fake_run(cmd: list[str], capture_output: Literal[True], text: Literal[True], check: Literal[False], cwd: str | bytes | PathLike[str] | PathLike[bytes] | None = None):
        class Result:
            returncode = 1
            stdout = None
            stderr = None
        return Result()
    monkeypatch.setattr(terminal.subprocess, "run", fake_run)
    ret = terminal.runCommand(arg, retry=-1)
    out = capsys.readouterr().out
    assert ret == 1
    assert MSHead.Error in out
    assert "fcm" in out

@pytest.mark.parametrize(
    "arg",
    [
        ["git", "status"],
        "git status"
    ]
)
def test_runCommand_failure_git_non_network(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], arg: list[str] | str):
    def fake_run(cmd: list[str], capture_output: Literal[True], text: Literal[True], check: Literal[False], cwd: str | bytes | PathLike[str] | PathLike[bytes] | None = None):
        class Result:
            returncode = 128
            stdout: str = ""
            stderr: str = "fatal: not a git repository"
        return Result()
    monkeypatch.setattr(terminal.subprocess, "run", fake_run)
    ret: int = terminal.runCommand(arg, retry=30)
    out: str = capsys.readouterr().out
    assert ret == 128
    assert MSHead.Error in out
    assert MSHead.Warning in out

@pytest.mark.parametrize(
    "arg, retry",
    [
        ## Git
        # 等待一定时间后重试
        (["git", "pull"], 1),
        ("git pull", 1),
        # 立即重试
        (["git", "pull"], 0),
        ("git pull", 0),

        ## 其他
        # 等待一定时间后重试
        (["fcm", "get"], 1),
        ("fcm get", 1),
        # 立即重试
        (["fcm", "get"], 0),
        ("fcm get", 0),
    ]
)
def test_runCommand_failure_retry(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], arg: list[str] | str, retry: int):
    call_count: int = 0
    def fake_run(cmd: list[str], capture_output: Literal[True], text: Literal[True], check: Literal[False], cwd: str | bytes | PathLike[str] | PathLike[bytes] | None = None):
        nonlocal call_count
        call_count += 1
        class Result:
            returncode: int = 1 if call_count < 2 else 0
            stdout: str = ""
            stderr: str = "unable to access" if call_count < 2 else ""
        return Result()
    monkeypatch.setattr(terminal.subprocess, "run", fake_run)
    monkeypatch.setattr(terminal.time, "sleep", lambda x: None) # pyright: ignore[reportUnknownLambdaType, reportUnknownArgumentType]
    ret: int = terminal.runCommand(arg, retry=retry)
    out: str = capsys.readouterr().out
    assert ret == 0
    assert MSHead.Error in out
    assert MSHead.Information in out

@pytest.mark.parametrize(
    "arg",
    [
        ["fcm", "get"],
        "fcm get"
    ]
)
def test_runCommand_FileNotFound(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], arg: list[str] | str):
    def fake_run(cmd: list[str], capture_output: Literal[True], text: Literal[True], check: Literal[False], cwd: str | bytes | PathLike[str] | PathLike[bytes] | None = None) -> NoReturn:
        raise FileNotFoundError()
    monkeypatch.setattr(terminal.subprocess, "run", fake_run)
    ret: int = terminal.runCommand(arg)
    out: str = capsys.readouterr().out
    assert ret == 1
    assert MSHead.Error in out
    assert "未找到" in out

@pytest.mark.parametrize(
    "arg",
    [
        ["fcm", "get"],
        "fcm get"
    ]
)
def test_runCommand_keyboard_interrupt(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], arg: list[str] | str):
    def fake_run(cmd: list[str], capture_output: Literal[True], text: Literal[True], check: Literal[False], cwd: str | bytes | PathLike[str] | PathLike[bytes] | None = None) -> NoReturn:
        raise KeyboardInterrupt()
    monkeypatch.setattr(terminal.subprocess, "run", fake_run)
    with pytest.raises(KeyboardInterrupt):
        terminal.runCommand(arg)
    out: str = capsys.readouterr().out
    assert MSHead.Error in out
    assert "KeyboardInterrupt" in out

def test_runCommand_max_retry_0(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    """不重试"""
    call_count: int = 0
    def fake_run(cmd: list[str], capture_output: Literal[True], text: Literal[True], check: Literal[False], cwd: str | bytes | PathLike[str] | PathLike[bytes] | None = None):
        nonlocal call_count
        call_count += 1
        class Result:
            returncode = 1
            stdout = ""
            stderr = "error"
        return Result()
    monkeypatch.setattr(terminal.subprocess, "run", fake_run)
    ret = terminal.runCommand("fcm get", retry=0, max_retry=0)
    out = capsys.readouterr().out
    assert ret == 1
    assert MSHead.Error in out
    assert "fcm" in out
    assert "已达到最大重试次数" in out
    # 当 max_retry=0 时，不应进行重试，运行次数为 1
    assert call_count == 1

def test_runCommand_max_retry_1(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    """重试一次"""
    call_count: int = 0
    def fake_run(cmd: list[str], capture_output: Literal[True], text: Literal[True], check: Literal[False], cwd: str | bytes | PathLike[str] | PathLike[bytes] | None = None):
        nonlocal call_count
        call_count += 1
        class Result:
            returncode: int = 1
            stdout: str = ""
            stderr: str = "unable to access"
        return Result()
    monkeypatch.setattr(terminal.subprocess, "run", fake_run)
    ret = terminal.runCommand("fcm get", retry=0, max_retry=1)
    out = capsys.readouterr().out
    assert ret == 1
    assert MSHead.Error in out
    assert "fcm" in out
    assert "已达到最大重试次数" in out
    # 允许重试一次，应调用两次
    assert call_count == 2

def test_calculateCharactersDisplayed_win(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(sys, "platform", "win32")
    # 仅 ASCII
    assert terminal.calculateCharactersDisplayed("abc") == 3
    # 中文字符
    assert terminal.calculateCharactersDisplayed("一块钱还是神秘礼物？") == 20
    # 特殊字符
    assert terminal.calculateCharactersDisplayed("♪") == 1
    # 混合
    assert terminal.calculateCharactersDisplayed("a你b好") == 6
    # 带 ANSI 颜色
    assert terminal.calculateCharactersDisplayed("\x1b[31m红色\x1b[0m") == 4

def test_calculateCharactersDisplayed_nonwin(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(sys, "platform", "linux")
    with pytest.raises(terminal.OperationNotSupported):
        terminal.calculateCharactersDisplayed("abc")
