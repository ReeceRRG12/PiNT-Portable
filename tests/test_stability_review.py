"""Offline regressions from the complete stability review, 25 October 2026."""
import csv
import socket
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

from gui.arp_tab import ArpTab
from gui.mdns_tab import MdnsTab
from gui.snmp_tab import SnmpTab
from network import mdns_scanner, port_scanner, snmp_query


def snmp_response(request_id=1, version=1, community="public", pdu_tag=0xA2,
                  oid="1.3.6.1.2.1.1.1.0", error=0):
    tlv = snmp_query._ber_tlv
    vb = tlv(0x30, snmp_query._ber_oid(oid) + snmp_query._ber_str("value"))
    pdu = tlv(pdu_tag, snmp_query._ber_int(request_id) + snmp_query._ber_int(error) +
              snmp_query._ber_int(0) + tlv(0x30, vb))
    return tlv(0x30, snmp_query._ber_int(version) + snmp_query._ber_str(community) + pdu)


class SnmpStabilityTests(unittest.TestCase):
    def test_get_ignores_unrelated_responses_until_matching_reply(self):
        sock = Mock()
        sock.recvfrom.side_effect = [
            (snmp_response(), ("192.0.2.99", 161)),
            (snmp_response(request_id=99), ("192.0.2.1", 161)),
            (snmp_response(community="other"), ("192.0.2.1", 161)),
            (snmp_response(version=0), ("192.0.2.1", 161)),
            (snmp_response(), ("192.0.2.1", 161)),
        ]
        with patch.object(snmp_query.socket, "socket", return_value=sock), patch.object(
                snmp_query, "secrets", SimpleNamespace(randbits=lambda bits: 1), create=True):
            value, error = snmp_query.snmp_get("192.0.2.1", "public", "1.3.6.1.2.1.1.1.0")
        self.assertEqual((value, error), ("value", None))
        self.assertEqual(sock.recvfrom.call_count, 5)
        sock.close.assert_called_once()

    def test_response_requires_response_pdu_and_complete_message(self):
        for packet in (snmp_response(pdu_tag=0xA0), snmp_response() + b"\x00"):
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                snmp_query._parse_response(packet)

    def test_get_rejects_a_different_oid(self):
        sock = Mock()
        sock.recvfrom.return_value = (snmp_response(oid="1.3.6.1.2.1.1.5.0"), ("192.0.2.1", 161))
        with patch.object(snmp_query.socket, "socket", return_value=sock), patch.object(
                snmp_query, "secrets", SimpleNamespace(randbits=lambda bits: 1), create=True):
            value, error = snmp_query.snmp_get("192.0.2.1", "public", "1.3.6.1.2.1.1.1.0")
        self.assertIsNone(value)
        self.assertIn("OID", error)

    def test_walk_timeout_is_reported(self):
        sock = Mock()
        sock.recvfrom.side_effect = socket.timeout()
        rows = []
        with patch.object(snmp_query.socket, "socket", return_value=sock):
            snmp_query.snmp_walk("192.0.2.1", "public", "1.3.6.1",
                                 row_callback=lambda *row: rows.append(row))
        self.assertEqual(len(rows), 1)
        self.assertIn("Timeout", rows[0][2])

    def test_walk_ui_preserves_partial_rows_and_reports_error(self):
        tab = SnmpTab.__new__(SnmpTab)
        tab._root, tab._progress, tab._tree = Mock(), Mock(), Mock()
        tab._status, tab._query_btn, tab._copy_btn, tab._detail = Mock(), Mock(), Mock(), Mock()
        tab._root.after.side_effect = lambda delay, callback, *args: callback(*args)
        def walk(*args, **kwargs):
            kwargs["row_callback"]("1.3.6.1.1", "value", None)
            kwargs["row_callback"](None, None, "Timeout")
        with patch.object(snmp_query, "snmp_walk", side_effect=walk):
            tab._run_query("192.0.2.1", "public", "1.3.6.1", 161, 1, "WALK")
        self.assertEqual(tab._results, [("1.3.6.1.1", "value")])
        self.assertIn("incomplete", tab._status.configure.call_args.kwargs["text"].lower())
        self.assertIn("Timeout", tab._detail.configure.call_args.kwargs["text"])
        tab._query_btn.configure.assert_called_with(state="normal")


class MdnsStabilityTests(unittest.TestCase):
    def test_queries_use_selected_adapter_and_close_socket_on_failure(self):
        sock = MagicMock()
        sock.__enter__.return_value = sock
        sock.sendto.side_effect = OSError("fixture send failure")
        with patch.object(mdns_scanner, "get_if_addr", return_value="192.0.2.2", create=True), patch.object(
                mdns_scanner.socket, "socket", return_value=sock):
            with self.assertRaises(OSError):
                mdns_scanner.send_mdns_queries(["_ipp._tcp.local"], iface="en9")
        sock.bind.assert_called_once_with(("192.0.2.2", 0))
        sock.setsockopt.assert_any_call(socket.IPPROTO_IP, socket.IP_MULTICAST_IF,
                                      socket.inet_aton("192.0.2.2"))
        sock.__exit__.assert_called_once()

    def test_service_ptrs_in_additional_section_are_discovered_case_insensitively(self):
        from scapy.all import DNS, DNSRR, IP, UDP
        packet = IP(src="192.0.2.10") / UDP(sport=5353, dport=5353) / DNS(
            qr=1, ar=[DNSRR(rrname="_IPP._TCP.LOCAL.", type="PTR",
                            rdata="Printer._ipp._tcp.local.")])
        devices = []
        with patch.object(mdns_scanner.threading, "Thread"), patch.object(
                mdns_scanner, "sniff", side_effect=lambda **kw: kw["prn"](packet)):
            mdns_scanner.scan_mdns(devices.extend)
        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0]["friendly"], "Printer")
        self.assertTrue(devices[0]["simple"])

    def test_mdns_csv_neutralises_spreadsheet_formulas(self):
        tab = MdnsTab.__new__(MdnsTab)
        tab.status = Mock()
        tab._results = [{"friendly": "=1+1", "type": "+SUM(1,2)",
                         "ip": "192.0.2.1", "raw": "\t=1+1"}]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "mdns.csv"
            with patch("gui.mdns_tab.filedialog.asksaveasfilename", return_value=str(path)):
                tab._export_csv()
            with path.open(newline="", encoding="utf-8") as stream:
                rows = list(csv.reader(stream))
        self.assertEqual(rows[1], ["'=1+1", "'+SUM(1,2)", "192.0.2.1", "'\t=1+1"])


