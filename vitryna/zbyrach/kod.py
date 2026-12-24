"""Очищення вихідного коду скриптів: коментарі, внутрішні описи функцій, історія версій. Логіка не змінюється.

Автор: В'ячеслав Плескач. 24.12.2026.
"""
import ast
import io
import re
import tokenize


def _opysy(derevo):
    """Описи (docstring) функцій і класів, без опису модуля: [(вузол, чи єдиний у тілі)]."""
    for v in ast.walk(derevo):
        if isinstance(v, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            p = v.body[0]
            if isinstance(p, ast.Expr) and isinstance(p.value, ast.Constant) and isinstance(p.value.value, str):
                yield p, len(v.body) == 1


def bez_komentariv(kod):
    """Код без коментарів і описів функцій. Рядок #! лишається. Рядкові значення не змінюються."""
    riadky = kod.split('\n')
    vyrizy = []                                              # (рядок, від, рядок_до, до, заміна); позиції — у знаках
    for t in tokenize.generate_tokens(io.StringIO(kod).readline):
        if t.type == tokenize.COMMENT and not (t.start == (1, 0) and t.string.startswith('#!')):
            vyrizy.append((t.start[0], t.start[1], t.end[0], t.end[1], ''))

    def znak(nomer, bait):                                   # ast рахує колонки в байтах UTF-8
        return len(riadky[nomer - 1].encode('utf-8')[:bait].decode('utf-8'))
    for p, yedynyi in _opysy(ast.parse(kod)):
        vyrizy.append((p.lineno, znak(p.lineno, p.col_offset), p.end_lineno, znak(p.end_lineno, p.end_col_offset),
                       'pass' if yedynyi else ''))
    for l1, c1, l2, c2, zamina in sorted(vyrizy, reverse=True):
        pislia = riadky[l2 - 1][c2:]
        if not zamina and pislia.lstrip().startswith(';'):   # «"""опис"""; код» — прибрати й крапку з комою
            pislia = pislia.lstrip()[1:].lstrip()
        novyi = riadky[l1 - 1][:c1] + zamina + pislia
        if l1 == l2 and not zamina:
            novyi = novyi.rstrip() if not pislia.strip() else novyi
        riadky[l1 - 1:l2] = [novyi if novyi.strip() else None]
    return _stysnuty([r for r in riadky if r is not None])


def _stysnuty(riadky):
    """Понад два порожні рядки поспіль — два (поза рядковими значеннями перевіряє toi_samyi_kod)."""
    return '\n'.join(riadky)


def _bez_opysiv(kod):
    d = ast.parse(kod)
    for v in ast.walk(d):
        if isinstance(v, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and v.body:
            p = v.body[0]
            if isinstance(p, ast.Expr) and isinstance(p.value, ast.Constant) and isinstance(p.value.value, str):
                v.body = v.body[1:] or [ast.Pass()]
    return ast.dump(d)


def toi_samyi_kod(a, b):
    """Чи однакова програма без описів і коментарів (порівняння синтаксичних дерев)."""
    return _bez_opysiv(a) == _bez_opysiv(b)


def opys_modulia(kod, novyi):
    """Замінює опис модуля (показується в --help) на novyi."""
    p = ast.parse(kod).body[0]
    if not (isinstance(p, ast.Expr) and isinstance(p.value, ast.Constant) and isinstance(p.value.value, str)):
        raise ValueError('у скрипта немає опису модуля')
    if '"""' in novyi:
        raise ValueError('опис модуля містить потрійні лапки')
    r = kod.split('\n')
    r[p.lineno - 1:p.end_lineno] = ('"""' + novyi.replace('\\', '\\\\') + '"""').split('\n')
    return '\n'.join(r)


def opys(kod):
    return ast.get_docstring(ast.parse(kod), clean=False) or ''


def skorotyty_opys_edrsr(d):
    """Назва → автор → «Команди» і далі; історію версій прибрано."""
    i = d.index('\nКоманди:')
    return d.split('\n', 1)[0] + "\n\nАвтор: В'ячеслав Плескач.\n" + d[i:]


def skorotyty_opys_hudoc(d):
    """Усе до першого запису історії «0.7.0 (дата) — …»."""
    m = re.search(r'^\d+\.\d+\.\d+ \(\d\d\.\d\d\.\d{4}\)', d, re.M)
    if not m:
        raise ValueError('в описі hudoc.py не знайдено початку історії версій')
    return d[:m.start()].rstrip() + '\n'
