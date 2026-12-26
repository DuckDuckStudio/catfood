"""提供一些与终端操作相关的函数"""

import re
import shlex
import subprocess
import sys
import time
from os import PathLike, fsdecode
from pathlib import Path

from colorama import Fore

from ..exceptions.operation import OperationNotSupported
from ..functions.print import MSHead


def runCommand(
    command: list[str] | str,
    retry: int = -1,
    max_retry: int = -1,
    cwd: str | bytes | PathLike[str] | PathLike[bytes] | None = None,
) -> int:
    """
    运行指定命令，并允许设置自动重试。

    拒绝重试 git 因非网络错误导致的失败。

    Args:
        command: 需要运行的命令。
        retry: 重试前的等待时间。-1 表示不重试；0 表示立即重试。
        max_retry:
            最大重试次数。-1 表示不限重试次数；0 表示不重试（等同于 `retry=-1`）。

            注意这是重试次数不是运行次数，运行次数要 +1。
        cwd: 命令的运行目录。

    Returns:
        int: 退出代码。

    Raises:
        ValueError: 传入的 cwd 无效（空字符串、不存在或不是目录）。
    """

    if cwd is not None:
        cwd = fsdecode(cwd)
        if not cwd:
            raise ValueError("指定的运行目录不能为空字符串")

        cwd = Path(cwd).resolve()
        if not cwd.exists():
            raise ValueError(f"指定的运行目录 {cwd} 不存在")
        if not cwd.is_dir():
            raise ValueError(f"指定的运行目录 {cwd} 不是目录")

    if isinstance(command, str):
        command = shlex.split(command)

    retry_count = 0

    while True:
        try:
            result = subprocess.run(
                command, capture_output=True, text=True, check=False, cwd=cwd
            )
            # 这两个输出可能为 None，见 #42 / #43
            if result.stdout:
                print(result.stdout.strip())
            if result.stderr:
                print(result.stderr.strip())

            if result.returncode == 0:
                return 0

            print(
                f"{MSHead.Error} 运行 {Fore.BLUE}{' '.join(command)}{Fore.RESET} 失败，{command[0]} 返回非零退出代码 {Fore.BLUE}{result.returncode}{Fore.RESET}"
            )

            if retry < 0:
                return result.returncode

            if (command[0] == "git") and (
                not any(
                    keyword in result.stderr.lower()
                    for keyword in (
                        "unable to access",
                        "could not resolve host",
                        "failed to connect",
                        "operation timed out",
                        "early eof",
                        "rpc failed",
                    )
                )
            ):
                print(
                    f"{MSHead.Warning} 这看起来像是 Git 遇到了网络之外的问题，拒绝重试"
                )
                return result.returncode

            if max_retry == retry_count:
                print(f"{MSHead.Error} 已达到最大重试次数")
                return result.returncode

            if retry > 0:
                try:
                    for i in reversed(range(1, retry + 1)):
                        print(f"\r{i}秒后重试...", end="")
                        time.sleep(1)
                finally:
                    print("\r", end="")

            retry_count += 1
            print(f"{MSHead.Information} 正在重试 ...")
        except FileNotFoundError:
            print(f"{MSHead.Error} 未找到 {command[0]}")
            return 1
        except KeyboardInterrupt:
            print(
                f"{MSHead.Error} 终止运行命令 {Fore.BLUE}{' '.join(command)}{Fore.RESET}，因为收到了 Ctrl + C (KeyboardInterrupt)"
            )
            raise


def calculateCharactersDisplayed(content: str) -> int:
    """
    计算内容在 Windows 终端上显示占多少字符的位置。

    方法请参阅我的文章: https://duckduckstudio.github.io/Articles/#/信息速查/Python/输出/计算输出的内容在Windows终端上的显示占多少字符

    :param content: 指定的内容
    :type content: str
    :return: 显示所占的字数
    :rtype: int
    """

    if sys.platform != "win32":
        raise OperationNotSupported(
            "calculateCharactersDisplayed 仅在 Windows 终端中可用"
        )

    # 移除颜色转义
    content = re.sub(r"\x1b\[[0-9;]*m", "", content)

    total = 0
    for char in content:
        total += 1
        if not ((ord(char) < 128) or (char in ["♪"])):
            total += 1

    return total
