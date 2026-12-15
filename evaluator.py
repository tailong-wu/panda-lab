"""Operator-only settings. No HTTP route, command-line value, file or browser storage."""
import asyncio
import contextlib
import getpass
import sys
import warnings

from toss import MIN_GRAMS, MAX_GRAMS


def validate(text):
    if text.isascii() and text.isdigit() and len(text) <= 3:
        value = int(text)
        if MIN_GRAMS <= value <= MAX_GRAMS:
            return value
    raise ValueError('invalid test setting')


def prompt():
    if not sys.stdin.isatty():
        raise SystemExit('盲测需要交互终端。')
    with warnings.catch_warnings():
        warnings.simplefilter('error', getpass.GetPassWarning)
        while True:
            text = getpass.getpass(f'测试者设置球质量（{MIN_GRAMS}–{MAX_GRAMS} 克整数，输入隐藏）> ')
            try:
                return validate(text)
            except ValueError:
                print('超出范围或格式错误，请重新输入。')


@contextlib.contextmanager
def live_settings(new_round):
    if sys.platform == 'win32':
        print('更换球质量请重启盲测。')
        yield
        return
    import termios
    loop = asyncio.get_running_loop()
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    hidden = termios.tcgetattr(fd)
    hidden[3] &= ~(termios.ECHO | termios.ECHONL)

    def read():
        text = sys.stdin.readline()
        if not text:
            loop.remove_reader(fd)
            return
        try:
            value = validate(text.strip())
        except ValueError:
            print('设置无效，保留原来的球。')
            return
        new_round(value)
        print('已换球，投球次数归零。')

    print('盲测已启动。可在此终端输入新质量并回车开始新一轮，输入隐藏。Ctrl+C 结束。')
    try:
        termios.tcsetattr(fd, termios.TCSAFLUSH, hidden)
        loop.add_reader(fd, read)
        yield
    finally:
        loop.remove_reader(fd)
        termios.tcsetattr(fd, termios.TCSANOW, old)
