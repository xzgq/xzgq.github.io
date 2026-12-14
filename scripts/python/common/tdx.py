import io
import pickle
from concurrent.futures import (
    ThreadPoolExecutor,
    as_completed,
)
from datetime import datetime
from glob import glob
from pathlib import Path
from struct import unpack
from time import sleep
from typing import Callable, Any

import polars as pl
import psutil

from tom_utils import (
    check_memory_and_wait,
    batch_list,
    cache_run,
    idt2dts,
    BSE_CODE_MAP,
)


def tdx_get_date(tdx_date: int) -> datetime:
    return datetime.from

def tdx_get_datetime_core(tdx_date: int, tdx_time: int) -> tuple[int, int, int, int, int]:
    year = (tdx_date // 2048) + 2004
    month = tdx_date % 2048
    day = month % 100
    month //= 100
    hour = tdx_time // 60
    minute = tdx_time % 60
    return year, month, day, hour, minute

def tdx_get_datetime(tdx_date: int, tdx_time: int) -> datetime:
    return datetime(*tdx_get_datetime_core(tdx_date, tdx_time))

def tdx_get_dts(tdx_date: int, tdx_time: int) -> str:
    year, month, day, hour, minute = tdx_get_datetime_core(tdx_date, tdx_time)
    return f"{year:04d}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}:00"

def tdx_get_date(tdx_date: int) -> datetime:
    year = tdx_date // 10000
    tmp = tdx_date % 10000
    month = tmp // 100
    day = tmp % 100
    return datetime(year, month, day)


def tdx_get_float_prices(prices: tuple[Any, Any, Any, Any], task) -> tuple[tuple[Any, Any, Any, Any], str]:
    if {"SH", "B", "EQUITY"} & set(task) == {"SH", "B", "EQUITY"}:
        prices = (round(x, 3) for x in prices)
        prices_str = ",".join([f"{x:.3f}" for x in prices])
    elif {"EQUITY", "INDEX", "STATS"} & set(task):
        prices = (round(x, 2) for x in prices)
        prices_str = ",".join([f"{x:.2f}" for x in prices])
    elif {"BOND", "ETF", "LOF", "REIT", "RRP"} & set(task):
        prices = (round(x, 3) for x in prices)
        prices_str = ",".join([f"{x:.3f}" for x in prices])
    else:
        prices = (None, None, None, None)
        prices_str = ""
        print(f"\33[31;1m{task}\33[0m")
    return prices, prices_str


def tdx_get_int_prices(prices, task):
    if {"SH", "B", "EQUITY"} & set(task) == {"SH", "B", "EQUITY"}:
        prices = (x / 1000 for x in prices)
        prices_str = ",".join([f"{x:.3f}" for x in prices])
    elif {"INDEX", "STATS", "EQUITY"} & set(task):
        prices = (x / 100 for x in prices)
        prices_str = ",".join([f"{x:.2f}" for x in prices])
    elif {"BOND", "ETF", "LOF", "REIT", "RRP"} & set(task):
        prices = (x / 1000 for x in prices)
        prices_str = ",".join([f"{x:.3f}" for x in prices])
    else:
        print(f"\33[31;1m{task}\33[0m")
    return prices, prices_str


def tdx_get_amount(amount, task=None):
    return round(amount, 2)


def tdx_get_volume(volume, task=None):
    return volume

def tdx_bjshsz_cat_ex(cat, term):
    match cat:
        case "bj43":
            cat_ex = ("BJ", "NEEQ", "V1", "EQUITY")
        case "bj83":
            cat_ex = ("BJ", "NEEQ", "V2", "EQUITY")
        case "bj87":
            cat_ex = ("BJ", "NEEQ", "V3", "EQUITY")
        case "bj89":
            cat_ex = ("BJ", "NEEQ", "INDEX")
        case "bj92":
            cat_ex = ("BJ", "NEEQ", "V3", "EQUITY")
        case "sz00":
            cat_ex = ("SZ", "A", "EQUITY")
        case "sz12":
            cat_ex = ("SZ", "BOND")
        case "sz13":
            cat_ex = ("SZ", "RRP")
        case "sz15":
            cat_ex = ("SZ", "ETF")
        case "sz16":
            cat_ex = ("SZ", "LOF")
        case "sz18":
            cat_ex = ("SZ", "REIT")
        case "sz20":
            cat_ex = ("SZ", "B", "EQUITY")
        case "sz30":
            cat_ex = ("SZ", "GEM", "EQUITY")
        case "sz39":
            cat_ex = ("SZ", "INDEX")
        case "sh00":
            cat_ex = ("SH", "INDEX")
        case "sh11":
            cat_ex = ("SH", "BOND")
        case "sh13":
            cat_ex = ("SH", "BOND")
        case "sh20":
            cat_ex = ("SH", "RRP")
        case "sh50":
            cat_ex = ("SH", "LOF")
        case "sh51":
            cat_ex = ("SH", "ETF")
        case "sh52":
            cat_ex = ("SH", "ETF")
        case "sh53":
            cat_ex = ("SH", "ETF")
        case "sh56":
            cat_ex = ("SH", "ETF")
        case "sh58":
            cat_ex = ("SH", "ETF")
        case "sh60":
            cat_ex = ("SH", "A", "EQUITY")
        case "sh68":
            cat_ex = ("SH", "STAR", "EQUITY")
        case "sh88":
            cat_ex = ("SH", "A", "STATS")
        case "sh90":
            cat_ex = ("SH", "B", "EQUITY")
        case "sh99":
            cat_ex = ("SH", "INDEX")
        case _:
            print(f"\33[31;1m{cat}\33[0m")
    if term in ["1M", "5M"]:
        fmt = "HHfffffII"
    else:
        fmt = "IfffffII"

    return (*cat_ex, term), fmt


def tdx_size_ok(fp):
    fp.seek(0, io.SEEK_END)
    size = fp.tell()
    if size == 0:
        return False
    if size % 32 == 0:
        return True
    return None


def tdx_decode_dt(fp, fmt):
    buf = fp.read(32)
    # print(buf)
    if buf is None or buf in [b""]:
        return None
    if fmt[0] == "H":
        values = unpack(fmt, buf)
        dt = tdx_get_datetime(values[0], values[1])
    else:
        values = unpack(fmt, buf)
        dt = tdx_get_date(values[0])
    return dt


def tdx_skip_to_dt(fp, fmt, dt_to):
    dt = tdx_decode_dt(fp, fmt)
    if fmt[:2] == "HH":
        dt_to = dt_to.replace(hour=15, minute=0, second=0, microsecond=0)
    else:
        dt_to = dt_to.replace(hour=0, minute=0, second=0, microsecond=0)
    while dt:
        # print(dt)
        if dt == dt_to:
            fp.seek(-32, io.SEEK_CUR)
            return True
        dt = tdx_decode_dt(fp, fmt)
    return False


def tdx_decode_line_core(line, task, fmt):
    values = unpack(fmt, line)
    if fmt[0] == "H":
        dt = tdx_get_datetime(values[0], values[1])
        fmt = fmt[2:]
        values = values[2:]
    else:
        dt = tdx_get_date(values[0])
        fmt = fmt[1:]
        values = values[1:]
    if fmt[:4] == "ffff":
        prices, prices_str = tdx_get_float_prices(values[:4], task)
    else:
        prices, prices_str = tdx_get_int_prices(values[:4], task)

    amount = tdx_get_amount(values[4])
    volume = tdx_get_volume(values[5])
    reserved = values[6]
    return dt, prices, prices_str, amount, volume, reserved


def tdx_decode_line(fp, code, mkt, task, fmt, mode="csv"):
    line = fp.read(32)
    if line is None or line == b"":
        return None
    values = tdx_decode_line_core(line, task, fmt)
    dt, prices, prices_str, amount, volume, reserved = values
    dt = dt.strftime("%Y-%m-%d %H:%M")
    match mode:
        case "csv":
            ret = (
                f"'{dt}','{code}','{mkt}',"
                f"{prices_str},"
                f"{amount},{volume},"
                f"{reserved}"
            )
        case "sql":
            ret = (
                "\t("
                f"'{dt}','{code}','{mkt}',"
                f"{prices_str},"
                f"{amount},{volume},"
                f"{reserved}"
                ")"
            )
        case _:
            ret = "UNSUPPORTED"
    return ret


def try_tdx_decode(path: Path, task, fmt, done=None, mode="csv"):
    name = path.name
    cat = name[:4]
    suffix = path.suffix
    cat_ex = f"{cat}{suffix}"
    if done:
        if cat_ex in done:
            return
        done[cat_ex] = name
    code = name[2:8]
    mkt = name[:2].upper()
    with open(path, "rb") as fp:
        rt = tdx_size_ok(fp)
        if rt is False:
            return f"{name} EMPTY"
        if rt is None:
            return f"{name} WRONG SIZE"
        fp.seek(0, io.SEEK_SET)
        rt = tdx_skip_to_dt(fp, fmt, datetime(2025, 2, 6))
        if rt is False:
            return f"{name} NOT FOUND TIMESTAMP"
        ret = tdx_decode_line(fp, task, fmt, mode=mode)
        fp.close()
    return ret

VER_TYPE = str
CODE_TYPE = str
QUOTE_TYPE = str
VER_QUOTE_TYPE = list[tuple[VER_TYPE, QUOTE_TYPE]]
VER_QUOTES_TYPE = dict[str, VER_QUOTE_TYPE]
VER_FILE_TYPE = tuple[VER_TYPE, Path]
VER_FILES_TYPE = list[VER_FILE_TYPE]
VER_DIRS_TYPE = dict[VER_TYPE, Path]

def glob_lc1_rpaths(tdx_dirs: VER_DIRS_TYPE) -> dict[CODE_TYPE, VER_FILES_TYPE]:
    ret = {}
    for version, tdx_dir in tdx_dirs.items():
        for cat in ["bj", "sh", "sz"]:
            for x in glob(f"{cat}/minline/{cat}??????.lc1", root_dir=tdx_dir, recursive=True):
                code = x[-12:-4]
                if cat == "bj":
                    if code[2:] in BSE_CODE_MAP:
                        code = "bj" + BSE_CODE_MAP[code[2:]]
                ver_file = (version, tdx_dir / x)
                if code not in ret:
                    ret[code] = [ver_file]
                    continue
                ret[code].append(ver_file)
    return ret

def get_check_tasks_core(tdx_dirs: VER_DIRS_TYPE) -> dict[CODE_TYPE, VER_FILES_TYPE]:
    return glob_lc1_rpaths(tdx_dirs)

def prepare_tasks(tdx_dirs: VER_DIRS_TYPE, task_mode: int) -> dict[CODE_TYPE, VER_FILES_TYPE]:
    if task_mode not in [0, 1]:
        return {}
    curdir = Path(__file__).parent
    check_tasks_cache_file = curdir / "rpaths_cache.pkl"
    check_tasks = cache_run(check_tasks_cache_file, get_check_tasks_core, tdx_dirs)
    if task_mode == 0:
        return check_tasks
    merge_tasks_cache_file = curdir / "merge_tasks_cache.pkl"
    return check_tasks

# # def check_all_datetimes_core(tdx_dir: Path) -> dict[str, list[Path]]:
# #     pass
#
# def check_all_datetimes(tdx_dirs: list[Path]) -> None:
#     check_tasks = prepare_tasks(tdx_dirs, 0)

def tdx_line2str(line: bytes, price_precision: int) -> tuple[str, str] | None:
    v = unpack("HHfffffII", line)
    dts = tdx_get_dts(v[0], v[1])
    if v[8] != 0:
        return None
    prices_str = ",".join([f"{round(x, price_precision):.15g}" for x in v[2:6] ])
    av_str = ",".join([f"{round(x, 2):.15g}" for x in v[6:8]])
    return dts, f"{dts},{prices_str},{av_str}"


def tdx_decode_file(tdx_ver_file: VER_FILE_TYPE, price_precision: int, quotes: VER_QUOTES_TYPE) -> bool:
    version, tdx_file = tdx_ver_file
    with open(tdx_file, "rb") as fp:
        line = fp.read(32)
        if line is None or line == b"":
            return False
        while True:
            line = fp.read(32)
            if line is None or line == b"":
                break
            rt = tdx_line2str(line, price_precision)
            if rt is None:
                return False
            dts, quote = rt
            ver_quote = (version, quote)
            if dts not in quotes:
                quotes[dts] = [ver_quote]
                continue
            found = False
            for v, q in quotes[dts]:
                if q == quote:
                    found = True
                    break
            if found:
                continue
            quotes[dts].append(ver_quote)
            # [print(x) for x in quotes[dts]]
    return True

def merge_tdx2pqt_core(tdx_code: CODE_TYPE, tdx_ver_files: VER_FILES_TYPE, price_precision: int, pqt_dir: Path) -> bool:
    try:
        ver_quotes = {}
        for tdx_ver_file in tdx_ver_files:
            tdx_decode_file(tdx_ver_file, price_precision, ver_quotes)
        values = sorted([
            f"{y[1]},{y[0]}"
            for x in ver_quotes.values()
            for y in x
        ])
        # [print(x) for x in values]
        # return True
        df = pl.DataFrame({"values": values})
        df = df.with_columns(
            pl.col("values").str.split(",").list.to_struct(fields=[
                "datetime","open","high","low","close","amount","volume","version"
            ])
        ).unnest("values")
        # print(df)
        pqt_file = pqt_dir / f"{tdx_code}.pqt"
        df.write_parquet(pqt_file, compression="zstd", compression_level=22)
        print(f"{tdx_code}.pqt written")
        return True
    except Exception as e:
        return False


def get_price_precision(tdx_code: CODE_TYPE) -> int | None:
    tdx_cat = tdx_code[:4]
    for price_precision, categories in {
        2: [
            "sz00",  # 深证主板
            "sz30",  # 深证创业板
            "sh60",  # 上证主板
            "sh68",  # 上证科创板
            "bj43",  # 三板专精特新
            "bj83",  # 三板成分股
            "bj87",  # 三板
            "bj89",  # 北证指数
            "bj92",  # 北证
            "sz20",  # B股
            "sz39",  # 指数
            "sh88",  # 概念板块
            "sh99",  # 指数
        ],
        3: [
            "sz12",  # 可转债
            "sz13",  # 债
            "sz15",  # ETF
            "sz16",  # LOF
            "sz18",  # REIT
            "sh00",  # 上证指数
            "sh11",  # 可转债
            "sh13",  # 可交换债
            "sh20",  # 通用回购
            "sh50",  # 公募REIT
            "sh51",  # 贵金属ETF基金
            "sh52",  # 跨境ETF基金
            "sh53",  # ETF基金
            "sh55",  # 债券
            "sh56",  # ETF基金
            "sh58",  # ETF基金
            "sh90",  # B股
        ],
        4: [
            # "sh56", # 债券
        ],
    }.items():
        if tdx_cat not in categories:
            continue
        return price_precision
    return None


def merge_all_tdx2pqt(tdx_dirs: VER_DIRS_TYPE, pqt_dir: Path):
    check_tasks = prepare_tasks(tdx_dirs, 0)
    # for tdx_code, tdx_ver_files in check_tasks.items():
    #     if tdx_code[:2] == "bj":
    #         print(tdx_code, tdx_ver_files)
    # return
    n_threads = 28
    with ThreadPoolExecutor(max_workers=n_threads) as executor:
        futures_map = {}
        # cats = set()
        for tdx_code, tdx_ver_files in check_tasks.items():
            price_precision = get_price_precision(tdx_code)
            assert price_precision
            check_memory_and_wait(60 * 2**30)
            future = executor.submit(merge_tdx2pqt_core, tdx_code, tdx_ver_files, price_precision, pqt_dir)
            futures_map[future] = tdx_code
        count = 0
        results = []
        for future in as_completed(futures_map):
            try:
                results.append(future.result())
                count += 1
            except Exception as e:
                print(f"任务失败: {e}")
        print(f"成功完成{count}个任务")


def get_pkl2pqt_tasks(pkl_dir: Path) -> dict[CODE_TYPE, Path]:
    ret = {}
    rpaths = glob("*/*.pkl", root_dir=pkl_dir, recursive=True)
    for rpath in rpaths:
        tdx_code = rpath[-12:-4]
        tdx_pkl_file = pkl_dir / rpath
        ret[tdx_code] = tdx_pkl_file
        print(tdx_code)
        print(tdx_pkl_file)
    return ret

def val2str(dts: str, v: list[int, int, int, int, float, int, int], price_precision: int) -> str:
    prices_str = ",".join([
        f"{round(x/10**price_precision, price_precision):.15g}"
        for x in v[:4]
    ])
    amount_str = f"{round(v[5], 2):.15g}"
    volume_str = f"{v[6]}"
    return f"{dts},{prices_str},{amount_str},{volume_str}"

def add_dts_ver_quote_in_quotes(quotes: VER_QUOTES_TYPE, dts: str, quote: str, version: str) -> bool:
    ver_quote = (version, quote)
    if dts not in quotes:
        quotes[dts] = [ver_quote]
        return True
    for v, q in quotes[dts]:
        if q == quote:
            return True
    quotes[dts].append(ver_quote)
    return True

def add_pqt2vq(pqt_file: Path, vq: VER_QUOTES_TYPE) -> bool:
    if not pqt_file.exists():
        return False
    df = pl.read_parquet(pqt_file)
    for x in df.rows():
        dts = x[0]
        quote = ",".join(x[:7])
        ver = x[7]
        add_dts_ver_quote_in_quotes(vq, dts, quote, ver)
    return True

def add_pkl2vq(pkl_file: Path, price_precision: int, vq: VER_QUOTES_TYPE) -> bool:
    if not pkl_file.exists():
        return False
    with open(pkl_file, "rb") as fp:
        rt = pickle.load(fp)
        for iday, sub in rt.items():
            for itm, val in sub.items():
                dts = idt2dts(iday, itm)
                if isinstance(val[0], int):
                    quote = val2str(dts, val, price_precision)
                    add_dts_ver_quote_in_quotes(vq, dts, quote, "v4")
                    continue
                assert isinstance(val, dict)
                for idx, subval in val.items():
                    quote = val2str(dts, subval, price_precision)
                    add_dts_ver_quote_in_quotes(vq, dts, quote, f"v{4+idx}")
    return True

def dmp_vq2pqt(pqt_file: Path, vq: VER_QUOTES_TYPE) -> bool:
    lines = sorted(
        [
            f"{y[1]},{y[0]}"
            for x in vq.values()
            for y in x
        ]
    )
    df = pl.DataFrame({"values": values})
    df = df.with_columns(
        pl.col("values").str.split(",").list.to_struct(
            fields=[
                "datetime", "open", "high", "low", "close", "amount", "volume",
                "version"
            ]
        )
    ).unnest("values")
    return

def merge_pkl2pqt_core(tdx_code: CODE_TYPE, tdx_pkl_file: Path, price_precision: int, pqt_dir: Path) -> bool:
    vq: VER_QUOTES_TYPE = {}
    pqt_file = pqt_dir / f"{tdx_code}.pqt"
    add_pqt2vq(pqt_file, vq)
    add_pkl2vq(tdx_pkl_file, price_precision, vq)
    return True

def merge_pkl2pqt(pkl_dir: Path, pqt_dir: Path):
    curdir = Path(__file__).parent
    pkl2pqt_tasks_cache_file = curdir / "tdx_pkl_rpaths_cache.pkl"
    pkl2pqt_tasks = cache_run(pkl2pqt_tasks_cache_file, get_pkl2pqt_tasks, pkl_dir)
    n_threads = 28
    with ThreadPoolExecutor(max_workers=1) as executor:
        futures_map = {}
        for tdx_code, tdx_pkl_file in pkl2pqt_tasks.items():
            if tdx_code not in ["sh501001"]:
                continue
            price_precision = get_price_precision(tdx_code)
            assert price_precision
            check_memory_and_wait(60 * 2**30)
            future = executor.submit(merge_pkl2pqt_core, tdx_code, tdx_pkl_file, price_precision, pqt_dir)
            futures_map[future] = tdx_code
            # break
        count = 0
        results = []
        for future in as_completed(futures_map):
            try:
                results.append(future.result())
                count += 1
            except Exception as e:
                print(f"任务失败: {e}")
        print(f"成功完成{count}个任务")



if __name__ == "__main__":
    # merge_all_tdx2pqt({
    #     "v0": Path(r"c:\zd_gjzq\vipdoc"),
    #     "v1": Path(r"s:\国金证券TDX交易端\vipdoc"),
    #     "v2": Path(r"s:\国金证券TDX交易端1\vipdoc"),
    #     "v3": Path(r"s:\通达信金融交易终端\vipdoc"),
    # }, Path(r"s:\通达信量化数据\minline"))
    merge_pkl2pqt(
        Path(r"s:\通达信数据\K线数据\1分钟线"),
        Path(r"s:\通达信量化数据\minline")
    )


