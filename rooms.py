# Copyright 2026 Nimbify contributors
# Licensed under the Apache License, Version 2.0 (see LICENSE).
# SPDX-License-Identifier: Apache-2.0
"""SQLite-backed room API for Nimbify."""
import os
import sqlite3
import time
import uuid
from functools import wraps
from flask import Blueprint, current_app, g, jsonify, request, session

rooms_bp = Blueprint('rooms_v1', __name__, url_prefix='/api/v1/rooms')
MAX_MEMBERS = 15


def _db():
    if 'rooms_db' not in g:
        db = sqlite3.connect(os.path.join(current_app.root_path, 'nimbify_rooms.sqlite3'))
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        db.executescript('''
        CREATE TABLE IF NOT EXISTS rooms(id TEXT PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT NOT NULL, owner_username TEXT NOT NULL, is_public INTEGER NOT NULL, max_members INTEGER NOT NULL DEFAULT 15, status TEXT NOT NULL DEFAULT 'active', created_at INTEGER NOT NULL, queue_version INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS room_members(room_id TEXT NOT NULL REFERENCES rooms(id) ON DELETE CASCADE, username TEXT NOT NULL, role TEXT NOT NULL, joined_at INTEGER NOT NULL, last_seen_at INTEGER NOT NULL, PRIMARY KEY(room_id,username));
        CREATE TABLE IF NOT EXISTS room_queue(id TEXT PRIMARY KEY, room_id TEXT NOT NULL REFERENCES rooms(id) ON DELETE CASCADE, track_id TEXT NOT NULL, position INTEGER NOT NULL, added_by TEXT NOT NULL, added_at INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS room_playback(room_id TEXT PRIMARY KEY REFERENCES rooms(id) ON DELETE CASCADE, state_version INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'stopped', track_id TEXT, position_ms INTEGER NOT NULL DEFAULT 0, started_at_ms INTEGER, updated_at INTEGER NOT NULL);
        ''')
        columns = {row[1] for row in db.execute('PRAGMA table_info(rooms)')}
        if 'queue_version' not in columns:
            db.execute('ALTER TABLE rooms ADD COLUMN queue_version INTEGER NOT NULL DEFAULT 0')
        db.commit()
        g.rooms_db = db
    return g.rooms_db


@rooms_bp.teardown_app_request
def _close_db(_error=None):
    db = g.pop('rooms_db', None)
    if db:
        db.close()


def _user():
    return session.get('username')


