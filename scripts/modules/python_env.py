"""
Python 库装在哪、用哪个 Python 跑（只用 Python 自带的库，缺库时也能导入）
- 平时：库直接装进跑脚本的那个 Python
- 系统不让往自带的 Python 里装库时（PEP 668：Debian、Ubuntu、Fedora 等 Linux 和 Homebrew 的 Python 目录里有 EXTERNALLY-MANAGED 标记，
  pip install 直接报错，换镜像也没用）：在 SKILL 目录建虚拟环境 .venv，库装在里面
- 主程序、开工检查一启动先调 switch_to_venv：当前 Python 缺库、.venv 又在，就换成 .venv 的 Python 重跑同一条命令，
  所以运行命令不用变；当前 Python 库齐的不换
"""

import importlib.util
import os
import re
import subprocess
import sys
import sysconfig
from pathlib import Path
from typing import List

from config import SKILL_DIR

REQUIREMENTS_FILE = SKILL_DIR / 'requirements.txt'
IMPORT_NAMES = {'beautifulsoup4': 'bs4', 'python-dotenv': 'dotenv'}  # pip 包名和 import 名不一样的
VENV_DIR = SKILL_DIR / '.venv'
VENV_PYTHON = VENV_DIR / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def required_packages() -> List[str]:
    """requirements.txt 里的 pip 包名"""
    names = []
    for line in REQUIREMENTS_FILE.read_text(encoding='utf-8').splitlines():
        name = re.split(r'[<>=!~\[;\s]', line.split('#')[0].strip())[0]
        if name:
            names.append(name)
    return names


def missing_packages(packages: List[str]) -> List[str]:
    """这个 Python 里还没装的包"""
    return [name for name in packages if importlib.util.find_spec(IMPORT_NAMES.get(name, name)) is None]


def in_skill_venv() -> bool:
    """现在是不是用 .venv 的 Python 在跑"""
    return Path(sys.prefix).resolve() == VENV_DIR.resolve()


def needs_venv() -> bool:
    """库要不要装进 .venv：已经在 .venv 里，或系统不让往这个 Python 里装库（用户自己的虚拟环境不受这个限制）"""
    if in_skill_venv():
        return True
    in_other_venv = sys.prefix != sys.base_prefix
    return not in_other_venv and (Path(sysconfig.get_path('stdlib')) / 'EXTERNALLY-MANAGED').exists()


def base_python() -> str:
    """建 .venv 用的 Python：在 .venv 里跑时用建它的那个，不用它自己"""
    return getattr(sys, '_base_executable', None) or sys.executable


def switch_to_venv():
    """当前 Python 缺库、.venv 又在：换成 .venv 的 Python 重跑同一条命令（管道输入照常传过去）；否则什么都不做"""
    if in_skill_venv() or not VENV_PYTHON.exists() or not missing_packages(required_packages()):
        return
    command = [str(VENV_PYTHON), *sys.argv]
    if os.name == 'nt':  # Windows 的 execv 不等新程序跑完就返回，改用子进程
        sys.exit(subprocess.call(command))
    os.execv(command[0], command)
