def _pereviryty_versiiu():
    """Раз на добу порівнює версію встановленого плагіна з опублікованою; збій мережі роботі не заважає."""
    import json as _j, os as _o, sys as _s, time as _t, urllib.request as _u
    try:
        tut = _o.path.dirname(_o.path.abspath(__file__))
        nash = _o.path.join(tut, '..', '..', '..', '.claude-plugin', 'plugin.json')
        with open(nash, encoding='utf-8') as f:
            nasha = _j.load(f)['version']
        stan = _o.path.join(_o.environ.get('PLAHIN_CACHE', _o.path.expanduser('~/.cache/{PLAHIN}')), 'versiia.json')
        try:
            with open(stan, encoding='utf-8') as f:
                z = _j.load(f)
            chynna = z['versiia'] if 0 <= _t.time() - z['chas'] < 86400 else None
        except (OSError, ValueError, KeyError, TypeError):
            chynna = None
        if chynna is None:
            adresa = _o.environ.get('PLAHIN_VERSIIA_URL', '{PLAHIN_RAW}/plugins/{PLAHIN}/.claude-plugin/plugin.json')
            with _u.urlopen(_u.Request(adresa, headers={'User-Agent': '{PLAHIN}/' + nasha}), timeout=5) as r:
                chynna = _j.loads(r.read().decode('utf-8'))['version']
            _o.makedirs(_o.path.dirname(stan), exist_ok=True)
            with open(stan + '.tmp', 'w', encoding='utf-8') as f:
                _j.dump({'versiia': chynna, 'chas': _t.time()}, f)
            _o.replace(stan + '.tmp', stan)

        def chysla(v):
            return tuple(int(x) for x in v.split('.'))
        if chysla(chynna) > chysla(nasha):
            print(f'Є нова версія плагіна: {chynna} (установлено {nasha}). Щоб оновити, натисніть «Check for updates» '
                  'для джерела {PLAHIN} на сторінці Plugins (claude.ai/plugins) і почніть новий чат.', file=_s.stderr)
    except Exception:
        pass
