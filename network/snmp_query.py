"""
Minimal SNMP v1/v2c client using raw UDP sockets.
No external dependencies — works on Python 3.12+.
"""

import socket
import secrets
import time
import math

PYSNMP_AVAILABLE = True   # always True — no external library needed

# ── Common OID presets ────────────────────────────────────────────────────────

COMMON_OIDS = {
    "System Description":  "1.3.6.1.2.1.1.1.0",
    "System Name":         "1.3.6.1.2.1.1.5.0",
    "System Location":     "1.3.6.1.2.1.1.6.0",
    "System Contact":      "1.3.6.1.2.1.1.4.0",
    "System Uptime":       "1.3.6.1.2.1.1.3.0",
    "Interface Count":     "1.3.6.1.2.1.2.1.0",
    "Interface Table":     "1.3.6.1.2.1.2.2",
    "ARP Table":           "1.3.6.1.2.1.4.22",
    "Routing Table":       "1.3.6.1.2.1.4.21",
    "LLDP Remote Table":   "1.0.8802.1.1.2.1.4",
}


# ── BER encoding ──────────────────────────────────────────────────────────────

def _ber_len(n):
    if n < 0x80:
        return bytes([n])
    b = []
    while n:
        b.append(n & 0xff)
        n >>= 8
    b.reverse()
    return bytes([0x80 | len(b)]) + bytes(b)


def _ber_tlv(tag, data):
    return bytes([tag]) + _ber_len(len(data)) + data


def _ber_int(n):
    if n == 0:
        return _ber_tlv(0x02, b'\x00')
    b = []
    while n > 0:
        b.append(n & 0xff)
        n >>= 8
    b.reverse()
    if b[0] & 0x80:
        b.insert(0, 0x00)
    return _ber_tlv(0x02, bytes(b))


def _ber_str(s):
    return _ber_tlv(0x04, s.encode() if isinstance(s, str) else s)


def _ber_null():
    return b'\x05\x00'


def _base128(n):
    if n == 0:
        return [0]
    b = []
    while n:
        b.append(n & 0x7f)
        n >>= 7
    b.reverse()
    for i in range(len(b) - 1):
        b[i] |= 0x80
    return b


def _oid_parts(oid_str):
    arcs = oid_str.strip().strip('.').split('.')
    if len(arcs) < 2 or any(not arc.isascii() or not arc.isdigit() for arc in arcs):
        raise ValueError("Invalid OID: enter a dotted numeric OID, such as 1.3.6.1.2.1.1.1.0")
    parts = list(map(int, arcs))
    if parts[0] > 2 or (parts[0] < 2 and parts[1] > 39):
        raise ValueError("Invalid OID: first arc must be 0, 1 or 2; second arc must be below 40 for 0 or 1")
    return tuple(parts)


def _ber_oid(oid_str):
    parts = _oid_parts(oid_str)
    enc = _base128(40 * parts[0] + parts[1])
    for p in parts[2:]:
        enc += _base128(p)
    return _ber_tlv(0x06, bytes(enc))


def _build_packet(pdu_tag, request_id, community, oid, version=1):
    if version not in (0, 1):
        raise ValueError("Unsupported SNMP version: use 0 for v1 or 1 for v2c")
    varbind  = _ber_tlv(0x30, _ber_oid(oid) + _ber_null())
    varbinds = _ber_tlv(0x30, varbind)
    pdu = _ber_tlv(pdu_tag,
                   _ber_int(request_id) +
                   _ber_int(0) +   # error-status
                   _ber_int(0) +   # error-index
                   varbinds)
    return _ber_tlv(0x30,
                    _ber_int(version) +   # 0 = SNMPv1, 1 = SNMPv2c
                    _ber_str(community) +
                    pdu)


# ── BER decoding ──────────────────────────────────────────────────────────────

def _parse_len(data, off):
    if off >= len(data):
        raise ValueError("Truncated BER length")
    first = data[off]; off += 1
    if first & 0x80 == 0:
        return first, off
    nb = first & 0x7f
    if nb == 0:
        raise ValueError("Indefinite BER lengths are not supported")
    if off + nb > len(data):
        raise ValueError("Truncated BER length")
    n = 0
    for _ in range(nb):
        n = (n << 8) | data[off]; off += 1
    return n, off


