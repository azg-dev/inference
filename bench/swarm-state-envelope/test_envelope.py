from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
import unittest

import envelope as e


STATE = e.ExpectedState('a' * 64, 'b' * 64, 'synthetic-01', 16)
PARTS = {name: bytes([i]) * (3 + i) for i, name in enumerate(e.SECTIONS, start=1)}


def rewrite(frame, edit):
    _, _, mlen, _ = e.HEADER.unpack_from(frame)
    start = e.HEADER.size + mlen
    obj = json.loads(frame[e.HEADER.size:start])
    edit(obj)
    raw = e.canonical(obj)
    return e.HEADER.pack(e.MAGIC, e.VERSION, len(raw), sha256(raw).digest()) + raw + frame[start:]


class EnvelopeTests(unittest.TestCase):
    def setUp(self):
        self.frame = e.pack(STATE, PARTS)

    def test_roundtrip_is_deterministic_readonly_and_zero_copy(self):
        self.assertEqual(e.pack(STATE, dict(reversed(list(PARTS.items())))), self.frame)
        decoded = e.validate(self.frame, STATE)
        self.assertEqual({k: bytes(v) for k, v in decoded.items()}, PARTS)
        self.assertTrue(all(v.readonly and v.obj is self.frame for v in decoded.values()))
        with self.assertRaises(TypeError):
            decoded['attention_kv'] = b'new'

    def test_v1_golden_digest(self):
        self.assertEqual(len(self.frame), 976)
        self.assertEqual(e.digest(self.frame),
                         'b63a042891178f9bd85d2a378e0f38fb5077e318e939384d9cd034feb2fe7054')

    def test_invalid_local_identity_never_starts_either_lane(self):
        with self.assertRaises(e.EnvelopeError):
            e.handoff(self.frame, replace(STATE, fed_tokens=0), self.unreachable,
                      self.unreachable, lambda: False)

    def test_fresh_interpreter_decodes_same_bytes(self):
        code = '''
import json, sys
from envelope import ExpectedState, validate
state = ExpectedState('a'*64, 'b'*64, 'synthetic-01', 16)
print(json.dumps({k: bytes(v).hex() for k, v in validate(sys.stdin.buffer.read(), state).items()}))
'''
        proc = subprocess.run([sys.executable, '-B', '-c', code], input=self.frame,
                              capture_output=True, cwd=Path(__file__).resolve().parent,
                              check=True, timeout=10)
        self.assertEqual(json.loads(proc.stdout), {k: v.hex() for k, v in PARTS.items()})

    def test_reject_every_truncation_and_trailing_data(self):
        for length in range(len(self.frame)):
            with self.subTest(length=length), self.assertRaises(e.EnvelopeError):
                e.validate(self.frame[:length], STATE)
        with self.assertRaisesRegex(e.EnvelopeError, 'trailing'):
            e.validate(self.frame + b'junk', STATE)

    def test_version_short_header_and_bounds(self):
        frames = [b'', bytearray(self.frame), b'x' * (e.MAX_FRAME + 1),
                  b'notmagic' + self.frame[8:], self.frame[:8] + struct.pack('<H', 2) + self.frame[10:],
                  self.frame[:10] + struct.pack('<I', e.MAX_MANIFEST + 1) + self.frame[14:]]
        for frame in frames:
            with self.subTest(length=len(frame)), self.assertRaises(e.EnvelopeError):
                e.validate(frame, STATE)

    def test_section_corruption_each_section_and_manifest_corruption(self):
        start = len(self.frame) - sum(map(len, PARTS.values()))
        for part in PARTS.values():
            damaged = self.frame[:start] + bytes([self.frame[start] ^ 1]) + self.frame[start + 1:]
            with self.assertRaisesRegex(e.EnvelopeError, 'checksum'):
                e.validate(damaged, STATE)
            start += len(part)
        start = e.HEADER.size
        with self.assertRaisesRegex(e.EnvelopeError, 'manifest checksum'):
            e.validate(self.frame[:start] + b'!' + self.frame[start + 1:], STATE)

    def test_mismatched_contract_prefix_sequence_positions_and_boundary(self):
        for state in (replace(STATE, contract_sha256='0' * 64), replace(STATE, prefix_sha256='0' * 64),
                      replace(STATE, sequence_id='other-agent'), replace(STATE, fed_tokens=15)):
            with self.subTest(state=state), self.assertRaises(e.EnvelopeError):
                e.validate(self.frame, state)
        for key, value in [('next_position', 15), ('boundary', 'last_token_not_fed'), ('fed_tokens', True)]:
            with self.subTest(key=key), self.assertRaisesRegex(e.EnvelopeError, key):
                e.validate(rewrite(self.frame, lambda d: d.update({key: value})), STATE)

    def test_sections_cannot_overlap_gap_reorder_duplicate_or_disappear(self):
        edits = [lambda s: s[1].update(offset=s[0]['offset']),
                 lambda s: s[1].update(offset=s[1]['offset'] + 1),
                 lambda s: s.reverse(), lambda s: s.__setitem__(1, s[0]),
                 lambda s: s.pop(), lambda s: s[0].update(length=0),
                 lambda s: s[0].update(length=True), lambda s: s[0].update(offset=False),
                 lambda s: s[0].update(length=e.MAX_SECTION + 1),
                 lambda s: s[0].update(name='unknown')]
        for i, edit in enumerate(edits):
            with self.subTest(i=i), self.assertRaises(e.EnvelopeError):
                e.validate(rewrite(self.frame, lambda d: edit(d['sections'])), STATE)

    def test_noncanonical_manifest_is_rejected_even_with_matching_digest(self):
        _, _, size, _ = e.HEADER.unpack_from(self.frame)
        start = e.HEADER.size + size
        raw = b'{"next_position":16,' + self.frame[e.HEADER.size + 1:start]
        edited = e.HEADER.pack(e.MAGIC, e.VERSION, len(raw), sha256(raw).digest()) + raw + self.frame[start:]
        with self.assertRaisesRegex(e.EnvelopeError, 'schema or encoding'):
            e.validate(edited, STATE)

    def test_pack_rejects_wrong_schema_or_size(self):
        for parts in ({}, dict(PARTS, conv_history=b''), dict(PARTS, conv_history=b'x' * (e.MAX_SECTION + 1)),
                      dict(PARTS, next_logits=bytearray(1)), dict.fromkeys(PARTS, b'x' * e.MAX_SECTION)):
            with self.assertRaises(e.EnvelopeError):
                e.pack(STATE, parts)

    def test_good_handoff_never_calls_baseline(self):
        out = e.handoff(self.frame, STATE, lambda p, c: tuple(p), self.unreachable, lambda: False)
        self.assertEqual(out, e.Outcome('handoff', e.SECTIONS))

    def unreachable(self, *args):
        self.fail('unexpected lane invocation')

    def test_rejection_and_expected_import_failure_trigger_one_fresh_prefill(self):
        for frame in (self.frame[:-1], self.frame):
            calls = []
            def prepare(parts, cancelled):
                calls.append('private prepare')
                raise e.ImportUnavailable('staging refused')
            def baseline(cancelled):
                calls.append('fresh prefill')
                return 'native state'
            outcome = e.handoff(frame, STATE, prepare, baseline, lambda: False)
            self.assertEqual(outcome.lane, 'baseline')
            self.assertEqual(outcome.value, 'native state')
            self.assertTrue(outcome.rejection)
            self.assertEqual(calls, ['private prepare', 'fresh prefill'] if frame == self.frame else ['fresh prefill'])

    def test_cancel_before_or_during_validation_invokes_neither_lane(self):
        for cancel_on in range(1, len(e.SECTIONS) + 5):
            remaining = iter(range(cancel_on))
            with self.subTest(cancel_on=cancel_on), self.assertRaises(e.Cancelled):
                e.handoff(self.frame, STATE, self.unreachable, self.unreachable,
                          lambda: next(remaining, None) in (None, cancel_on - 1))

    def test_cancel_after_private_staging_blocks_publish_and_fallback(self):
        for fail in (False, True):
            cancelled = False
            def prepare(parts, check):
                nonlocal cancelled
                cancelled = True
                if fail:
                    raise e.ImportUnavailable('not staged')
                return 'uncommitted state'
            with self.assertRaises(e.Cancelled):
                e.handoff(self.frame, STATE, prepare, self.unreachable, lambda: cancelled)

    def test_cancel_in_fallback_blocks_result(self):
        cancelled = False
        def baseline(check):
            nonlocal cancelled
            cancelled = True
            return 'uncommitted fallback'
        with self.assertRaises(e.Cancelled):
            e.handoff(self.frame[:-1], STATE, self.unreachable, baseline, lambda: cancelled)

    def test_unexpected_error_is_not_masked_by_fallback(self):
        def prepare(parts, check):
            raise TypeError('unexpected bug')
        with self.assertRaisesRegex(TypeError, 'unexpected bug'):
            e.handoff(self.frame, STATE, prepare, self.unreachable, lambda: False)


if __name__ == '__main__':
    unittest.main()
