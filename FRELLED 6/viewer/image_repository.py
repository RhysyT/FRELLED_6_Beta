"""Durable shared image registry and guarded storage operations (no Blender API)."""
from contextlib import contextmanager
import errno
import json
import os
from pathlib import Path
import shutil
import sqlite3
from uuid import uuid4


def root():
    value = os.environ.get('FRELLED_IMAGE_REPOSITORY') or settings().get('repository')
    path = Path(value).expanduser() if value else Path(__file__).resolve().parents[3] / 'User Stuff/Image Repository'
    path = path.resolve()
    if path.is_relative_to(Path(__file__).resolve().parents[2]):
        raise ValueError('The image repository must be outside the FRELLED installation.')
    path.mkdir(parents=True, exist_ok=True)
    return path


def set_root(value):
    """Select the global export destination, retaining known shared references."""
    target = Path(value).expanduser().resolve()
    if target.is_relative_to(Path(__file__).resolve().parents[2]):
        raise ValueError('The image repository must be outside the FRELLED installation.')
    old = root()
    if target == old:
        return
    target.mkdir(parents=True, exist_ok=True)
    reconcile()
    # Carry dependency/location records to the new registry. PNGs remain where
    # they are until an explicit project-management operation moves them.
    with database() as source:
        destination = sqlite3.connect(target/'registry.sqlite3', timeout=30)
        try:
            for table in ('bundles', 'viewers', 'dependencies', 'moves'):
                sql = source.execute('SELECT sql FROM sqlite_master WHERE name=?', (table,)).fetchone()[0]
                destination.execute(sql.replace('CREATE TABLE ', 'CREATE TABLE IF NOT EXISTS ', 1))
                rows = list(source.execute('SELECT * FROM '+table))
                if table == 'dependencies':
                    destination.executemany('DELETE FROM dependencies WHERE viewer=?',
                                            [(row[0],) for row in source.execute('SELECT path FROM viewers')])
                if rows:
                    destination.executemany('INSERT OR REPLACE INTO '+table+' VALUES ('+','.join('?' for _ in rows[0])+')', rows)
            destination.commit()
        finally:
            destination.close()
    settings(repository=str(target))
    if 'FRELLED_IMAGE_REPOSITORY' in os.environ:
        os.environ['FRELLED_IMAGE_REPOSITORY'] = str(target)


@contextmanager
def database():
    con = sqlite3.connect(root() / 'registry.sqlite3', timeout=30)
    con.row_factory = sqlite3.Row
    try:
        con.executescript('''
            CREATE TABLE IF NOT EXISTS bundles (id TEXT PRIMARY KEY, directory TEXT, record TEXT);
            CREATE TABLE IF NOT EXISTS viewers (path TEXT PRIMARY KEY, project TEXT);
            CREATE TABLE IF NOT EXISTS dependencies (viewer TEXT, bundle TEXT, packed INTEGER,
                PRIMARY KEY(viewer,bundle));
            CREATE TABLE IF NOT EXISTS moves (id TEXT PRIMARY KEY, source TEXT, target TEXT, pid INTEGER);
        ''')
        if 'pid' not in {row[1] for row in con.execute('PRAGMA table_info(moves)')}:
            con.execute('ALTER TABLE moves ADD COLUMN pid INTEGER')
        con.execute('BEGIN IMMEDIATE')
        yield con
        con.commit()
    except BaseException:
        con.rollback()
        raise
    finally:
        con.close()


def register(directory, con=None):
    from . import asset_store
    directory = Path(directory).resolve()
    record = json.loads((directory / asset_store.BUNDLE).read_text(encoding='utf-8'))
    identifier = record.get('id')
    if not identifier:
        raise ValueError('This export predates shared image storage. Export it again.')
    if con is None:
        with database() as connection:
            register(directory, connection)
    else:
        con.execute('INSERT OR REPLACE INTO bundles VALUES (?,?,?)',
                    (identifier, str(directory), json.dumps(record)))
    return identifier


