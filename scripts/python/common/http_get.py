import sys
from threading import local
from urllib.parse import urlencode

import requests as rq
from urllib3.exceptions import ReadTimeoutError

try:
    THREAD_LOCAL
except NameError:
    THREAD_LOCAL = local()


def get_session() -> rq.Session:
    if not hasattr(THREAD_LOCAL, "session"):
        THREAD_LOCAL.session = rq.Session()
    return THREAD_LOCAL.session


def http_get(url: str, params: dict, **kwargs) -> tuple[int, bytes | str]:
    session = get_session()
    try:
        rt = session.get(url, params=params, timeout=120, **kwargs)
        if rt.ok:
            return 0, rt.content
        # fmt: off
        print(
            "\33[31;1m"
            f"服务器请求失败：{rt.status_code}, {rt.reason}\n"
            f"{url}?{urlencode(params)}\n"
            "\33[0m\n",
            file=sys.stderr,
        )
        # fmt: on
        return rt.status_code, rt.reason
    except (
        rq.ReadTimeout,
        rq.ConnectTimeout,
        rq.ConnectionError,
        ReadTimeoutError,
        ConnectionError,
        ConnectionRefusedError,
        ConnectionResetError,
    ) as e:
        # fmt: off
        print(
            "\33[31;1m"
            f"服务器请求异常：{e}\n"
            f"{url}?{urlencode(params)}\n"
            "\33[0m",
            file=sys.stderr,
        )
        # fmt: on
        return -1, repr(e)
    except Exception as e:
        # fmt: off
        print(
            "\33[31;1m"
            f"服务器请求未知异常：{e}\n"
            f"{url}?{urlencode(params)}\n"
            "\33[0m",
            file=sys.stderr,
        )
        # fmt: on
        return -2, repr(e)
