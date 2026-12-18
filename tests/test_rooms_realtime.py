import json
import os
import sqlite3
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server


class FakeWebSocket:
    def __init__(self, messages=()):
        self.messages = list(messages)
        self.sent = []
        self.closed = None

    def send(self, message):
        self.sent.append(json.loads(message))

    def receive(self, timeout=None):
        if self.messages:
            return self.messages.pop(0)
        raise RuntimeError('test socket stopped')

    def close(self, reason=None, message=None):
        self.closed = (reason, message)


class RoomRealtimeTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.app = server.app
        self.previous_root = self.app.root_path
        self.previous_testing = self.app.config.get('TESTING')
        self.previous_timeout = self.app.config.get('ROOM_HEARTBEAT_TIMEOUT_MS')
        self.app.root_path = self.root.name
        self.app.config.update(TESTING=True, ROOM_HEARTBEAT_TIMEOUT_MS=1000)
        self.client = self.app.test_client()

    def tearDown(self):
        self.app.root_path = self.previous_root
        self.app.config['TESTING'] = self.previous_testing
        self.app.config['ROOM_HEARTBEAT_TIMEOUT_MS'] = self.previous_timeout
        self.root.cleanup()

    def login(self, username):
        with self.client.session_transaction() as session:
            session['username'] = username

    def create_room(self):
        self.login('alice')
        response = self.client.post('/api/v1/rooms', json={'name': 'Realtime test'})
        self.assertEqual(response.status_code, 201)
        return response.get_json()['room']['id']

    def age_member(self, room_id, username):
        path = os.path.join(self.root.name, 'nimbify_rooms.sqlite3')
        db = sqlite3.connect(path)
        db.execute(
            'UPDATE room_members SET last_seen_at=? WHERE room_id=? AND username=?',
            (int(time.time() * 1000) - 5000, room_id, username),
        )
        db.commit()
        db.close()

    def test_heartbeat_removes_stale_owner_and_transfers_ownership(self):
        room_id = self.create_room()
        self.login('bob')
        self.assertEqual(self.client.post('/api/v1/rooms/%s/join' % room_id).status_code, 200)
        self.age_member(room_id, 'alice')

        response = self.client.post('/api/v1/rooms/%s/heartbeat' % room_id)
        self.assertEqual(response.status_code, 200)
        snapshot = response.get_json()
        self.assertEqual(snapshot['room']['owner_username'], 'bob')
        self.assertEqual([m['username'] for m in snapshot['members']], ['bob'])
        self.assertEqual(snapshot['members'][0]['role'], 'owner')

    def test_cleanup_can_delete_room_after_all_members_expire(self):
        room_id = self.create_room()
        self.age_member(room_id, 'alice')
        response = self.client.post('/api/v1/rooms/%s/cleanup' % room_id)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()['room_deleted'])
        self.assertEqual(self.client.get('/api/v1/rooms/%s' % room_id).status_code, 404)

    def test_websocket_initial_snapshot_invalid_json_and_heartbeat(self):
        room_id = self.create_room()
        fake = FakeWebSocket(['not-json', json.dumps({'type': 'heartbeat'})])
        with self.app.test_request_context('/ws/rooms/%s' % room_id):
            from flask import session
            session['username'] = 'alice'
            with self.assertRaises(RuntimeError):
                server._room_websocket_protocol(fake, room_id, 'alice')
        self.assertEqual(fake.sent[0]['type'], 'snapshot')
        self.assertEqual(fake.sent[1], {'type': 'error', 'error': 'invalid_json'})
        self.assertEqual(fake.sent[2], {'type': 'heartbeat_ack'})

    def test_websocket_rejects_missing_session(self):
        fake = FakeWebSocket()
        with self.app.test_request_context('/ws/rooms/unknown'):
            server._room_websocket_protocol(fake, 'unknown', None)
        self.assertEqual(fake.closed, (1008, 'authentication_required'))

    def test_websocket_reports_unsupported_event_and_refreshes_snapshot(self):
        room_id = self.create_room()
        fake = FakeWebSocket([
            json.dumps({'type': 'unknown'}),
            json.dumps({'type': 'snapshot'}),
        ])
        with self.app.app_context():
            with self.assertRaises(RuntimeError):
                server._room_websocket_protocol(fake, room_id, 'alice')
        self.assertEqual(fake.sent[0]['type'], 'snapshot')
        self.assertEqual(fake.sent[1], {'type': 'error', 'error': 'unsupported_event'})
        self.assertGreaterEqual(sum(item['type'] == 'snapshot' for item in fake.sent), 2)

    def test_websocket_closes_when_room_is_deleted(self):
        room_id = self.create_room()
        fake = FakeWebSocket([])
        original_snapshot = server.room_snapshot_for_user
        calls = [0]

        def snapshot_then_close(room, username):
            calls[0] += 1
            return original_snapshot(room, username) if calls[0] == 1 else None

        server.room_snapshot_for_user = snapshot_then_close
        try:
            with self.app.app_context():
                server._room_websocket_protocol(fake, room_id, 'alice')
        finally:
            server.room_snapshot_for_user = original_snapshot
        self.assertEqual(fake.closed, (1000, 'room_closed'))


if __name__ == '__main__':
    unittest.main()