def locations():
    with database() as con:
        return {row['id']: row['directory'] for row in con.execute('SELECT id,directory FROM bundles')}


def save_viewer(path, project, dependencies):
    with database() as con:
        path = str(Path(path).resolve())
        con.execute('INSERT OR REPLACE INTO viewers VALUES (?,?)', (path, str(project)))
        con.execute('DELETE FROM dependencies WHERE viewer=?', (path,))
        con.executemany('INSERT INTO dependencies VALUES (?,?,?)',
                        [(path, key, int(packed)) for key, packed in dependencies.items()])


def users(identifier, con=None):
    if con is None:
        with database() as connection:
            return users(identifier, connection)
    return [dict(row) for row in con.execute('''SELECT v.path,v.project,d.packed FROM dependencies d
        JOIN viewers v ON v.path=d.viewer WHERE d.bundle=? ORDER BY v.project,v.path''', (identifier,))]


def checked_files(directory, parent):
    """Allow only a direct ordinary bundle directory containing known export files."""
    from . import asset_store
    directory, parent = Path(directory), Path(parent).resolve()
    if directory.is_symlink() or directory.is_junction() or directory.resolve().parent != parent:
        raise ValueError('Image set is outside the selected storage location.')
    _, result = asset_store.read_bundle(directory)
    allowed = {Path(p).name for paths in result['projections'].values() for p in paths}
    from . import scalar_encoding
    suffix = scalar_encoding.FORMATS[scalar_encoding.format_for(result)][1]
    if any(not name.lower().endswith(suffix) for name in allowed):
        raise ValueError('A managed image set must contain only its declared scalar image format.')
    allowed.add(asset_store.BUNDLE)
    files = list(directory.iterdir())
    for path in files:
        if path.is_symlink() or path.is_junction() or not path.is_file() or path.resolve().parent != directory.resolve():
            raise ValueError('Image sets must contain ordinary files only: ' + str(path))
        if path.name not in allowed:
            raise ValueError('Image set contains an unrelated file: ' + str(path))
    return files


def validate(directory):
    from . import asset_store, cache
    _, result = asset_store.read_bundle(directory)
    for projection in result['projections']:
        cache.validate_projection(Path(directory), result, projection)


def process_alive(pid):
    if not pid:
        return False
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        kernel.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        handle = kernel.OpenProcess(0x1000, False, pid)
        if not handle:
            return ctypes.get_last_error() == 5
        try:
            code = wintypes.DWORD()
            return not kernel.GetExitCodeProcess(handle, ctypes.byref(code)) or code.value == 259
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def reconcile():
    """Resolve a crash between filesystem relocation and registry publication."""
    with database() as con:
        for move in list(con.execute('SELECT * FROM moves')):
            if process_alive(move['pid']):
                continue
            source, target = Path(move['source']), Path(move['target'])
            if target.exists():
                validate(target)
                register(target, con)
                # If both remain, retain the source. Never guess that it is safe to delete.
            elif source.exists():
                register(source, con)
            con.execute('DELETE FROM moves WHERE id=?', (move['id'],))


