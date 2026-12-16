"""Transactional, ownership-aware project and prepared-mixture deletion.

File moves are reversible until SQLite commits. A failed final purge leaves a
quarantine directory for manual cleanup rather than silently losing records.
"""
import os
import sqlite3
import uuid
from pathlib import Path

ROOTS = {'Dataset': 'DatasetID', 'PreparedSample': 'PreparedSampleID'}
SHARED = {'CameraInfo', 'Model', 'Hyperparameter', 'ModelWeights'}


def delete_tree(connection: sqlite3.Connection, table: str, identifier: int,
                allowed_roots=()):
    """Delete owned rows, collect owned files, and return a cleanup report.

    allowed_roots must contain absolute directories dedicated to application data.
    Paths outside those directories are never removed.
    """
    if table not in ROOTS or type(identifier) is not int or identifier <= 0:
        raise ValueError('Invalid deletion target')
    if connection.execute('PRAGMA foreign_keys').fetchone()[0] != 1:
        raise RuntimeError('SQLite foreign keys must be enabled')
    if connection.in_transaction:
        raise RuntimeError('Deletion requires a fresh transaction')
    tables = {r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
    if table not in tables:
        raise ValueError('Missing root table')
    schema = {t: {r[1] for r in connection.execute(f'PRAGMA table_info("{t}")')} for t in tables}
    links = {}
    for child in tables:
        groups = {}
        for r in connection.execute(f'PRAGMA foreign_key_list("{child}")'):
            groups.setdefault(r[0], []).append(r)
        for group in groups.values():
            parent = group[0][2]
            if parent in tables:
                links.setdefault(parent, []).append((child, [(r[3], r[4]) for r in group]))
    roots = tuple(Path(x).resolve(strict=True) for x in allowed_roots)
    if not roots:
        raise ValueError('Explicit application file roots are required')
    # Build a set of rows before deleting anything, including records reached via
    # both direct parent-child FKs and reverse references from selected Samples.
    selected = set()
    def visit(t, rowid):
        key = (t, rowid)
        if key in selected or t in SHARED:
            return
        selected.add(key)
        parent = connection.execute(f'SELECT * FROM "{t}" WHERE rowid=?', (rowid,)).fetchone()
        if parent is None:
            return
        columns = [r[1] for r in connection.execute(f'PRAGMA table_info("{t}")')]
        data = dict(zip(columns, parent))
        for child, pairs in links.get(t, []):
            if child in SHARED:
                continue
            clauses, args = [], []
            for child_col, parent_col in pairs:
                parent_col = parent_col or next((r[1] for r in connection.execute(f'PRAGMA table_info("{t}")') if r[5]), None)
                if parent_col not in data:
                    break
                clauses.append(f'"{child_col}"=?'); args.append(data[parent_col])
            else:
                for (rid,) in connection.execute(f'SELECT rowid FROM "{child}" WHERE '+ ' AND '.join(clauses), args):
                    visit(child, rid)
        if t == 'Sample':
            for ref, ref_table, pk in [('TFRecordingID','TFRecording','TFRecordingID'),('MaterialTypeID','MaterialType','MaterialTypeID')]:
                if ref_table in tables and data.get(ref) is not None:
                    found = connection.execute(f'SELECT rowid FROM "{ref_table}" WHERE "{pk}"=?', (data[ref],)).fetchone()
                    if found: visit(ref_table, found[0])
    rootrow = connection.execute(f'SELECT rowid FROM "{table}" WHERE "{ROOTS[table]}"=?', (identifier,)).fetchone()
    if not rootrow:
        raise ValueError('Selected record does not exist')
    visit(table, rootrow[0])
    # Reject shared rows; do not delete a record used outside the selection.
    # In particular, a MaterialType may be reused across projects.
    changed = True
    while changed:
        changed = False
        for t, rid in list(selected):
            if t in ('Dataset', 'PreparedSample', 'Sample'):
                continue
            for child, pairs in links.get(t, []):
                columns = [r[1] for r in connection.execute(f'PRAGMA table_info("{t}")')]
                row = connection.execute(f'SELECT * FROM "{t}" WHERE rowid=?',(rid,)).fetchone()
                data = dict(zip(columns,row))
                where, args = [], []
                for cc, pc in pairs:
                    pc = pc or next((r[1] for r in connection.execute(f'PRAGMA table_info("{t}")') if r[5]),None)
                    where.append(f'"{cc}"=?'); args.append(data[pc])
                for (dependent,) in connection.execute(f'SELECT rowid FROM "{child}" WHERE '+ ' AND '.join(where), args):
                    if (child,dependent) not in selected:
                        selected.remove((t,rid)); changed=True; break
                if (t,rid) not in selected: break
    # Stop rather than delete a mixture that is used by a model experiment.
    if table == 'PreparedSample' and 'DatasetSplit' in tables:
        if connection.execute('SELECT 1 FROM DatasetSplit WHERE PreparedSampleID=? LIMIT 1',(identifier,)).fetchone():
            raise ValueError('Mixture belongs to a training split; delete its project or archive the experiment')
    paths = set()
    for t,rid in selected:
        if 'FilePath' in schema[t]:
            (value,) = connection.execute(f'SELECT FilePath FROM "{t}" WHERE rowid=?',(rid,)).fetchone()
            if value and not str(value).startswith('camsizer-memory://'): paths.add(value)
    # Never delete files referenced by surviving rows, even across table types.
    for t in tables:
        if 'FilePath' not in schema[t]: continue
        for rid,value in connection.execute(f'SELECT rowid,FilePath FROM "{t}" WHERE FilePath IS NOT NULL'):
            if (t,rid) not in selected: paths.discard(value)
    staged=[]
    try:
        for name in sorted(paths):
            path = Path(name).resolve()
            if not any(path.is_relative_to(r) and path != r for r in roots):
                raise ValueError(f'File outside configured application storage: {name}')
            if not path.exists(): continue
            if not path.is_file() or path.is_symlink():
                raise ValueError(f'Not a regular application file: {name}')
            # Quarantine on the same filesystem as the original for atomic rename.
            target = path.with_name(path.name + '.pending_delete_' + uuid.uuid4().hex)
            os.replace(path,target); staged.append((path,target))
        connection.execute('BEGIN IMMEDIATE')
        pending=set(selected); counts={}
        while pending:
            progress=False
            for t,rid in list(pending):
                connection.execute('SAVEPOINT delete_one')
                try:
                    connection.execute(f'DELETE FROM "{t}" WHERE rowid=?',(rid,))
                    connection.execute('RELEASE delete_one')
                    pending.remove((t,rid));counts[t]=counts.get(t,0)+1;progress=True
                except sqlite3.IntegrityError:
                    connection.execute('ROLLBACK TO delete_one');connection.execute('RELEASE delete_one')
            if not progress:
                raise ValueError('Unresolved dependencies: '+str(sorted({t for t,_ in pending})))
        if connection.execute('PRAGMA foreign_key_check').fetchone():
            raise ValueError('Foreign-key validation failed')
        connection.commit()
    except Exception:
        if connection.in_transaction: connection.rollback()
        for original,temporary in reversed(staged):
            if temporary.exists(): os.replace(temporary,original)
        raise
    failed=[]
    for original,temporary in staged:
        try: temporary.unlink()
        except OSError: failed.append(str(temporary))
    return {'deleted':counts,'filesRemoved':len(staged)-len(failed),'quarantinedFiles':failed}