def _auth(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not _user():
            return jsonify({'error': 'authentication_required'}), 401
        return fn(*args, **kwargs)
    return wrapped


def _snapshot(room_id):
    db = _db()
    room = db.execute("SELECT * FROM rooms WHERE id=? AND status='active'", (room_id,)).fetchone()
    if not room:
        return None
    return {'room': dict(room),
            'members': [dict(x) for x in db.execute('SELECT username,role,joined_at,last_seen_at FROM room_members WHERE room_id=?', (room_id,))],
            'queue': [dict(x) for x in db.execute('SELECT id,track_id,position,added_by,added_at FROM room_queue WHERE room_id=? ORDER BY position', (room_id,))],
            'playback': dict(db.execute('SELECT * FROM room_playback WHERE room_id=?', (room_id,)).fetchone())}


def _member(room_id):
    return _db().execute('SELECT * FROM room_members WHERE room_id=? AND username=?', (room_id, _user())).fetchone()


@rooms_bp.post('')
@_auth
def create_room():
    data = request.get_json(silent=True) or {}; name = str(data.get('name', '')).strip()
    if not name or len(name) > 120:
        return jsonify({'error': 'invalid_name'}), 400
    db = _db(); now = int(time.time() * 1000); room_id = 'room_' + uuid.uuid4().hex
    db.execute('INSERT INTO rooms VALUES(?,?,?,?,?,?,?,?,?)', (room_id, uuid.uuid4().hex[:8].upper(), name, _user(), int(bool(data.get('is_public', False))), MAX_MEMBERS, 'active', now, 0))
    db.execute('INSERT INTO room_members VALUES(?,?,?,?,?)', (room_id, _user(), 'owner', now, now))
    db.execute('INSERT INTO room_playback(room_id,updated_at) VALUES(?,?)', (room_id, now)); db.commit()
    return jsonify(_snapshot(room_id)), 201


@rooms_bp.get('/public')
@_auth
def list_public_rooms():
    """Список активных публичных комнат (для браузера комнат в клиенте)."""
    db = _db()
    rows = db.execute(
        "SELECT r.*, (SELECT COUNT(*) FROM room_members m WHERE m.room_id=r.id) AS member_count "
        "FROM rooms r WHERE r.status='active' AND r.is_public=1 ORDER BY r.created_at DESC LIMIT 100"
    ).fetchall()
    rooms = []
    for row in rows:
        item = dict(row)
        item['member_count'] = item.get('member_count', 0)
        rooms.append(item)
    return jsonify({'rooms': rooms, 'count': len(rooms)})


@rooms_bp.get('/<room_id>')
@_auth
def get_room(room_id):
    snap = _snapshot(room_id)
    if not snap or not _member(room_id): return jsonify({'error': 'room_not_found'}), 404
    return jsonify(snap)


@rooms_bp.post('/<room_id>/join')
@_auth
def join_room(room_id):
    db = _db(); room = db.execute("SELECT * FROM rooms WHERE id=? AND status='active'", (room_id,)).fetchone()
    if not room: return jsonify({'error': 'room_not_found'}), 404
    if not _member(room_id):
        count = db.execute('SELECT COUNT(*) FROM room_members WHERE room_id=?', (room_id,)).fetchone()[0]
        if count >= min(room['max_members'], MAX_MEMBERS): return jsonify({'error': 'room_full'}), 409
        now = int(time.time() * 1000)
        db.execute('INSERT INTO room_members VALUES(?,?,?,?,?)', (room_id, _user(), 'listener', now, now)); db.commit()
    return jsonify(_snapshot(room_id))


@rooms_bp.post('/<room_id>/leave')
@_auth
def leave_room(room_id):
    db = _db(); room = db.execute("SELECT * FROM rooms WHERE id=? AND status='active'", (room_id,)).fetchone()
    if not room or not _member(room_id): return jsonify({'error': 'room_not_found'}), 404
    user = _user(); db.execute('DELETE FROM room_members WHERE room_id=? AND username=?', (room_id, user))
    remaining = db.execute('SELECT COUNT(*) FROM room_members WHERE room_id=?', (room_id,)).fetchone()[0]
    if not remaining:
        db.execute('DELETE FROM rooms WHERE id=?', (room_id,))
    elif room['owner_username'] == user:
        next_owner = db.execute('SELECT username FROM room_members WHERE room_id=? ORDER BY joined_at LIMIT 1', (room_id,)).fetchone()[0]
        db.execute('UPDATE rooms SET owner_username=? WHERE id=?', (next_owner, room_id))
        db.execute("UPDATE room_members SET role='owner' WHERE room_id=? AND username=?", (room_id, next_owner))
    db.commit(); return jsonify({'success': True})



@rooms_bp.patch('/<room_id>/queue')
@_auth
def update_queue(room_id):
    db = _db(); room = db.execute("SELECT * FROM rooms WHERE id=? AND status='active'", (room_id,)).fetchone()
    if not room or not _member(room_id): return jsonify({'error': 'room_not_found'}), 404
    if room['owner_username'] != _user(): return jsonify({'error': 'owner_required'}), 403
    data = request.get_json(silent=True) or {}
    expected_version = data.get('queue_version')
    if not isinstance(expected_version, int) or expected_version < 0:
        return jsonify({'error': 'queue_version_required', 'queue_version': room['queue_version']}), 400
    if expected_version != room['queue_version']:
        return jsonify({'error': 'queue_conflict', 'queue_version': room['queue_version'], 'snapshot': _snapshot(room_id)}), 409
    items = data.get('items')
    if not isinstance(items, list) or len(items) > 500: return jsonify({'error': 'invalid_queue'}), 400
    db.execute('DELETE FROM room_queue WHERE room_id=?', (room_id,)); now = int(time.time() * 1000)
    for pos, item in enumerate(items):
        track_id = str(item.get('track_id', '')).strip()
        if not track_id: return jsonify({'error': 'invalid_track_id'}), 400
        db.execute('INSERT INTO room_queue VALUES(?,?,?,?,?,?)', ('queue_' + uuid.uuid4().hex, room_id, track_id, pos, _user(), now))
    db.execute('UPDATE rooms SET queue_version=queue_version+1 WHERE id=?', (room_id,))
    db.commit(); return jsonify(_snapshot(room_id))


@rooms_bp.post('/<room_id>/playback')
@_auth
def playback(room_id):
    db = _db(); room = db.execute("SELECT * FROM rooms WHERE id=? AND status='active'", (room_id,)).fetchone()
    if not room or not _member(room_id): return jsonify({'error': 'room_not_found'}), 404
    if room['owner_username'] != _user(): return jsonify({'error': 'owner_required'}), 403
    data = request.get_json(silent=True) or {}; status = data.get('status')
    if status not in ('playing', 'paused', 'stopped'): return jsonify({'error': 'invalid_playback_status'}), 400
    now = int(time.time() * 1000); position = max(0, int(data.get('position_ms', 0)))
    db.execute('UPDATE room_playback SET state_version=state_version+1,status=?,track_id=?,position_ms=?,started_at_ms=?,updated_at=? WHERE room_id=?', (status, data.get('track_id'), position, now if status == 'playing' else None, now, room_id)); db.commit()
    return jsonify(_snapshot(room_id))




def _active_room_snapshot(room_id, username, heartbeat=False):
    db = _db()
    if heartbeat:
        db.execute('BEGIN IMMEDIATE')
    room = db.execute("SELECT * FROM rooms WHERE id=? AND status='active'", (room_id,)).fetchone()
    member = db.execute('SELECT 1 FROM room_members WHERE room_id=? AND username=?', (room_id, username)).fetchone()
    if not room or not member:
        if heartbeat:
            db.rollback()
        return None
    now = int(time.time() * 1000)
    timeout_ms = max(int(current_app.config.get('ROOM_HEARTBEAT_TIMEOUT_MS', 120000)), 1000)
    if heartbeat:
        cutoff = now - timeout_ms
        db.execute('DELETE FROM room_members WHERE room_id=? AND last_seen_at<? AND username<>?', (room_id, cutoff, username))
        db.execute('UPDATE room_members SET last_seen_at=? WHERE room_id=? AND username=?', (now, room_id, username))
    members = db.execute('SELECT username,joined_at FROM room_members WHERE room_id=? ORDER BY joined_at,username', (room_id,)).fetchall()
    owner = next((m['username'] for m in members if m['username'] == room['owner_username']), members[0]['username'])
    if heartbeat and owner != room['owner_username']:
        db.execute('UPDATE rooms SET owner_username=? WHERE id=?', (owner, room_id))
        db.execute("UPDATE room_members SET role=CASE WHEN username=? THEN 'owner' ELSE 'listener' END WHERE room_id=?", (owner, room_id))
    if heartbeat:
        db.commit()
    return _snapshot(room_id)


def room_snapshot_for_user(room_id, username, heartbeat=False):
    """Return a snapshot only when the user belongs to the active room."""
    return _active_room_snapshot(room_id, username, heartbeat=heartbeat)


def room_heartbeat_for_user(room_id, username):
    return _active_room_snapshot(room_id, username, heartbeat=True)


def cleanup_room_for_user(room_id, username):
    db = _db()
    db.execute('BEGIN IMMEDIATE')
    room = db.execute("SELECT * FROM rooms WHERE id=? AND status='active'", (room_id,)).fetchone()
    member = db.execute('SELECT 1 FROM room_members WHERE room_id=? AND username=?', (room_id, username)).fetchone()
    if not room or not member:
        db.rollback()
        return None, 404
    timeout_ms = max(int(current_app.config.get('ROOM_HEARTBEAT_TIMEOUT_MS', 120000)), 1000)
    cutoff = int(time.time() * 1000) - timeout_ms
    removed = db.execute('DELETE FROM room_members WHERE room_id=? AND last_seen_at<?', (room_id, cutoff)).rowcount
    members = db.execute('SELECT username,joined_at FROM room_members WHERE room_id=? ORDER BY joined_at,username', (room_id,)).fetchall()
    if not members:
        db.execute('DELETE FROM rooms WHERE id=?', (room_id,))
        db.commit()
        return {'success': True, 'room_deleted': True, 'removed_members': removed, 'removed_before_ms': cutoff}, 200
    owner = next((m['username'] for m in members if m['username'] == room['owner_username']), members[0]['username'])
    if owner != room['owner_username']:
        db.execute('UPDATE rooms SET owner_username=? WHERE id=?', (owner, room_id))
    db.execute("UPDATE room_members SET role=CASE WHEN username=? THEN 'owner' ELSE 'listener' END WHERE room_id=?", (owner, room_id))
    db.commit()
    return {'success': True, 'removed_members': removed, 'removed_before_ms': cutoff, 'snapshot': _snapshot(room_id)}, 200


@rooms_bp.post('/<room_id>/heartbeat')
@_auth
def heartbeat(room_id):
    snapshot = room_heartbeat_for_user(room_id, _user())
    if snapshot is None:
        return jsonify({'error': 'room_not_found'}), 404
    return jsonify(snapshot)


@rooms_bp.post('/<room_id>/cleanup')
@_auth
def cleanup_room(room_id):
    result, status = cleanup_room_for_user(room_id, _user())
    if result is None:
        return jsonify({'error': 'room_not_found'}), status
    return jsonify(result), status


