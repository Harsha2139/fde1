"""Loading, validating and cleaning the Netflix CSV."""
import os
import sqlite3
import numpy as np
import pandas as pd

REQUIRED = ['show_id', 'type', 'title', 'director', 'cast', 'country', 'date_added',
            'release_year', 'rating', 'duration', 'listed_in', 'description']
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = os.path.join(BASE, 'dataset', 'netflix_titles.csv')
DB_PATH = os.path.join(BASE, 'dataset', 'netflix.db')
TABLE = 'titles'
META = 'dataset_meta'


def db_connect():
    return sqlite3.connect(DB_PATH)


def db_save(raw, name):
    """Replace the titles table with `raw` (all columns stored as TEXT) and remember the source name."""
    with db_connect() as con:
        raw.to_sql(TABLE, con, if_exists='replace', index=False)
        con.execute(f'CREATE TABLE IF NOT EXISTS {META} (key TEXT PRIMARY KEY, value TEXT)')
        con.execute(f'INSERT OR REPLACE INTO {META} VALUES (?, ?)', ('name', name))
        if 'show_id' in raw.columns:
            con.execute(f'CREATE INDEX IF NOT EXISTS idx_titles_show_id ON {TABLE}(show_id)')
        if 'type' in raw.columns:
            con.execute(f'CREATE INDEX IF NOT EXISTS idx_titles_type ON {TABLE}(type)')
    con.close()


def db_load():
    """Return (raw DataFrame, source name) from the database, or None if it is missing/empty."""
    if not os.path.exists(DB_PATH):
        return None
    con = db_connect()
    try:
        raw = pd.read_sql_query(f'SELECT * FROM {TABLE}', con).astype(str)
        row = con.execute(f'SELECT value FROM {META} WHERE key = ?', ('name',)).fetchone()
    except Exception:
        return None
    finally:
        con.close()
    return (raw, row[0] if row else 'netflix.db') if not raw.empty else None


def split_list(v):
    return [x.strip() for x in str(v).split(',') if x.strip()]


def read_csv(src):
    df = pd.read_csv(src, dtype=str, keep_default_na=False, encoding='utf-8-sig')
    df.columns = [c.strip() for c in df.columns]
    if df.empty:
        raise ValueError('The CSV file has no data rows.')
    return df


def validate(df):
    missing = [c for c in REQUIRED if c not in df.columns]
    fatal = [c for c in ('type', 'title') if c in missing]
    return missing, fatal


def prepare(raw):
    df = raw.copy()
    for c in REQUIRED:
        if c not in df:
            df[c] = ''
        df[c] = df[c].astype(str).str.strip()
    t = df['type'].str.lower()
    df['type_c'] = np.where(t.str.startswith('tv'), 'TV Show',
                    np.where(t.str.startswith('movie'), 'Movie', df['type'].replace('', 'Unknown')))
    df['year'] = pd.to_numeric(df['release_year'], errors='coerce')
    bad = df['rating'].eq('') | df['rating'].str.contains(r'\d+\s*(?:min|season)', case=False, regex=True)
    df['rating_c'] = df['rating'].where(~bad, 'Unknown')
    df['added_year'] = pd.to_datetime(df['date_added'], errors='coerce', format='mixed').dt.year
    df['countries'] = df['country'].map(split_list)
    df['genres'] = df['listed_in'].map(split_list)
    df['dur_num'] = pd.to_numeric(df['duration'].str.extract(r'(\d+)')[0], errors='coerce')
    key = df['title'].str.lower() + '|' + df['type_c'] + '|' + df['year'].astype(str)
    df['is_dup'] = key.duplicated()
    df['search'] = (df['title'] + ' ' + df['director'] + ' ' + df['cast']).str.lower()
    return df


class Store:
    raw = None
    df_all = None
    name = ''
    dedupe = True

    def _set(self, raw, name):
        missing, fatal = validate(raw)
        if fatal:
            raise ValueError('Missing essential column(s): ' + ', '.join(fatal))
        self.raw, self.df_all, self.name = raw, prepare(raw), name
        return missing

    def load(self, src, name):
        """Read a CSV, validate it, and store it in the SQLite database."""
        raw = read_csv(src)
        missing = self._set(raw, name)
        db_save(raw, name)
        return missing

    def init(self):
        """Load from SQLite; if the database is missing or empty, create it from the default CSV."""
        try:
            loaded = db_load()
            if loaded:
                self._set(*loaded)
            elif os.path.exists(DEFAULT):
                self.load(DEFAULT, os.path.basename(DEFAULT))
        except Exception as e:  # keep app running, show error in UI
            print('Could not load dataset:', e)

    def reset(self):
        """Restore the default CSV into the database."""
        self.dedupe = True
        self.raw = self.df_all = None
        self.name = ''
        if os.path.exists(DEFAULT):
            self.load(DEFAULT, os.path.basename(DEFAULT))

    def df(self):
        if self.df_all is None:
            raise LookupError('No dataset loaded. Upload netflix_titles.csv in Data Management.')
        return self.df_all[~self.df_all.is_dup] if self.dedupe else self.df_all

    def missing_values(self):
        n = len(self.raw)
        return [{'column': c, 'missing': int(self.raw[c].astype(str).str.strip().eq('').sum()),
                 'pct': round(self.raw[c].astype(str).str.strip().eq('').sum() / n * 100, 2)} for c in self.raw.columns]

    def cleaned_csv(self):
        cols = list(self.raw.columns)
        out = self.df_all[~self.df_all.is_dup][cols].copy()
        for c in ('director', 'cast', 'country', 'rating'):
            if c in out:
                out[c] = out[c].replace('', 'Unknown')
        return out.to_csv(index=False)


STORE = Store()
