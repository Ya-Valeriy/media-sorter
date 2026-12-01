"""
Регрессионные тесты валидации путей в GUI-лаунчере (launcher._start_sorting).

Исходный дефект: пути приводились к Path до проверки на пустоту, а
Path('') == Path('.'), поэтому проверка `if not str(dest_root)` не
срабатывала никогда. Пустое поле «Папка назначения» проходило валидацию
и создавало подпапку MS_helper в текущей рабочей директории.

Тесты не открывают окно Tk: создаётся «полупустой» экземпляр LauncherApp,
у которого подменены StringVar и messagebox.
"""

from __future__ import annotations

import types
from pathlib import Path

import pytest

launcher = pytest.importorskip(
    "launcher", reason="лаунчер требует tkinter и должен импортироваться"
)
from tkinter import messagebox  # noqa: E402  (импорт после importorskip)


@pytest.fixture
def gui(monkeypatch):
    """
    Готовит фабрику «окна» с подменёнными полями ввода.

    Заодно подменяет messagebox: модальных окон не открываем, а тексты
    showerror складываем в список, чтобы тесты могли их проверить.
    Именно здесь, а не в отдельной фикстуре — иначе вторая подмена
    перезаписала бы первую и сообщения терялись бы.
    """
    errors: list[str] = []

    monkeypatch.setattr(messagebox, 'showerror', lambda title, msg, **k: errors.append(str(msg)))
    monkeypatch.setattr(messagebox, 'showwarning', lambda *a, **k: None)
    monkeypatch.setattr(messagebox, 'showinfo', lambda *a, **k: None)

    def make(source: str, dest: str):
        errors.clear()
        window = launcher.LauncherApp.__new__(launcher.LauncherApp)
        window.config = {}
        window.source_var = types.SimpleNamespace(get=lambda: source)
        window.dest_var = types.SimpleNamespace(get=lambda: dest)
        return window

    yield make, errors


@pytest.fixture
def no_subprocess_start(monkeypatch):
    """Не даёт запустить реальный sort_media.py, если валидация пройдена."""
    started: list[object] = []

    def fake_resolve_script(window):
        started.append(window)
        return None  # _start_sorting выйдет сразу после валидации

    monkeypatch.setattr(
        launcher.LauncherApp, '_resolve_script_path', fake_resolve_script
    )
    return started


@pytest.fixture
def source_dir(tmp_path: Path) -> Path:
    """Непустая папка-источник."""
    src = tmp_path / 'src'
    src.mkdir()
    (src / 'IMG_20240513_142035.jpg').write_bytes(b'\xff\xd8\xff\xe0' + b'\x00' * 32)
    return src


def _message(errors: list[str]) -> str:
    assert errors, 'ожидалось сообщение об ошибке, но его не было'
    return errors[-1]


class TestEmptyDestination:
    """Пустое/некорректное значение поля «Папка назначения»."""

    @pytest.mark.parametrize('dest', ['', '   ', '\t', '\n'])
    def test_empty_dest_rejected(self, gui, no_subprocess_start, source_dir, dest):
        make, errors = gui
        make(str(source_dir), dest)._start_sorting()

        assert 'папку назначения' in _message(errors).lower()
        assert not no_subprocess_start, 'сортировка не должна запускаться'
        # Главное: в рабочей директории не появилась папка MS_helper
        assert not Path('MS_helper').exists()

    @pytest.mark.parametrize('dest', ['.', './', ' . ', ' . / '])
    def test_dot_dest_rejected(self, gui, no_subprocess_start, source_dir, dest):
        """
        '.' и '..' — это не «пусто», но результат попал бы в текущую
        или родительскую директорию, поэтому такие значения отклоняются.
        """
        make, errors = gui
        make(str(source_dir), dest)._start_sorting()

        msg = _message(errors).lower()
        assert 'папк' in msg
        assert not no_subprocess_start
        assert not Path('MS_helper').exists()


class TestSourceValidation:
    """Проверки папки-источника выполняются до любых действий."""

    def test_empty_source_rejected(self, gui, no_subprocess_start, tmp_path):
        make, errors = gui
        make('   ', str(tmp_path / 'out'))._start_sorting()

        assert 'медиафайл' in _message(errors).lower()
        assert not no_subprocess_start

    def test_missing_source_rejected(self, gui, no_subprocess_start, tmp_path):
        make, errors = gui
        make(str(tmp_path / 'nope'), str(tmp_path / 'out'))._start_sorting()

        assert 'не существует' in _message(errors).lower()
        assert not no_subprocess_start

    def test_empty_source_folder_rejected(
        self, gui, no_subprocess_start, tmp_path
    ):
        make, errors = gui
        empty = tmp_path / 'empty'
        empty.mkdir()
        make(str(empty), str(tmp_path / 'out'))._start_sorting()

        assert 'пуста' in _message(errors).lower()
        assert not no_subprocess_start

    def test_dest_equal_source_rejected(
        self, gui, no_subprocess_start, source_dir
    ):
        """Результат не должен попадать внутрь самого источника."""
        make, errors = gui
        make(str(source_dir), str(source_dir))._start_sorting()

        assert 'совпадает' in _message(errors).lower()
        assert not no_subprocess_start
        assert not (source_dir / 'MS_helper').exists()


class TestValidPaths:
    """Корректные пути проходят валидацию и создают подпапку MS_helper."""

    def test_valid_paths_create_ms_helper_subfolder(
        self, gui, no_subprocess_start, source_dir, tmp_path
    ):
        make, errors = gui
        dest = tmp_path / 'out'
        dest.mkdir()

        make(str(source_dir), str(dest))._start_sorting()

        assert not errors, f'неожиданные ошибки: {errors}'
        assert no_subprocess_start, 'валидация должна пройти до запуска скрипта'
        # Результаты складываются в подпапку MS_helper внутри назначения
        assert (dest / 'MS_helper').is_dir()

    def test_whitespace_around_valid_paths_is_stripped(
        self, gui, no_subprocess_start, source_dir, tmp_path
    ):
        make, errors = gui
        dest = tmp_path / 'out'
        dest.mkdir()

        make(f'  {source_dir}  ', f'  {dest}  ')._start_sorting()

        assert not errors, f'неожиданные ошибки: {errors}'
        assert (dest / 'MS_helper').is_dir()


class TestPathValidationOrder:
    """Валидация не должна создавать каталоги при некорректном вводе."""

    def test_no_dirs_created_on_invalid_input(self, gui, no_subprocess_start, tmp_path):
        make, errors = gui
        dest = tmp_path / 'should_not_be_created'

        make('', str(dest))._start_sorting()

        assert errors
        assert not dest.exists()
