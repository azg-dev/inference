import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import probe


class Evidence(unittest.TestCase):
    def setUp(self):
        label = 'glimmer-basalt-5090'
        arm = probe.ARMS[label]
        self.profile = dict(arm=label, revision=arm['revision'], binary_sha256='a' * 64,
                            target_sha256=arm['target_sha256'], draft_sha256=None, gpu=arm['gpu'], os=arm['os'],
                            rig_id='fixture-rig', settings_id='b' * 64, local_preflight_passed=True,
                            effective_context=16384, slots=1, draft='off', model_id=arm['reported_api_model'])
        self.prompt, truth = probe.fixture(200, 708)
        self.oracle = dict(prompt_sha256=probe.hash_text(self.prompt), truth=truth)
        self.receipt = dict(profile=self.profile, stage='smoke', prompt_sha256=self.oracle['prompt_sha256'],
                            finish='stop', answer=json.dumps(truth), usage=dict(prompt_tokens=9200,
                                completion_tokens=60, prompt_tokens_details={'cached_tokens': 0}))
        self.fit = dict(receipt_id=probe.rid(self.receipt), one_gpu_verified=True, no_swap_or_disk_paging=True,
                        expected_placement=True, complete_telemetry=True, min_vram_free_mib=1550,
                        evidence_ref='synthetic test evidence')

    def test_clean_receipt(self):
        probe.grade(self.receipt, self.oracle, self.fit)

    def test_wrong_visible_answer(self):
        self.receipt['answer'] = self.receipt['answer'].replace('total_units', 'wrong')
        self.fit['receipt_id'] = probe.rid(self.receipt)
        with self.assertRaisesRegex(ValueError, 'visible task'):
            probe.grade(self.receipt, self.oracle, self.fit)

    def test_warm_is_not_cold(self):
        self.receipt['usage']['prompt_tokens_details']['cached_tokens'] = 2
        with self.assertRaisesRegex(ValueError, 'cold-prefix'):
            probe.grade(self.receipt, self.oracle, self.fit)

    def test_unknown_cache_is_not_cold(self):
        del self.receipt['usage']['prompt_tokens_details']
        with self.assertRaisesRegex(ValueError, 'cold-prefix'):
            probe.grade(self.receipt, self.oracle, self.fit)

    def test_context_reservation_is_not_occupancy(self):
        self.receipt['profile']['effective_context'] = 262144
        self.receipt['stage'] = 'long'
        with self.assertRaisesRegex(ValueError, 'occupancy'):
            probe.grade(self.receipt, self.oracle, self.fit)

    def test_fit_bound_and_room(self):
        for field, value in [('receipt_id', 'old'), ('expected_placement', False), ('min_vram_free_mib', 1023)]:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'fit telemetry'):
                probe.grade(self.receipt, self.oracle, {**self.fit, field: value})

    def test_pyro_held_without_a_network_call(self):
        with tempfile.TemporaryDirectory() as td, patch('probe.http.client.HTTPConnection') as connect:
            p = Path(td) / 'profile.json'
            probe.save(p, {'arm': 'nano-pyroclast-xtx'})
            with self.assertRaisesRegex(ValueError, 'disabled'):
                probe.run(SimpleNamespace(profile=p))
            connect.assert_not_called()

    def test_long_without_matching_smoke_does_not_connect(self):
        with tempfile.TemporaryDirectory() as td, patch('probe.http.client.HTTPConnection') as connect:
            p = Path(td) / 'profile.json'
            probe.save(p, {**self.profile, 'effective_context': 262144})
            with self.assertRaisesRegex(ValueError, 'prior smoke'):
                probe.run(SimpleNamespace(profile=p, stage='long', out=Path(td) / 'out', smoke=None))
            connect.assert_not_called()

    def test_native_draft_needs_own_pin(self):
        with self.assertRaisesRegex(ValueError, 'pins'):
            probe.checked_profile(self.profile['arm'], {**self.profile, 'draft': 'native'})

    def test_fixture_deterministic_and_three_facts(self):
        self.assertEqual(probe.fixture(200, 708), (self.prompt, self.oracle['truth']))
        self.assertEqual(set(self.oracle['truth']), {'early', 'middle', 'late'})
        self.assertNotEqual(probe.fixture(200, 709)[0], self.prompt)

    def test_mock_probe_and_controls(self):
        def response(data):
            r = io.BytesIO(data)
            r.status = 200
            return r
        with tempfile.TemporaryDirectory() as td, patch('probe.http.client.HTTPConnection') as connect:
            p = Path(td)
            probe.save(p / 'profile', self.profile)
            (p / 'prompt').write_text(self.prompt)
            model = self.profile['model_id']
            samples = [dict(model=model, choices=[{'delta': {'content': self.receipt['answer']}, 'finish_reason': 'stop'}]),
                       dict(model=model, choices=[], usage=self.receipt['usage'])]
            stream = b''.join(('data: ' + json.dumps(item) + '\n').encode() for item in samples) + b'data: [DONE]\n'
            models = json.dumps({'data': [{'id': model}]}).encode()
            connect.return_value.getresponse.side_effect = [response(models), response(stream)]
            args = SimpleNamespace(profile=p / 'profile', stage='smoke', prompt=p / 'prompt', out=p / 'out',
                                   port=18162, key_file=None)
            probe.run(args)
            self.assertEqual(connect.call_args.args[0], '127.0.0.1')
            calls = connect.return_value.request.call_args_list
            self.assertEqual([c.args[1] for c in calls], ['/v1/models', '/v1/chat/completions'])
            sent = json.loads(calls[-1].args[2])
            self.assertNotIn('tools', sent)
            self.assertFalse(sent['cache_prompt'])
            self.assertEqual(probe.read(args.out)['answer'], self.receipt['answer'])


class Stream(unittest.TestCase):
    def test_reject_tools_and_truncation(self):
        rows = [b'data: {"choices":[{"delta":{"tool_calls":[{}]}}]}\n']
        with self.assertRaisesRegex(ValueError, 'unexpected tool'):
            probe.sse(rows, 0, 'mock')
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            probe.sse([], 0, 'mock')

    def test_reasoning_is_not_visible(self):
        rows = [b'data: {"choices":[{"delta":{"reasoning_content":"scratch"}}]}\n',
                b'data: {"choices":[{"delta":{"content":"ok"},"finish_reason":"stop"}],"usage":{"prompt_tokens":9000}}\n',
                b'data: [DONE]\n']
        r = probe.sse(rows, 1, 'mock', iter([2, 3, 4]).__next__)
        self.assertEqual((r['answer'], r['generated_ttft_s'], r['visible_ttft_s']), ('ok', 1, 2))
