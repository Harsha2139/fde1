"""All analytics computed with Pandas/NumPy from the loaded dataset."""
import numpy as np
import pandas as pd


def vc(s, n=None):
    v = s.dropna().astype(str)
    v = v[v != ''].value_counts()
    if n:
        v = v.head(n)
    return [[k, int(c)] for k, c in v.items()]


def lc(series, n=None):
    return vc(series.explode(), n)


def _col(ct, name):
    return [int(x) for x in ct[name]] if name in ct else [0] * len(ct)


def by_year(df):
    d = df.dropna(subset=['year'])
    if d.empty:
        return {'years': [], 'movies': [], 'tv': [], 'total': []}
    y = d['year'].astype(int)
    ct = pd.crosstab(y, d['type_c'])
    ct = ct.reindex(range(int(y.min()), int(y.max()) + 1), fill_value=0)
    m, t = _col(ct, 'Movie'), _col(ct, 'TV Show')
    return {'years': [int(i) for i in ct.index], 'movies': m, 'tv': t, 'total': [a + b for a, b in zip(m, t)]}


def overview(df):
    yrs = by_year(df)
    last = slice(-25, None)
    return {'total': len(df), 'movies': int((df.type_c == 'Movie').sum()), 'tv': int((df.type_c == 'TV Show').sum()),
            'countries': len(lc(df.countries)), 'genres': len(lc(df.genres)),
            'avg_year': round(float(df.year.mean()), 1) if df.year.notna().any() else None,
            'min_year': int(df.year.min()) if df.year.notna().any() else None,
            'max_year': int(df.year.max()) if df.year.notna().any() else None,
            'types': vc(df.type_c), 'years': yrs['years'][last], 'year_totals': yrs['total'][last],
            'top_genres': lc(df.genres, 5), 'top_countries': lc(df.countries, 5)}


def type_analysis(df):
    t = vc(df.type_c)
    tot = sum(c for _, c in t) or 1
    return {'types': t, 'pct': [[k, round(c / tot * 100, 2)] for k, c in t], 'by_year': by_year(df)}


def genres(df, genre=None):
    top = lc(df.genres, 10)
    allg = lc(df.genres)
    out = {'top': top, 'movie': lc(df[df.type_c == 'Movie'].genres, 10), 'tv': lc(df[df.type_c == 'TV Show'].genres, 10),
           'dist': top + [['Others', max(0, sum(c for _, c in allg) - sum(c for _, c in top))]],
           'all': sorted(k for k, _ in allg)}
    if genre:
        sub = df[df.genres.map(lambda g: genre in g)]
        out['selected'] = {'genre': genre, 'total': len(sub), 'types': vc(sub.type_c), 'by_year': by_year(sub),
                           'top_countries': lc(sub.countries, 5)}
    return out


def years(df):
    ad = df.dropna(subset=['added_year'])
    by = by_year(df)
    peak = sorted(zip(by['years'], by['total']), key=lambda x: -x[1])[:5]
    return {**by, 'added': vc(ad.added_year.astype(int)), 'peak': [[y, c] for y, c in peak]}


def countries(df):
    allc = lc(df.countries)
    top = [k for k, _ in allc[:10]]
    ex = df.explode('countries')
    mv = ex[ex.type_c == 'Movie'].countries.value_counts()
    tv = ex[ex.type_c == 'TV Show'].countries.value_counts()
    return {'top': allc[:10], 'movies': [int(mv.get(c, 0)) for c in top], 'tv': [int(tv.get(c, 0)) for c in top],
            'labels': top, 'map': allc, 'names': sorted(k for k, _ in allc)}


def compare(df, a, b):
    res = []
    for c in (a, b):
        sub = df[df.countries.map(lambda g: c in g)]
        res.append({'country': c, 'total': len(sub), 'movies': int((sub.type_c == 'Movie').sum()),
                    'tv': int((sub.type_c == 'TV Show').sum()), 'genres': lc(sub.genres, 5),
                    'avg_year': round(float(sub.year.mean()), 1) if sub.year.notna().any() else None})
    return res


def ratings(df):
    dist = vc(df.rating_c)
    labels = [k for k, _ in dist]
    m = df[df.type_c == 'Movie'].rating_c.value_counts()
    t = df[df.type_c == 'TV Show'].rating_c.value_counts()
    return {'dist': dist, 'labels': labels, 'movies': [int(m.get(l, 0)) for l in labels],
            'tv': [int(t.get(l, 0)) for l in labels], 'movie_top': vc(df[df.type_c == 'Movie'].rating_c, 8),
            'tv_top': vc(df[df.type_c == 'TV Show'].rating_c, 8)}


