# pylint: disable=unused-argument / W0613, missing-class-docstring / C0115, too-few-public-methods / R0903

import sys
from pathlib import Path
from typing import Literal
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

    @pytest.mark.parametrize("arg", [["fcm", "get"], "fcm get"])
    def test_runCommand_success(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        arg: list[str] | str,
    ) -> None:
        """
        `runCommand` 函数应执行命令并输出标准输出。
        """

        fake_run = Mock(
            return_value=terminal.subprocess.CompletedProcess(
                args=arg, returncode=0, stdout="你所热爱的，就是你的生活。", stderr=""
            )
        )
        monkeypatch.setattr(terminal.subprocess, "run", fake_run)

        ret = terminal.runCommand(arg)

        assert ret == 0
        assert capsys.readouterr().out == "你所热爱的，就是你的生活。\n"
        fake_run.assert_called_once()

    def test_runCommand_string_quoted_argument(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """
        `runCommand` 函数应将带空格的字符串参数作为单个参数传递。
        """

        fake_run = Mock(
            return_value=terminal.subprocess.CompletedProcess(
                args=["fcm", "add", "你好 世界"],
                returncode=0,
                stdout="",
                stderr="",
            )
        )
        monkeypatch.setattr(terminal.subprocess, "run", fake_run)

        ret = terminal.runCommand('fcm add "你好 世界"')

        assert ret == 0
        fake_run.assert_called_once_with(
            ["fcm", "add", "你好 世界"],
            capture_output=True,
            text=True,
            check=False,
            cwd=None,
        )

    @pytest.mark.parametrize("arg", [["fcm", "get"], "fcm get"])
    def test_runCommand_failure_no_retry(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        arg: list[str] | str,
    ) -> None:
        """
        `runCommand` 函数在禁用重试时应返回命令的退出代码。
        """

        fake_run = Mock(
            return_value=terminal.subprocess.CompletedProcess(
                args=arg, returncode=1, stdout="", stderr="error"
            )
        )
        monkeypatch.setattr(terminal.subprocess, "run", fake_run)

        ret = terminal.runCommand(arg, retry=-1)
        out = capsys.readouterr().out

        assert ret == 1
        assert MSHead.Error in out
        assert "fcm" in out
        fake_run.assert_called_once()

    @pytest.mark.parametrize("arg", [["fcm", "get"], "fcm get"])
    def test_runCommand_failure_no_out(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        arg: list[str] | str,
    ) -> None:
        """
        `runCommand` 函数应处理标准输出和错误输出均为空的情况。
        """

        fake_run = Mock(
            return_value=terminal.subprocess.CompletedProcess(
                args=arg, returncode=1, stdout=None, stderr=None
            )
        )
        monkeypatch.setattr(terminal.subprocess, "run", fake_run)

        ret = terminal.runCommand(arg, retry=-1)
        out = capsys.readouterr().out

        assert ret == 1
        assert MSHead.Error in out
        assert "fcm" in out
        fake_run.assert_called_once()

    @pytest.mark.parametrize("arg", [["git", "status"], "git status"])
    def test_runCommand_failure_git_non_network(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        arg: list[str] | str,
    ) -> None:
        """
        `runCommand` 函数遇到 Git 非网络错误时应拒绝重试。
        """

        fake_run = Mock(
            return_value=terminal.subprocess.CompletedProcess(
                args=arg,
                returncode=128,
                stdout="",
                stderr="fatal: not a git repository",
            )
        )
        monkeypatch.setattr(terminal.subprocess, "run", fake_run)

        ret = terminal.runCommand(arg, retry=30)
        out = capsys.readouterr().out

        assert ret == 128
        assert MSHead.Error in out
        assert MSHead.Warning in out
        fake_run.assert_called_once()

    @pytest.mark.parametrize(
        "arg, retry",
        [
            (["git", "pull"], 1),
            ("git pull", 1),
            (["git", "pull"], 0),
            ("git pull", 0),
            (["fcm", "get"], 1),
            ("fcm get", 1),
            (["fcm", "get"], 0),
            ("fcm get", 0),
        ],
    )
    def test_runCommand_failure_retry(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        arg: list[str] | str,
        retry: int,
    ) -> None:
        """
        `runCommand` 函数应在失败后重试并返回后续命令的退出代码。
        """

        fake_run = Mock(
            side_effect=[
                terminal.subprocess.CompletedProcess(
                    args=arg, returncode=1, stdout="", stderr="unable to access"
                ),
                terminal.subprocess.CompletedProcess(
                    args=arg, returncode=0, stdout="", stderr=""
                ),
            ]
        )
        fake_sleep = Mock()
        monkeypatch.setattr(terminal.subprocess, "run", fake_run)
        monkeypatch.setattr(terminal.time, "sleep", fake_sleep)

        ret = terminal.runCommand(arg, retry=retry)
        out = capsys.readouterr().out

        assert ret == 0
        assert MSHead.Error in out
        assert MSHead.Information in out
        assert fake_run.call_count == 2
        if retry > 0:
            fake_sleep.assert_called_once_with(1)
        else:
            fake_sleep.assert_not_called()

    @pytest.mark.parametrize("arg", [["fcm", "get"], "fcm get"])
    def test_runCommand_FileNotFound(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        arg: list[str] | str,
    ) -> None:
        """
        `runCommand` 函数应在找不到命令时返回错误代码并显示提示。
        """

        fake_run = Mock(side_effect=FileNotFoundError)
        monkeypatch.setattr(terminal.subprocess, "run", fake_run)

        ret = terminal.runCommand(arg)
        out = capsys.readouterr().out

        assert ret == 1
        assert MSHead.Error in out
        assert "未找到" in out
        fake_run.assert_called_once()

    @pytest.mark.parametrize("arg", [["fcm", "get"], "fcm get"])
    def test_runCommand_keyboard_interrupt(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        arg: list[str] | str,
    ) -> None:
        """
        `runCommand` 函数收到键盘中断时应显示提示并重新抛出异常。
        """

        fake_run = Mock(side_effect=KeyboardInterrupt)
        monkeypatch.setattr(terminal.subprocess, "run", fake_run)

        with pytest.raises(KeyboardInterrupt):
            terminal.runCommand(arg)

        out = capsys.readouterr().out
        assert MSHead.Error in out
        assert "KeyboardInterrupt" in out
        fake_run.assert_called_once()

    def test_runCommand_max_retry_0(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """
        `runCommand` 函数在最大重试次数为零时不应重试。
        """

        fake_run = Mock(
            return_value=terminal.subprocess.CompletedProcess(
                args=["fcm", "get"], returncode=1, stdout="", stderr="error"
            )
        )
        monkeypatch.setattr(terminal.subprocess, "run", fake_run)

        ret = terminal.runCommand("fcm get", retry=0, max_retry=0)
        out = capsys.readouterr().out

        assert ret == 1
        assert MSHead.Error in out
        assert "fcm" in out
        assert "已达到最大重试次数" in out
        fake_run.assert_called_once()

    def test_runCommand_max_retry_1(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """
        `runCommand` 函数的最大重试次数为一时应最多运行两次。
        """

        fake_run = Mock(
            return_value=terminal.subprocess.CompletedProcess(
                args=["fcm", "get"],
                returncode=1,
                stdout="",
                stderr="unable to access",
            )
        )
        monkeypatch.setattr(terminal.subprocess, "run", fake_run)

        ret = terminal.runCommand("fcm get", retry=0, max_retry=1)
        out = capsys.readouterr().out

        assert ret == 1
        assert MSHead.Error in out
        assert "fcm" in out
        assert "已达到最大重试次数" in out
        assert fake_run.call_count == 2


class TestCalculateCharactersDisplayed:
    """
    对 `catfood.functions.terminal` 模块中的 `calculateCharactersDisplayed` 函数的测试。
    """

    @pytest.mark.parametrize(
        "content, expected_length",
        [
            ("abc", 3),  # 仅 ASCII
            ("一块钱还是神秘礼物？", 20),  # 中文字符
            ("♪", 1),  # 特殊字符
            ("a你b好", 6),  # 混合
            ("\x1b[31m红色\x1b[0m", 4),  # 带 ANSI 颜色
        ],
    )
    def test_calculateCharactersDisplayed_win(
        self, monkeypatch: pytest.MonkeyPatch, content: str, expected_length: int
    ) -> None:
        monkeypatch.setattr(sys, "platform", "win32")
        assert terminal.calculateCharactersDisplayed(content) == expected_length

    def test_calculateCharactersDisplayed_nonwin(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(sys, "platform", "linux")
        with pytest.raises(terminal.OperationNotSupported):
            terminal.calculateCharactersDisplayed("abc")
