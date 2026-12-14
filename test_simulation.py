import unittest

import simulation as s

D = s.Distribution


def dists():
    return (D("ia", [1, 2, 3, 4], ["0.25", "0.4", "0.2", "0.15"]),
            D("st", [2, 3, 4, 5], ["0.3", "0.28", "0.25", "0.17"]))


class Tests(unittest.TestCase):
    def test_digit_table(self):
        d = D("x", [1, 2, 3], ["0.2", "0.3", "0.5"])
        self.assertEqual([r[3] for r in d.table()[2]], ["01 - 20", "21 - 50", "51 - 00"])
        self.assertEqual((d.lookup(20), d.lookup(21), d.lookup(100)), (1, 2, 3))
        self.assertEqual(D("e", list(range(8))).digits, 3)
        self.assertEqual(D("t", [1, 2, 3]).bounds[-1], 10000)
        self.assertEqual(D("z", [1, 2], ["1", "0"]).table()[2][1][3], "-")

    def test_validation(self):
        for probs in (["0.5", "0.4"], ["0.7", "0.4"], ["-0.1", "1.1"], ["a", "1"], ["1/0", "1"], ["1"]):
            with self.assertRaises(s.InputError):
                D("x", [1, 2], probs)
        D("ok", [1, 2, 3], ["1/3", "1/3", "1/3"])

    def test_queues(self):
        ia, st = dists()
        for seed in range(200):
            for k in (1, 2, 4):
                rec, free, busy, served = s.multi_server(60, ia, [st] * k, seed)
                self.assertEqual(sum(served), 60)
                for r in rec:
                    self.assertEqual(r["wait"], r["begin"] - r["arrival"])
                    self.assertEqual(r["end"], r["begin"] + r["st"])
                    self.assertGreaterEqual(r["wait"], 0)
                for j in range(k):
                    mine = [r for r in rec if r["server"] == j]
                    for a, b in zip(mine, mine[1:]):
                        self.assertGreaterEqual(b["begin"], a["end"])

    def test_single_server_by_hand(self):
        r = s.simulate_single_server(3, D("a", [2]), D("s", [3]), 1)
        self.assertEqual([row[7] for row in r.rows], [0, 1, 2])
        self.assertEqual(dict(r.measures)["Server utilization"], 1.0)

    def test_inventory_conservation(self):
        dem, lead = D("d", [0, 1, 2, 3, 4]), D("l", [0, 2, 7], ["0.3", "0.4", "0.3"])
        for seed in range(200):
            r = s.simulate_inventory(60, 11, 5, 3, 8, 2, dem, lead, 1, 2, 10, seed)
            inv, back = 3, 0
            for row in r.rows:
                received, begin, demand, end, backlog = row[3], row[4], row[6], row[7], row[9]
                self.assertEqual(end - backlog, inv - back + received - demand)
                self.assertTrue(end >= 0 and backlog >= 0 and not (end and backlog))
                self.assertEqual(begin - end, demand - row[8])
                inv, back = end, backlog
            self.assertEqual(r.rows[2][3], 8)

    def test_newspaper_by_hand(self):
        types = D("t", ["Good"])
        r = s.simulate_newspaper(1, 70, .33, .5, .05, .17, types, {"Good": D("d", [60])}, 1)
        self.assertAlmostEqual(r.rows[0][-1], 30 - 23.1 + .5)
        r = s.simulate_newspaper(1, 70, .33, .5, .05, .17, types, {"Good": D("d", [90])}, 1)
        self.assertAlmostEqual(r.rows[0][-1], 35 - 23.1 - 3.4)

    def test_events_by_hand(self):
        r = s.simulate_event_scheduling(20, D("a", [4]), D("s", [6]))
        m = dict(r.measures)
        self.assertEqual((m["Total arrivals"], m["Total departures"]), (6, 3))
        self.assertEqual(m["Server utilization"], 1.0)
        self.assertEqual(r.rows[-1][8], 2 + 4 + 6 + 4)

    def test_events_invariants(self):
        ia, st = dists()
        for seed in range(200):
            r = s.simulate_event_scheduling(100, ia, st, 1 + seed % 3, seed)
            m = dict(r.measures)
            self.assertEqual(m["Total arrivals"], m["Total departures"] + m["Customers still in system at end"])
            self.assertLessEqual(m["Server utilization"], 1)
            clocks = [x[0] for x in r.rows]
            self.assertEqual(clocks, sorted(clocks))


if __name__ == "__main__":
    unittest.main()