def relocate(directory, destination):
    from . import asset_store
    checked_files(Path(directory), Path(directory).absolute().parent)
    reconcile()
    source, destination = Path(directory).resolve(), Path(destination).resolve()
    checked_files(source, source.parent)
    validate(source)
    destination.mkdir(parents=True, exist_ok=True)
    target = destination / source.name
    if target == source:
        return source
    identifier = register(source)
    with database() as con:
        if con.execute('SELECT 1 FROM moves WHERE id=?', (identifier,)).fetchone():
            raise ValueError('This image set is already being moved.')
        if target.exists():
            raise ValueError('Destination already exists: ' + str(target))
        con.execute('INSERT INTO moves VALUES (?,?,?,?)', (identifier, str(source), str(target), os.getpid()))
    staging = destination / ('.moving-' + uuid4().hex)
    try:
        with database() as con:
            try:
                source.rename(target)
            except OSError as exc:
                if exc.errno != errno.EXDEV and getattr(exc, 'winerror', None) != 17:
                    raise
                staging.mkdir()
                for path in checked_files(source, source.parent):
                    shutil.copy2(path, staging / path.name)
                validate(staging)
                staging.rename(target)
            register(target, con)
            con.execute('DELETE FROM moves WHERE id=?', (identifier,))
        if source.exists():
            for path in checked_files(source, source.parent):
                path.unlink()
            source.rmdir()
        return target
    except BaseException:
        with database() as con:
            if target.exists():
                validate(target)
                register(target, con)
            elif source.exists():
                register(source, con)
            con.execute('DELETE FROM moves WHERE id=?', (identifier,))
        raise
    finally:
        if staging.exists():
            # Staging is task-owned and must resolve inside the checked destination.
            if staging.resolve().parent != destination:
                raise ValueError('Invalid relocation staging directory.')
            for path in staging.iterdir():
                if path.is_file() and not path.is_symlink():
                    path.unlink()
            staging.rmdir()


def delete(directory, parent, expected_users, expected_id=None):
    """Recheck dependencies under the mutation lock before removing selected files."""
    with database() as con:
        files = checked_files(directory, parent)
        identifier = register(directory, con)
        if expected_id is not None and identifier != expected_id:
            raise ValueError('The selected image set has changed. Inspect it again.')
        if users(identifier, con) != expected_users:
            raise ValueError('Known projects changed. Inspect and confirm deletion again.')
        if con.execute('SELECT 1 FROM moves WHERE id=?', (identifier,)).fetchone():
            raise ValueError('This image set is being moved.')
        # Keep the manifest until last so an interrupted deletion remains inspectable.
        for path in sorted(files, key=lambda p: p.name == 'bundle.json'):
            path.unlink()
        Path(directory).rmdir()


def inspect(parent):
    """Yield bounded work units, including individual PNGs, for a UI timer."""
    from . import asset_store
    parent = Path(parent)
    if not parent.is_dir():
        return
    for directory in parent.iterdir():
        if not directory.is_dir() or directory.name.startswith('.'):
            continue
        try:
            files = checked_files(directory, parent)
            request, result = asset_store.read_bundle(directory)
            identifier = register(directory)
            size = 0
            for path in files:
                if path.suffix.lower() in ('.png', '.tif', '.exr'):
                    size += path.stat().st_size
                yield None
            yield dict(id=identifier, directory=str(directory), source=request['source'],
                       size=size, settings=result['settings'],
                       projections=list(result['projections']),
                       count=sum(map(len, result['projections'].values())), users=users(identifier))
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            yield {'error': str(exc), 'directory': str(directory)}


def settings_path():
    override = os.environ.get('FRELLED_MANAGEMENT_SETTINGS')
    return Path(override) if override else Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'FRELLED/management.json'


def settings(**changes):
    from .asset_store import write_json
    path = settings_path()
    value = dict(enabled=True, limit_mb=500, openings=0)
    if path.exists():
        value.update(json.loads(path.read_text(encoding='utf-8')))
    if changes:
        value.update(changes)
        write_json(path, value)
    return value


def record_opening():
    """Serialize the user counter with other processes using this repository."""
    with database():
        value = settings()
        count = value['openings'] + 1
        settings(openings=count)
        from . import survey_sources
        survey_sources.opening(count)
        return count % 10 == 0 and value['enabled']


def notice(project):
    path = Path(project) / 'ReadThisWhenDeletingTheProject.txt'
    if not path.exists():
        path.write_text('Other FRELLED projects may share the exported FITS images in Assets/Cubes.\n'
                        'Before deleting this folder, open FITS Management > Project management.\n'
                        'Use "Centralise data" to retain shared images.\n'
                        'You can inspect known projects and delete exported images there instead.\n'
                        'These controls do not delete your original FITS files.\n', encoding='utf-8')