def insights(df):
    n = len(df)
    pc = lambda a: f'{a / n * 100:.1f}%'
    M, T = df[df.type_c == 'Movie'], df[df.type_c == 'TV Show']
    out = []
    ty = vc(df.type_c)
    out.append(('fa-film', 'Most common content type', f'<b>{ty[0][0]}</b> dominates with {ty[0][1]:,} titles ({pc(ty[0][1])}).'))
    g = lc(df.genres, 3)
    out.append(('fa-masks-theater', 'Most popular genres', f'<b>{g[0][0]}</b> leads with {g[0][1]:,} titles, followed by ' + ' and '.join(f'<b>{k}</b> ({c:,})' for k, c in g[1:]) + '.'))
    c = lc(df.countries, 3)
    out.append(('fa-earth-americas', 'Leading content-producing countries', f'<b>{c[0][0]}</b> contributes {c[0][1]:,} titles. Next: ' + ', '.join(f'<b>{k}</b> ({v:,})' for k, v in c[1:]) + '.'))
    by = by_year(df)
    if by['years']:
        i = int(np.argmax(by['total']))
        out.append(('fa-chart-line', 'Content release trends', f'The busiest release year is <b>{by["years"][i]}</b> ({by["total"][i]:,} titles). The latest year in the data, {by["years"][-1]}, has {by["total"][-1]:,}.'))
        rec = int((df.year >= by['years'][-1] - 4).sum())
        out.append(('fa-bolt', 'Recent content', f'<b>{pc(rec)}</b> of titles were released in the last 5 years of the data.'))
    out.append(('fa-scale-balanced', 'Movies vs TV Shows', f'Movies: <b>{len(M):,}</b> ({pc(len(M))}), TV Shows: <b>{len(T):,}</b> ({pc(len(T))})' + (f' - about <b>{len(M) / len(T):.1f}</b> movies per TV show.' if len(T) else '.')))
    if len(M) and len(T):
        mg, tg = lc(M.genres, 1)[0], lc(T.genres, 1)[0]
        out.append(('fa-masks-theater', 'Top genre by format', f'Movies: <b>{mg[0]}</b> ({mg[1]:,}). TV Shows: <b>{tg[0]}</b> ({tg[1]:,}).'))
    r = [x for x in vc(df.rating_c) if x[0] != 'Unknown'][:3]
    if r:
        out.append(('fa-star-half-stroke', 'Dominant ratings', ', '.join(f'<b>{k}</b> ({pc(v)})' for k, v in r) + ' are the most common ratings.'))
    if M.dur_num.notna().any():
        txt = f'The average movie runs <b>{M.dur_num.mean():.0f} minutes</b>.'
        if T.dur_num.notna().any():
            txt += f' TV shows average <b>{T.dur_num.mean():.1f} seasons</b>; {(T.dur_num == 1).mean() * 100:.0f}% have a single season.'
        out.append(('fa-clock', 'Typical duration', txt))
    ad = vc(df.added_year.dropna().astype(int))
    if ad:
        out.append(('fa-plus', 'Peak year for additions', f'Most titles were added to Netflix in <b>{ad[0][0]}</b> ({ad[0][1]:,}).'))
    return [{'icon': i, 'title': t, 'text': x} for i, t, x in out]


SORTS = {'title': 'title', 'type': 'type_c', 'director': 'director', 'country': 'country', 'release_year': 'year',
         'duration': 'dur_num', 'rating': 'rating_c'}


def explorer(df, a):
    q = a.get('q', '').strip().lower()
    if q:
        df = df[df.search.str.contains(q, regex=False)]
    if a.get('type'):
        df = df[df.type_c == a['type']]
    if a.get('country'):
        df = df[df.countries.map(lambda g: a['country'] in g)]
    if a.get('genre'):
        df = df[df.genres.map(lambda g: a['genre'] in g)]
    if a.get('rating'):
        df = df[df.rating_c == a['rating']]
    for k, op in (('year_from', 'ge'), ('year_to', 'le')):
        if a.get(k, '').lstrip('-').isdigit():
            df = df[getattr(df.year, op)(int(a[k]))]
    col = SORTS.get(a.get('sort', 'title'), 'title')
    asc = a.get('dir', 'asc') != 'desc'
    key = df[col].str.lower() if df[col].dtype == object else df[col]
    df = df.iloc[key.argsort(kind='stable')] if asc else df.iloc[key.argsort(kind='stable')[::-1]]
    size = min(max(int(a.get('size', 20) or 20), 5), 100)
    pages = max(1, -(-len(df) // size))
    page = min(max(int(a.get('page', 1) or 1), 1), pages)
    rows = df.iloc[(page - 1) * size: page * size]
    cols = ['title', 'type_c', 'director', 'country', 'year', 'rating_c', 'duration', 'listed_in']
    recs = [{'title': r.title or 'Untitled', 'type': r.type_c, 'director': r.director or 'Unknown', 'country': r.country or 'Unknown',
             'year': None if pd.isna(r.year) else int(r.year), 'rating': r.rating_c, 'duration': r.duration or '-',
             'genres': r.listed_in or '-'} for r in rows[cols].itertuples()]
    return {'total': len(df), 'page': page, 'pages': pages, 'size': size, 'rows': recs}


def options(df):
    return {'types': sorted(df.type_c.unique()), 'countries': sorted(k for k, _ in lc(df.countries)),
            'genres': sorted(k for k, _ in lc(df.genres)), 'ratings': sorted(df.rating_c.unique()),
            'year_min': int(df.year.min()) if df.year.notna().any() else None,
            'year_max': int(df.year.max()) if df.year.notna().any() else None}


def export_rows(df):
    rows = [('overview', 'total_titles', len(df)), ('overview', 'movies', int((df.type_c == 'Movie').sum())),
            ('overview', 'tv_shows', int((df.type_c == 'TV Show').sum()))]
    for sec, data in (('genre', lc(df.genres)), ('country', lc(df.countries)), ('rating', vc(df.rating_c)),
                      ('release_year', vc(df.year.dropna().astype(int)))):
        rows += [(sec, k, v) for k, v in data]
    return pd.DataFrame(rows, columns=['section', 'label', 'value'])
