"""
将传入的字符统一为某种 GitHub 上的格式。
"""

def IssueNumber(content: str | int | None) -> str | None:
    """
    从给定的字符串中获取 Issue 或 PR 的编号。

    :param content: 给定的输入内容
    :type content: str | int | None
    :return: 返回字符串的编号，获取失败返回 None
    :rtype: str | None
    """

    if not content:
        return None
    elif isinstance(content, int) and (content > 0):
        return str(content)
    elif isinstance(content, str):
        content = content.strip().lstrip("#").lstrip("0")
        if (not content):
            return None
        elif content.isdigit():
            # 这里理应是已经去除前导零的正整数
            # 因为 000 啥的会直接被 lstrip 掉
            return content
        elif content.startswith("https://"):
            try:
                from urllib.parse import urlparse
            except ImportError:
                return None

            parsed_url = urlparse(content)
            if not (
                parsed_url.hostname
                and (
                    (parsed_url.hostname == "github.com")
                    or parsed_url.hostname.endswith(".github.com")
                )
            ):
                return None

            for seg in reversed(parsed_url.path.split('/')):
                try:
                    if (seg_num := int(seg)) > 0:
                        return str(seg_num)
                except ValueError:
                    continue

    return None

def ResolvesIssue(content: str | int | None, keyword: str = "Resolves") -> str | None:
    """
    将给定的字符串格式化为 GitHub PR 的 Resolves Issue 格式

    GitHub Docs: https://docs.github.com/zh/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue#linking-a-pull-request-to-an-issue-using-a-keyword

    :param content: 给定的输入内容
    :type content: str | int | None
    :param keyword: 链接议题时使用的关键词
    :type keyword: str
    :return: 格式化成功返回字符串结果，失败返回 None
    :rtype: str | None
    """

    num: str | None = IssueNumber(content)

    if num:
        return f"- {keyword} #{num}"
    else:
        return None
