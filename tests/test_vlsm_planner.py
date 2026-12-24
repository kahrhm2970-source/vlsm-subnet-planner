import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vlsm_planner import plan_vlsm, smallest_prefix


class SmallestPrefixTests(unittest.TestCase):
    def test_common_sizes(self):
        self.assertEqual(smallest_prefix(1), 30)
        self.assertEqual(smallest_prefix(2), 30)
        self.assertEqual(smallest_prefix(14), 28)
        self.assertEqual(smallest_prefix(15), 27)
        self.assertEqual(smallest_prefix(62), 26)
        self.assertEqual(smallest_prefix(63), 25)

    def test_rejects_zero_hosts(self):
        with self.assertRaises(ValueError):
            smallest_prefix(0)


class PlanTests(unittest.TestCase):
    def test_allocates_largest_first_without_overlap(self):
        result = plan_vlsm(
            "192.168.10.0/24",
            [("CCTV", 40), ("Office", 90), ("Printers", 12), ("Guest-WiFi", 25)],
        )
        self.assertEqual([item.name for item in result],
                         ["Office", "CCTV", "Guest-WiFi", "Printers"])
        self.assertEqual(result[0].network, "192.168.10.0/25")
        self.assertEqual(result[1].network, "192.168.10.128/26")
        self.assertEqual(result[2].network, "192.168.10.192/27")
        self.assertEqual(result[3].network, "192.168.10.224/28")

    def test_reports_range_gateway_and_spare(self):
        (item,) = plan_vlsm("10.0.0.0/24", [("Servers", 20)])
        self.assertEqual(item.first_usable, "10.0.0.1")
        self.assertEqual(item.last_usable, "10.0.0.30")
        self.assertEqual(item.broadcast, "10.0.0.31")
        self.assertEqual(item.gateway_suggestion, "10.0.0.1")
        self.assertEqual(item.usable_hosts, 30)
        self.assertEqual(item.spare_hosts, 10)

    def test_exact_fit(self):
        result = plan_vlsm("172.16.0.0/30", [("Link", 2)])
        self.assertEqual(result[0].network, "172.16.0.0/30")
        self.assertEqual(result[0].spare_hosts, 0)

    def test_too_small_base_raises(self):
        with self.assertRaises(ValueError):
            plan_vlsm("192.168.1.0/28", [("Office", 50)])

    def test_duplicate_names_raise(self):
        with self.assertRaises(ValueError):
            plan_vlsm("192.168.1.0/24", [("Office", 10), ("Office", 5)])

    def test_host_bits_in_base_raise(self):
        with self.assertRaises(ValueError):
            plan_vlsm("192.168.1.10/24", [("Office", 10)])


if __name__ == "__main__":
    unittest.main()
