"""Netflix Movies and TV Shows Analysis - Flask backend. Run: py app.py"""
import io
import json
import os
from functools import wraps

from flask import Flask, Response, jsonify, render_template, request

from utils import analysis as an
from utils import data_processing as dp

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 60 * 1024 * 1024
STORE = dp.STORE
STORE.init()

NAV = [('index', '/', 'Dashboard', 'fa-gauge-high'), ('content_type', '/content-type', 'Content Type', 'fa-film'),
       ('genres', '/genres', 'Genres', 'fa-masks-theater'), ('release_year', '/release-year', 'Release Years', 'fa-calendar-days'),
       ('countries', '/countries', 'Countries', 'fa-earth-americas'), ('ratings', '/ratings', 'Ratings', 'fa-star-half-stroke'),
       ('explorer', '/explorer', 'Content Explorer', 'fa-magnifying-glass'), ('insights', '/insights', 'Insights', 'fa-lightbulb'),
       ('dataset', '/dataset', 'Data Management', 'fa-database')]
TITLES = {e: (t, s) for e, t, s in [
    ('index', 'Dashboard', 'Overview of the Netflix catalogue'), ('content_type', 'Content Type Analysis', 'Movies vs TV Shows'),
    ('genres', 'Genre Analysis', 'What Netflix streams most'), ('release_year', 'Release Year Analysis', 'Trends over time'),
    ('countries', 'Country-Wise Analysis', 'Where content comes from'), ('ratings', 'Ratings Analysis', 'Maturity ratings'),
    ('explorer', 'Content Explorer', 'Search, filter, sort'), ('insights', 'Data Insights', 'Generated from your data'),
    ('dataset', 'Data Management', 'Upload, validate, clean, export')]}


def page(endpoint, template):
    def view():
        return render_template(template, endpoint=endpoint)
    view.__name__ = endpoint
    return view


for ep, path, _, _ in NAV:
    tpl = 'index.html' if ep == 'index' else ep.replace('release_year', 'release_year').replace('content_type', 'content_type') + '.html'
    app.add_url_rule(path, ep, page(ep, tpl))


@app.context_processor
def ctx():
    return {'nav': NAV, 'titles': TITLES, 'ds_name': STORE.name or 'No dataset',
            'ds_rows': 0 if STORE.df_all is None else len(STORE.df())}


def api(fn):
    @wraps(fn)
    def w(*a, **k):
        try:
            return jsonify(fn(*a, **k))
        except (LookupError, ValueError) as e:
            return jsonify({'error': str(e)}), 400
        except Exception as e:  # report instead of crashing
            app.logger.exception('API error')
            return jsonify({'error': f'{type(e).__name__}: {e}'}), 500
    return w


def simple(name, fn):
    app.add_url_rule(f'/api/{name}', f'api_{name}', api(lambda: fn(STORE.df())))


simple('overview', an.overview)
simple('type', an.type_analysis)
simple('years', an.years)
simple('countries', an.countries)
simple('ratings', an.ratings)
simple('insights', an.insights)
simple('options', an.options)


@app.get('/api/genres')
@api
def api_genres():
    return an.genres(STORE.df(), request.args.get('genre') or None)


@app.get('/api/compare')
@api
def api_compare():
    a, b = request.args.get('a', ''), request.args.get('b', '')
    if not a or not b:
        raise ValueError('Choose two countries.')
    return an.compare(STORE.df(), a, b)


@app.get('/api/explorer')
@api
def api_explorer():
    return an.explorer(STORE.df(), request.args)


@app.get('/api/dataset')
@api
def api_dataset():
    STORE.df()
    raw = STORE.raw
    return {'name': STORE.name, 'rows': len(raw), 'columns': list(raw.columns), 'required': dp.REQUIRED,
            'missing_columns': [c for c in dp.REQUIRED if c not in raw.columns], 'missing': STORE.missing_values(),
            'duplicates': int(STORE.df_all.is_dup.sum()), 'analysed': len(STORE.df()), 'dedupe': STORE.dedupe,
            'unknown_ratings': int((STORE.df_all.rating_c == 'Unknown').sum()),
            'preview': raw.head(10).fillna('').astype(str).apply(lambda c: c.str.slice(0, 70)).to_dict('records')}


@app.post('/api/upload')
@api
def api_upload():
    f = request.files.get('file')
    if not f or not f.filename:
        raise ValueError('No file selected.')
    if not f.filename.lower().endswith('.csv'):
        raise ValueError('Please upload a .csv file.')
    data = f.read()
    try:
        missing = STORE.load(io.BytesIO(data), f.filename)  # validates and saves into SQLite
    except Exception as e:
        raise ValueError(f'Invalid CSV: {e}')
    return {'ok': True, 'warnings': missing}


@app.post('/api/settings')
@api
def api_settings():
    STORE.df()
    STORE.dedupe = bool((request.get_json(silent=True) or {}).get('dedupe', True))
    return {'ok': True, 'dedupe': STORE.dedupe}


@app.post('/api/reset')
@api
def api_reset():
    STORE.reset()
    return {'ok': True}


@app.get('/download/cleaned')
def download_cleaned():
    try:
        STORE.df()
    except LookupError as e:
        return str(e), 400
    return Response(STORE.cleaned_csv(), mimetype='text/csv',
                    headers={'Content-Disposition': 'attachment; filename=netflix_titles_cleaned.csv'})


@app.get('/download/analysis')
def download_analysis():
    try:
        df = STORE.df()
    except LookupError as e:
        return str(e), 400
    if request.args.get('format') == 'csv':
        return Response(an.export_rows(df).to_csv(index=False), mimetype='text/csv',
                        headers={'Content-Disposition': 'attachment; filename=netflix_analysis_results.csv'})
    bundle = {'overview': an.overview(df), 'content_type': an.type_analysis(df), 'genres': an.genres(df),
              'release_years': an.years(df), 'countries': an.countries(df), 'ratings': an.ratings(df), 'insights': an.insights(df)}
    return Response(json.dumps(bundle, indent=2), mimetype='application/json',
                    headers={'Content-Disposition': 'attachment; filename=netflix_analysis_results.json'})


@app.errorhandler(413)
def too_big(_):
    return jsonify({'error': 'File too large (max 60 MB).'}), 413


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False)
