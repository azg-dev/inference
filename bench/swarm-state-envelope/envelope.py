"""Small CPU fixture for validating a staged state handoff. No engine bindings."""
import json
import re
import struct
from dataclasses import dataclass
from hashlib import sha256
from types import MappingProxyType
from typing import Mapping

MAGIC = b'SWARMCPU'
VERSION = 1
HEADER = struct.Struct('<8sHI32s')  # magic, version, manifest length, manifest SHA-256
MAX_MANIFEST = 4096
MAX_SECTION = 1024 * 1024
MAX_PAYLOAD = 4 * 1024 * 1024
MAX_FRAME = HEADER.size + MAX_MANIFEST + MAX_PAYLOAD
SECTIONS = ('attention_kv', 'qsa_index_tail', 'gdn_recurrent', 'conv_history', 'next_logits')
HEX = re.compile('[0-9a-f]{64}')
LABEL = re.compile('[A-Za-z0-9_.-]{1,96}')


class EnvelopeError(ValueError):
    pass


class ImportUnavailable(RuntimeError):
    """Expected staging failure for which a fresh baseline prefill is appropriate."""


class Cancelled(RuntimeError):
    pass


@dataclass(frozen=True)
class ExpectedState:
    # The engine contract ID stands for an external, agreed geometry/encoding record.
    # In this fixture it is only a synthetic identifier; it says nothing about a GPU.
    contract_sha256: str
    prefix_sha256: str
    sequence_id: str
    fed_tokens: int

    def manifest_fields(self):
        if not all(type(s) is str and HEX.fullmatch(s)
                   for s in (self.contract_sha256, self.prefix_sha256)):
            raise EnvelopeError('invalid contract or prefix digest')
        if type(self.sequence_id) is not str or not LABEL.fullmatch(self.sequence_id):
            raise EnvelopeError('invalid sequence id')
        if type(self.fed_tokens) is not int or not 0 < self.fed_tokens < (1 << 63):
            raise EnvelopeError('invalid fed-token count')
        return dict(contract_sha256=self.contract_sha256, prefix_sha256=self.prefix_sha256,
                    sequence_id=self.sequence_id, fed_tokens=self.fed_tokens,
                    next_position=self.fed_tokens, boundary='fully_fed_with_next_logits')


def canonical(obj):
    return json.dumps(obj, ensure_ascii=True, sort_keys=True, separators=(',', ':'),
                      allow_nan=False).encode('ascii')


def digest(value):
    return sha256(value).hexdigest()


def pack(state: ExpectedState, sections: Mapping[str, bytes]) -> bytes:
    fields = state.manifest_fields()
    if set(sections) != set(SECTIONS):
        raise EnvelopeError('wrong section set')
    offset, table, payload = 0, [], []
    for name in SECTIONS:
        part = sections[name]
        if type(part) is not bytes or not 0 < len(part) <= MAX_SECTION:
            raise EnvelopeError('invalid section size or type')
        if offset + len(part) > MAX_PAYLOAD:
            raise EnvelopeError('payload limit')
        table.append(dict(name=name, offset=offset, length=len(part), sha256=digest(part)))
        payload.append(part)
        offset += len(part)
    manifest = canonical(dict(fields, sections=table))
    if len(manifest) > MAX_MANIFEST:
        raise EnvelopeError('manifest limit')
    return HEADER.pack(MAGIC, VERSION, len(manifest), sha256(manifest).digest()) + manifest + b''.join(payload)


def check_cancel(is_cancelled):
    if is_cancelled():
        raise Cancelled('request cancelled')


def validate(frame: bytes, state: ExpectedState, is_cancelled=lambda: False):
    check_cancel(is_cancelled)
    fields = state.manifest_fields()
    if type(frame) is not bytes or not HEADER.size <= len(frame) <= MAX_FRAME:
        raise EnvelopeError('frame size or type')
    magic, version, mlen, mhash = HEADER.unpack_from(frame)
    if magic != MAGIC or version != VERSION:
        raise EnvelopeError('unknown magic or version')
    start = HEADER.size + mlen
    if not 0 < mlen <= MAX_MANIFEST or start > len(frame) or len(frame) - start > MAX_PAYLOAD:
        raise EnvelopeError('invalid manifest or payload length')
    manifest = frame[HEADER.size:start]
    if sha256(manifest).digest() != mhash:
        raise EnvelopeError('manifest checksum')
    try:
        obj = json.loads(manifest.decode('ascii'))
        serialized = canonical(obj)
    except (ValueError, RecursionError) as exc:
        raise EnvelopeError('invalid manifest JSON') from exc
    if type(obj) is not dict or set(obj) != set(fields) | {'sections'} or serialized != manifest:
        raise EnvelopeError('invalid manifest schema or encoding')
    for key, value in fields.items():
        if type(obj[key]) is not type(value) or obj[key] != value:
            raise EnvelopeError(f'wrong {key}')
    table = obj['sections']
    if type(table) is not list or len(table) != len(SECTIONS):
        raise EnvelopeError('wrong section count')
    offset, result = 0, {}
    payload = memoryview(frame)[start:]
    for name, entry in zip(SECTIONS, table):
        check_cancel(is_cancelled)
        if type(entry) is not dict or set(entry) != {'name', 'offset', 'length', 'sha256'}:
            raise EnvelopeError('bad section descriptor')
        size = entry['length']
        if (entry['name'] != name or type(entry['offset']) is not int or entry['offset'] != offset
                or type(size) is not int or not 0 < size <= MAX_SECTION or offset + size > len(payload)):
            raise EnvelopeError('invalid section name, offset or length')
        view = payload[offset:offset + size]
        if digest(view) != entry['sha256']:
            raise EnvelopeError(f'bad {name} checksum')
        result[name] = view
        offset += size
    if offset != len(payload):
        raise EnvelopeError('unexpected trailing data')
    check_cancel(is_cancelled)
    return MappingProxyType(result)


@dataclass(frozen=True)
class Outcome:
    lane: str
    value: object
    rejection: str | None = None


def handoff(frame, expected_state, prepare, baseline_prefill, is_cancelled):
    """Synchronous fixture: callbacks only prepare private CPU objects and return them.

    The returned Outcome is the only visible selection. There is no resident state
    to roll back here. A production router needs an atomic cancel-or-publish gate.
    """
    check_cancel(is_cancelled)
    expected_state.manifest_fields()  # A bad local admission record is not a transport failure.
    try:
        sections = validate(frame, expected_state, is_cancelled)
        check_cancel(is_cancelled)
        prepared = prepare(sections, is_cancelled)
    except (EnvelopeError, ImportUnavailable) as exc:
        check_cancel(is_cancelled)
        result = baseline_prefill(is_cancelled)
        check_cancel(is_cancelled)
        return Outcome('baseline', result, str(exc))
    check_cancel(is_cancelled)
    return Outcome('handoff', prepared)
