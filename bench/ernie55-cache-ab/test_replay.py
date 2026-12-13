import unittest
from pathlib import Path
from replay import evaluate, read_trace


class ReplayTest(unittest.TestCase):
    def setUp(self):
        here = Path(__file__).parent
        self.c = read_trace(here / 'calibration.csv', 2, 3)
        self.h = read_trace(here / 'heldout.csv', 2, 3)

    def test_equal_bytes_different_routes(self):
        r = evaluate(self.c, self.h, 2, 3, 1, 2, 32)
        self.assertEqual(r['peer_bytes'], 64)
        self.assertEqual(r['uniform']['lookups'], dict(primary=54, peer=24, neither=19))
        self.assertEqual(r['calibrated']['lookups'], dict(primary=54, peer=40, neither=3))
        for policy in ('uniform', 'calibrated'):
            self.assertEqual(sum(x['peer_slots'] for x in r[policy]['per_layer']), 2)

    def test_quality_can_get_worse_on_shift(self):
        self.h[2][1] = 100
        r = evaluate(self.c, self.h, 2, 3, 1, 2, 32)
        self.assertGreater(r['calibrated']['lookups']['neither'], r['uniform']['lookups']['neither'])

    def test_capacity_edges(self):
        for n in (0, 1, 4):
            r = evaluate(self.c, self.h, 2, 3, 1, n, 32)
            for k in ('uniform', 'calibrated'):
                self.assertEqual(sum(row['peer_slots'] for row in r[k]['per_layer']), n)
        with self.assertRaises(ValueError):
            evaluate(self.c, self.h, 2, 3, 1, 5, 32)


if __name__ == '__main__':
    unittest.main()