class AdapterAndSocketStabilityTests(unittest.TestCase):
    def test_arp_subnet_follows_adapter_changes_but_preserves_manual_value(self):
        tab = ArpTab.__new__(ArpTab)
        tab._detected_subnet = "192.0.2.0/24"
        tab._subnet_var = Mock()
        tab._subnet_var.get.return_value = tab._detected_subnet
        with patch.object(tab, "_detect_subnet", return_value="198.51.100.0/24"):
            tab.on_interface_changed()
        tab._subnet_var.set.assert_called_once_with("198.51.100.0/24")
        tab._subnet_var.reset_mock()
        tab._subnet_var.get.return_value = "203.0.113.0/28"
        with patch.object(tab, "_detect_subnet", return_value="192.0.2.0/24"):
            tab.on_interface_changed()
        tab._subnet_var.set.assert_not_called()

    def test_invalid_timeouts_fail_before_creating_workers(self):
        for timeout in (float("inf"), float("nan"), 0, -1):
            with self.subTest(timeout=timeout), patch.object(
                    port_scanner, "ThreadPoolExecutor", side_effect=AssertionError("Workers started")) as workers:
                with self.assertRaises(ValueError):
                    port_scanner.scan_ports("192.0.2.1", [80], timeout=timeout)
                workers.assert_not_called()

    def test_socket_resource_failure_is_not_reported_as_closed_port(self):
        with patch.object(port_scanner.socket, "gethostbyname", return_value="192.0.2.1"), patch.object(
                port_scanner.socket, "socket", side_effect=OSError("Too many open files")):
            with self.assertRaisesRegex(OSError, "Too many open files"):
                port_scanner.scan_ports("192.0.2.1", [80])


class FinalReviewRegressions(unittest.TestCase):
    def test_unicode_numeric_device_names_sort_without_error(self):
        from gui.widgets import _sort_key
        values = ["²", "Switch²", "Switch10", "Switch2", "٣"]
        self.assertEqual(sorted(values, key=_sort_key), ["٣", "Switch2", "Switch10", "Switch²", "²"])

    def test_stale_monitor_callback_cannot_update_or_schedule_after_restart(self):
        from gui.monitor_tab import MonitorTab
        tab = MonitorTab.__new__(MonitorTab)
        tab._running, tab._generation = True, 3
        tab._root = Mock()
        tab._link_status_dot = Mock()
        tab._refresh_ui(1000, "Full", True, (0, 0, 0, 0), 1)
        tab._root.after.assert_not_called()
        tab._link_status_dot.configure.assert_not_called()

    def test_snmp_v1_end_of_mib_is_normal_but_v2_errors_are_reported(self):
        for version in (0, 1):
            sock, rows = Mock(), []
            sock.recvfrom.return_value = (snmp_response(version=version, error=2), ("192.0.2.1", 161))
            with self.subTest(version=version), patch.object(snmp_query.socket, "socket", return_value=sock), patch.object(
                    snmp_query, "secrets", SimpleNamespace(randbits=lambda bits: 0), create=True):
                snmp_query.snmp_walk("192.0.2.1", "public", "1.3.6.1", version=version,
                                     row_callback=lambda *row: rows.append(row))
            if version == 0:
                self.assertEqual(rows, [])
            else:
                self.assertIn("error-status 2", rows[0][2])
            sock.close.assert_called_once()

    def test_snmp_transport_validation_prevents_socket_creation(self):
        for kwargs in ({"port": 0}, {"port": 65536}, {"timeout": float("inf")}, {"timeout": 0}):
            with self.subTest(kwargs=kwargs), patch.object(snmp_query.socket, "socket") as factory:
                value, error = snmp_query.snmp_get("192.0.2.1", "public", "1.3.6.1", **kwargs)
            self.assertIsNone(value)
            self.assertTrue(error)
            factory.assert_not_called()

    def test_mdns_send_failure_reports_error_instead_of_empty_success(self):
        done, error = Mock(), Mock()
        worker = Mock(ident=None)
        event = Mock()
        event.wait.return_value = False
        def make_thread(**kwargs):
            worker.start.side_effect = kwargs["target"]
            return worker
        with patch.object(mdns_scanner.threading, "Event", return_value=event), patch.object(
                mdns_scanner.threading, "Thread", side_effect=make_thread), patch.object(
                mdns_scanner, "sniff"), patch.object(
                mdns_scanner, "send_mdns_queries", side_effect=OSError("send failed")) as send:
            mdns_scanner.scan_mdns(done, iface="en9", error_callback=error)
        done.assert_not_called()
        self.assertIn("send failed", error.call_args.args[0])
        send.assert_called_once()
        self.assertEqual(send.call_args.kwargs["iface"], "en9")


if __name__ == "__main__":
    unittest.main()