def _parse_tlv(data, off):
    if off >= len(data):
        raise ValueError("Truncated BER value")
    tag = data[off]; off += 1
    length, off = _parse_len(data, off)
    if off + length > len(data):
        raise ValueError("Truncated BER value")
    return tag, data[off:off + length], off + length


def _decode_oid(raw):
    if not raw or raw[-1] & 0x80:
        raise ValueError("Truncated BER OID")
    subidentifiers = []
    n = 0
    for b in raw:
        n = (n << 7) | (b & 0x7f)
        if b & 0x80 == 0:
            subidentifiers.append(n); n = 0
    # The first two arcs share one base-128 subidentifier; root 2 permits
    # an arbitrarily large second arc, so the first byte alone is insufficient.
    first = subidentifiers[0]
    root = min(first // 40, 2)
    parts = [root, first - 40 * root] + subidentifiers[1:]
    return '.'.join(map(str, parts))


def _decode_value(tag, raw):
    if tag == 0x02:                     # Integer
        n = int.from_bytes(raw, 'big', signed=True)
        return str(n)
    if tag == 0x04:                     # OctetString
        try:
            return raw.decode('utf-8').rstrip('\x00')
        except Exception:
            return raw.hex()
    if tag == 0x05:                     # Null
        return 'NULL'
    if tag == 0x06:                     # OID
        return _decode_oid(raw)
    if tag == 0x40:                     # IpAddress
        return '.'.join(str(b) for b in raw) if len(raw) == 4 else raw.hex()
    if tag in (0x41, 0x42, 0x46):      # Counter32 / Gauge32 / Counter64
        labels = {0x41: 'Counter32', 0x42: 'Gauge32', 0x46: 'Counter64'}
        return f"{int.from_bytes(raw, 'big')} ({labels[tag]})"
    if tag == 0x43:                     # TimeTicks
        t = int.from_bytes(raw, 'big')
        s = t // 100
        return f"{s // 86400}d {(s % 86400) // 3600}h {(s % 3600) // 60}m {s % 60}s"
    if tag in (0x80, 0x81, 0x82):      # noSuchObject / noSuchInstance / endOfMibView
        return {0x80: '(noSuchObject)', 0x81: '(noSuchInstance)',
                0x82: '(endOfMibView)'}[tag]
    return f"0x{raw.hex()} (tag={tag:#04x})"


class _UnrelatedResponse(ValueError):
    pass


class _SnmpError(ValueError):
    def __init__(self, status):
        self.status = status
        super().__init__(f"SNMP error-status {status}")


def _field(data, off, expected_tag):
    tag, value, end = _parse_tlv(data, off)
    if tag != expected_tag:
        raise ValueError("Unexpected SNMP BER field type")
    if expected_tag == 0x02 and not value:
        raise ValueError("Empty SNMP integer")
    return value, end


def _parse_response(data, request_id=None, community=None, version=None):
    """Return list of (oid_str, value_str) from a raw SNMP response."""
    msg, end = _field(data, 0, 0x30)
    if end != len(data):
        raise ValueError("Trailing data in SNMP response")
    off = 0
    wire_version, off = _field(msg, off, 0x02)
    wire_community, off = _field(msg, off, 0x04)
    pdu, end = _field(msg, off, 0xA2)
    if end != len(msg):
        raise ValueError("Trailing fields in SNMP message")
    if (version is not None and int.from_bytes(wire_version, 'big') != version
            or community is not None and wire_community != community.encode()):
        raise _UnrelatedResponse("SNMP reply does not match this request")

    poff = 0
    wire_id, poff = _field(pdu, poff, 0x02)
    if request_id is not None and int.from_bytes(wire_id, 'big', signed=True) != request_id:
        raise _UnrelatedResponse("SNMP reply does not match this request")
    err_raw, poff = _field(pdu, poff, 0x02)
    _, poff = _field(pdu, poff, 0x02)

    err = int.from_bytes(err_raw, 'big')
    if err:
        raise _SnmpError(err)

    varbinds, end = _field(pdu, poff, 0x30)
    if end != len(pdu):
        raise ValueError("Trailing fields in SNMP PDU")

    results = []
    voff = 0
    while voff < len(varbinds):
        vb, voff = _field(varbinds, voff, 0x30)
        oid_raw, inner = _field(vb, 0, 0x06)
        val_tag, val_raw, end = _parse_tlv(vb, inner)
        if end != len(vb):
            raise ValueError("Trailing fields in SNMP variable binding")
        results.append((_decode_oid(oid_raw), _decode_value(val_tag, val_raw)))
    return results


def _exchange(sock, packet, peer, request_id, community, version, timeout):
    sock.settimeout(timeout)
    sock.sendto(packet, peer)
    deadline = time.monotonic() + timeout
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise socket.timeout()
        sock.settimeout(remaining)
        data, source = sock.recvfrom(65535)
        if source != peer:
            continue
        try:
            return _parse_response(data, request_id, community, version)
        except _UnrelatedResponse:
            continue


# ── Public API ────────────────────────────────────────────────────────────────

def _validate_transport(port, timeout):
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("Port must be from 1 to 65535")
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Timeout must be a finite positive number")

def snmp_get(host, community, oid, port=161, version=1, timeout=3):
    """
    SNMP GET a single OID.  Returns (value_str, error_str).
    version is 0 for SNMPv1 or 1 for SNMPv2c.
    """
    req_id = secrets.randbits(31)
    sock = None
    try:
        _validate_transport(port, timeout)
        packet = _build_packet(0xA0, req_id, community, oid, version)
        peer = (socket.gethostbyname(host), port)
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        results = _exchange(sock, packet, peer, req_id, community, version, timeout)
        if results and _oid_parts(results[0][0]) != _oid_parts(oid):
            raise ValueError("SNMP response returned a different OID")
        return (results[0][1], None) if results else (None, "Empty response")
    except socket.timeout:
        return None, f"Timeout: no matching response from {host}:{port}"
    except Exception as exc:
        return None, str(exc)
    finally:
        if sock is not None:
            sock.close()


def snmp_walk(host, community, base_oid, port=161, version=1,
              timeout=3, row_callback=None):
    """
    SNMP WALK from base_oid using repeated GetNext requests.

    row_callback(oid_str, value_str, error_str) — error_str is None on success.
    """
    req_id  = secrets.randbits(31)
    sock    = None
    try:
        _validate_transport(port, timeout)
        base_parts = _oid_parts(base_oid)
        current_parts = base_parts
        current = '.'.join(map(str, base_parts))
        peer = (socket.gethostbyname(host), port)
        while True:
            req_id = (req_id + 1) & 0x7FFFFFFF
            packet = _build_packet(0xA1, req_id, community, current, version)
            if sock is None:
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            results = _exchange(sock, packet, peer, req_id, community, version, timeout)
            if not results:
                raise ValueError("Empty SNMP WALK response")
            oid_str, val_str = results[0]
            oid_parts = _oid_parts(oid_str)
            if oid_parts[:len(base_parts)] != base_parts:
                break
            if val_str in ('(endOfMibView)', '(noSuchObject)', '(noSuchInstance)'):
                break
            if oid_parts <= current_parts:
                raise ValueError("SNMP WALK returned a repeated or backwards OID")
            if row_callback:
                row_callback(oid_str, val_str, None)
            current = oid_str
            current_parts = oid_parts
    except socket.timeout:
        if row_callback:
            row_callback(None, None, f"Timeout: WALK incomplete at {host}:{port}")
    except _SnmpError as exc:
        # SNMPv1 uses noSuchName for the end of the MIB.
        if not (version == 0 and exc.status == 2) and row_callback:
            row_callback(None, None, str(exc))
    except Exception as exc:
        if row_callback:
            row_callback(None, None, str(exc))
    finally:
        if sock is not None:
            sock.close()
