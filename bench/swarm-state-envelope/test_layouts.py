"""Shape and byte checks for the pinned q4lite state layout (see layouts.py).

The expected numbers are the source formulas of Strata v0.2.29 restated independently,
so a change to either side shows up as a failure. Nothing here runs an engine.
"""
import unittest

import envelope
import layouts


class KvPoolTests(unittest.TestCase):
    def test_int8_per_token_budget_matches_the_design_doc(self):
        # q4_attn.cu kv_pool_bytes, int8: 2*al16(cells*hd) + 2*al16(cells*(hd/64)*2),
        # cells = max_ctx*nkv, over 10 attention layers = 1056 B/cell/layer.
        self.assertEqual(layouts.per_token_attention_bytes(kv_format='int8'), 10560)

    def test_int8_pool_bytes_per_layer(self):
        attn = layouts.AttnGeometry()
        cells = 4096 * attn.nkv
        expected = 2 * layouts.al16(cells * attn.hd) + 2 * layouts.al16(cells * (attn.hd // 64) * 2)
        self.assertEqual(layouts.kv_pool_bytes_per_layer(attn, 4096, 'int8'), expected)
        self.assertEqual(expected, 4_325_376)
        self.assertEqual(layouts.attention_kv_bytes(attn, 4096, 'int8'), 43_253_760)

    def test_fp16_is_double_and_has_no_scales(self):
        attn = layouts.AttnGeometry()
        cells = 4096 * attn.nkv
        self.assertEqual(layouts.kv_pool_bytes_per_layer(attn, 4096, 'fp16'),
                         2 * layouts.al16(cells * attn.hd * 2))
        self.assertEqual(layouts.per_token_attention_bytes(kv_format='fp16'), 20480)

    def test_fp8_uses_the_int8_geometry(self):
        attn = layouts.AttnGeometry()
        self.assertEqual(layouts.kv_pool_bytes_per_layer(attn, 8192, 'fp8'),
                         layouts.kv_pool_bytes_per_layer(attn, 8192, 'int8'))

    def test_unknown_and_unverified_formats(self):
        for fmt in layouts.REFUSED_KV_FORMATS:
            with self.assertRaises(NotImplementedError):
                layouts.kv_pool_bytes_per_layer(layouts.AttnGeometry(), 4096, fmt)
        with self.assertRaises(layouts.LayoutError):
            layouts.kv_pool_bytes_per_layer(layouts.AttnGeometry(), 4096, 'int4')


class IndexerTests(unittest.TestCase):
    def test_index_tail_and_pooled_bytes(self):
        attn = layouts.AttnGeometry()
        pages = 4096 // 4
        per_layer = (layouts.al16(3 * attn.ixd * 4) + layouts.al16(attn.ixd * 4)
                     + layouts.al16((pages + 1) * attn.ixd * 4) + 16)
        self.assertEqual(per_layer, 526_864)
        self.assertEqual(layouts.qsa_index_tail_bytes(attn, 4096), 5_268_640)

    def test_pooled_state_is_128_bytes_per_token_per_layer(self):
        attn = layouts.AttnGeometry()
        pages = 262144 // 4
        self.assertEqual(layouts.al16(pages * attn.ixd * 4) / 262144, 128.0)
        # the +1 tail page is what the source reserves beyond the last full block
        pooled = layouts.al16((pages + 1) * attn.ixd * 4)
        self.assertAlmostEqual(pooled / 262144, 128.002, places=3)

    def test_page_table_is_excluded_from_the_transferred_sections(self):
        layout = layouts.build_layout(4096, vocab=1000)
        transferred = layout.by_name('qsa_index_tail').nbytes
        self.assertNotIn(layouts.page_table_bytes(layouts.AttnGeometry(), 4096),
                         (transferred, layout.payload_bytes()))


class GdnTests(unittest.TestCase):
    def test_recurrent_and_conv_bytes(self):
        gdn = layouts.GdnGeometry()
        self.assertEqual(gdn.conv_dim(), 8192)
        self.assertEqual(layouts.gdn_recurrent_bytes(gdn), 30 * 2_097_152)
        self.assertEqual(layouts.gdn_recurrent_bytes(gdn), 62_914_560)
        self.assertEqual(layouts.conv_history_bytes(gdn), 30 * 98_304)
        self.assertEqual(layouts.conv_history_bytes(gdn), 2_949_120)

    def test_bf16_state_halves_the_recurrent_section(self):
        gdn = layouts.GdnGeometry()
        self.assertEqual(layouts.gdn_recurrent_bytes(gdn, 'bf16') * 2,
                         layouts.gdn_recurrent_bytes(gdn, 'fp32'))

    def test_prefill_contract_geometry_is_a_different_model(self):
        # docs/GDN_CONTRACT.md (v0.2.8 prefill path) audits HV 48 -> conv_dim 10240.
        # q4lite's GdnShape is HV 32 -> 8192. The two must never be merged silently.
        prefill = layouts.GdnGeometry(hv=48)
        self.assertEqual(prefill.conv_dim(), 10240)
        self.assertNotEqual(prefill.conv_dim(), layouts.GdnGeometry().conv_dim())


class LayoutTests(unittest.TestCase):
    def test_layout_sections_are_in_envelope_order(self):
        layout = layouts.build_layout(4096, vocab=1000)
        self.assertEqual(tuple(s.name for s in layout.sections), envelope.SECTIONS)

    def test_total_envelope_at_4096_without_logits(self):
        layout = layouts.build_layout(4096, vocab=None)
        self.assertEqual(layout.payload_bytes(), 114_386_080)
        self.assertAlmostEqual(layout.by_name('gdn_recurrent').nbytes / layout.payload_bytes(),
                               0.550, places=3)

    def test_digest_tracks_every_parameter_that_changes_bytes(self):
        base = layouts.build_layout(4096, vocab=1000).digest()
        self.assertEqual(base, layouts.build_layout(4096, vocab=1000).digest())
        self.assertNotEqual(base, layouts.build_layout(4096, vocab=1000, kv_format='fp16').digest())
        self.assertNotEqual(base, layouts.build_layout(8192, vocab=1000).digest())
        self.assertNotEqual(base, layouts.build_layout(4096, vocab=1000, gdn_state='bf16').digest())
        self.assertNotEqual(base, layouts.build_layout(4096, vocab=1001).digest())

    def test_max_ctx_preconditions(self):
        for bad in (4, 4097, 0, -8):
            with self.assertRaises(layouts.LayoutError):
                layouts.build_layout(bad, vocab=1000)

    def test_logits_width_may_be_left_to_the_model_header(self):
        layout = layouts.build_layout(4096, vocab=None)
        self.assertIsNone(layout.by_name('next_logits').nbytes)
        self.assertNotIn('next_logits', layout.lengths())


class SectionCheckTests(unittest.TestCase):
    def _sections(self, layout, scale=1):
        out = {}
        for name, size in layout.lengths().items():
            out[name] = bytes((i * 7) % 251 for i in range(size * scale)) if scale != 1 else bytes(size)
        out['next_logits'] = b'\x00' * 64
        return out

    def test_exact_lengths_pass(self):
        layout = layouts.build_layout(64, vocab=16)
        layout.check(self._sections(layout))

    def test_one_byte_short_or_long_is_rejected(self):
        layout = layouts.build_layout(64, vocab=16)
        good = self._sections(layout)
        for name in ('attention_kv', 'qsa_index_tail', 'gdn_recurrent', 'conv_history'):
            short = dict(good)
            short[name] = good[name][:-1]
            with self.assertRaises(layouts.LayoutError) as ctx:
                layout.check(short)
            self.assertIn(name, str(ctx.exception))
            long = dict(good)
            long[name] = good[name] + b'\x00'
            with self.assertRaises(layouts.LayoutError):
                layout.check(long)

    def test_a_frame_sized_for_another_kv_format_is_rejected(self):
        int8 = layouts.build_layout(64, vocab=16, kv_format='int8')
        fp16 = layouts.build_layout(64, vocab=16, kv_format='fp16')
        with self.assertRaises(layouts.LayoutError):
            fp16.check(self._sections(int8))

    def test_wrong_section_set_is_rejected(self):
        layout = layouts.build_layout(64, vocab=16)
        sections = self._sections(layout)
        sections.pop('conv_history')
        with self.assertRaises(layouts.LayoutError):
            layout.check(sections)
        sections = self._sections(layout)
        sections['extra'] = b''
        with self.assertRaises(layouts.LayoutError):
            layout.check(sections)


class EnvelopeIntegrationTests(unittest.TestCase):
    """Tie the layout to the v1 envelope: sized sections, digest as the contract ID."""

    SMALL = dict(attn=layouts.AttnGeometry(layers=1, hd=64, ixd=16, tail_keys=3),
                 gdn=layouts.GdnGeometry(layers=1, hv=2, S=16, hk=2))

    def test_round_trip_with_a_layout_digest_and_sized_sections(self):
        layout = layouts.build_layout(64, vocab=32, **self.SMALL)
        sections = {name: bytes((i * 13) % 253 for i in range(size))
                    for name, size in layout.lengths().items()}
        self.assertTrue(all(len(v) <= envelope.MAX_SECTION for v in sections.values()))
        state = envelope.ExpectedState(layout.digest(), 'a' * 64, 'seq-1', 64)
        frame = envelope.pack(state, sections)
        out = envelope.validate(frame, state)
        layout.check(out)
        self.assertEqual({k: bytes(v) for k, v in out.items()}, sections)

    def test_v1_caps_cannot_hold_a_real_envelope(self):
        # The v1 fixture caps are 1 MiB/section and 4 MiB/payload, for synthetic bytes.
        # The smallest real q4lite envelope (max_ctx 8, one layer group as shipped) is
        # already ~63 MiB, so a v2 needs measured limits before any real capture.
        real = layouts.build_layout(8, vocab=None)
        gdn = real.by_name('gdn_recurrent').nbytes
        self.assertGreater(gdn, envelope.MAX_SECTION)
        self.assertGreater(real.payload_bytes(), envelope.MAX_PAYLOAD)
        self.assertGreater(real.payload_bytes() / envelope.MAX_PAYLOAD, 15)


if __name__ == '__main__':
    unittest.main()
