"""Exact state geometry for one pinned engine: Strata v0.2.29 q4lite, Qwen4-35B-A3B.

Everything here is read from that tag's CUDA source, not from a run. The purpose is to
turn the CPU envelope's five opaque sections into named sections with a shape, a dtype
and a byte count, so a producer and an importer can reject a frame that does not match
the engine's own layout arithmetic instead of trusting a length field.

Source of truth (tag v0.2.29, engine/src/q4lite/):
  q4_engine.hpp   EngineOptions.kv_format 0 fp16 / 1 int8 / 2 fp8 / 3 k8v4 / 4 q4_0;
                  "the 40 layers (30 GatedDeltaNet + 10 QSA attention)";
                  state_bytes() = GDN / conv / KV / indexer state + scratch;
                  checkpoint() / restore() rewind the recurrent state, conv histories and KV.
  q4_attn.hpp     struct AttnShape {nh 16, nkv 2, hd 256, n_rot 64, ixh 4, ixd 128,
                  ixb 4, ix_budget 2048}; AttnState pools and metadata;
                  attn_state_assign_ext: max_ctx % 4 == 0, max_ctx >= 8.
  q4_attn.cu      kv_pool_bytes(): per format, al16 per array over cells = pages*nkv*4;
                  attn_kv_pool_specs(): int8/fp8 = K nkv*hd, V nkv*hd, scales nkv*(hd/64)*2 each;
                  attn_state_assign_ext(): page_table al16(pages*4), ix_tail al16(3*ixd*4),
                  ix_dead al16(ixd*4), ix_pooled al16((pages+1)*ixd*4), ix_block_pos 16 B.
  q4_gdn.hpp      struct GdnShape {hk 16, hv 32, S 128, conv_k 4};
                  conv_dim() = 2*S*hk + S*hv; gdn_state_bytes = hv*S*S*4;
                  gdn_state_bytes_bf16 = hv*S*S*2; gdn_hist_bytes = conv_dim*(conv_k-1)*4.

What this module does not claim:
  * No parity, numerics or compatibility claim. Identical layout arithmetic on two
    backends does not make two states interchangeable; the CUDA-vs-HIP comparison is
    still unrun, and a HIP build of this geometry is unverified (see below).
  * No claim that the HIP/gfx906 build produces the same bytes. Strata documents gfx906
    as a source build (STRATA_HIP_GFX906=ON, community HIP 7.14 image) that the
    maintainers cannot test; the q4lite geometry has not been built for it here.
  * The logits width comes from the pinned model's own header, not from this module.
  * k8v4, q4_0 and seal4/seal2 are refused rather than guessed: their per-head byte
    count lives in the kernels' K:: namespace (K::kv_q4_bytes_per_head,
    sealkv_per_cell_bytes), which is outside the headers audited here.
  * The prefill-path contract in docs/GDN_CONTRACT.md (audited at v0.2.8, HV 48,
    conv_dim 10240) describes a different geometry. It is not merged into these
    numbers; `q4lite_gdn` is the geometry of the model this swarm targets.
"""
import json
from dataclasses import dataclass
from hashlib import sha256

ENGINE = 'strata-0.2.29-q4lite'
MODEL = 'qwen4-35b-a3b'
SUPPORTED_KV_FORMATS = ('fp16', 'int8', 'fp8')
REFUSED_KV_FORMATS = ('k8v4', 'q4_0', 'seal4', 'seal2')

# The envelope's section order and names (envelope.SECTIONS). Kept here as data so the
# layout module can be imported without the envelope and vice versa.
SECTION_ORDER = ('attention_kv', 'qsa_index_tail', 'gdn_recurrent', 'conv_history', 'next_logits')


class LayoutError(ValueError):
    pass


def al16(n):
    """The source's 16-byte alignment for every carved array (attn_state_assign_ext)."""
    return (n + 15) // 16 * 16


@dataclass(frozen=True)
class AttnGeometry:
    """AttnShape defaults of q4lite, plus the layer count from q4_engine.hpp."""
    nh: int = 16
    nkv: int = 2
    hd: int = 256
    n_rot: int = 64
    ixh: int = 4
    ixd: int = 128
    ix_budget: int = 2048
    layers: int = 10
    tail_keys: int = 3          # AttnState::ix_tail is [kTail][ixd]

    def kv_width(self):
        return self.nkv * self.hd


@dataclass(frozen=True)
class GdnGeometry:
    """GdnShape defaults of q4lite, plus the layer count from q4_engine.hpp."""
    hk: int = 16
    hv: int = 32
    S: int = 128
    conv_k: int = 4
    layers: int = 30

    def conv_dim(self):
        return 2 * self.S * self.hk + self.S * self.hv


@dataclass(frozen=True)
class Section:
    name: str
    dtype: str
    shape: tuple
    nbytes: int | None       # None: width comes from the model header (logits)
    source: str


@dataclass(frozen=True)
class Layout:
    engine: str
    model: str
    kv_format: str
    gdn_state: str
    max_ctx: int
    vocab: int | None
    logits_rows: int
    sections: tuple

    def by_name(self, name):
        for s in self.sections:
            if s.name == name:
                return s
        raise LayoutError(f'unknown section {name!r}')

    def lengths(self):
        """name -> byte count for the sections whose size this module can derive."""
        return {s.name: s.nbytes for s in self.sections if s.nbytes is not None}

    def payload_bytes(self):
        return sum(self.lengths().values())

    def digest(self):
        """Canonical contract digest for the envelope's contract_sha256 field."""
        body = dict(
            engine=self.engine, model=self.model, kv_format=self.kv_format,
            gdn_state=self.gdn_state, max_ctx=self.max_ctx, vocab=self.vocab,
            logits_rows=self.logits_rows,
            sections=[dict(name=s.name, dtype=s.dtype, shape=list(s.shape), nbytes=s.nbytes)
                      for s in self.sections])
        canon = json.dumps(body, sort_keys=True, separators=(',', ':'), allow_nan=False)
        return sha256(canon.encode('ascii')).hexdigest()

    def check(self, sections):
        """Reject a frame whose section lengths disagree with this layout."""
        if set(sections) != set(SECTION_ORDER):
            raise LayoutError(f'wrong section set: {sorted(sections)}')
        for s in self.sections:
            if s.nbytes is None:
                if not 0 < len(sections[s.name]):
                    raise LayoutError(f'section {s.name}: empty (width must come from the model header)')
                continue
            got = len(sections[s.name])
            if got != s.nbytes:
                raise LayoutError(f'section {s.name}: expected {s.nbytes} bytes for '
                                  f'{s.dtype}{list(s.shape)}, got {got}')

    def describe(self):
        rows = [f'{self.engine} / {self.model}  kv={self.kv_format} gdn={self.gdn_state} '
                f'max_ctx={self.max_ctx} vocab={self.vocab} logits_rows={self.logits_rows}']
        for s in self.sections:
            size = 'model header' if s.nbytes is None else f'{s.nbytes:,} B'
            rows.append(f'  {s.name:16s} {s.dtype:9s} {str(list(s.shape)):34s} {size}')
        return '\n'.join(rows)


def _check_max_ctx(max_ctx):
    if type(max_ctx) is not int or max_ctx < 8 or max_ctx % 4:
        raise LayoutError('max_ctx must be an int >= 8 and a multiple of 4 (attn_state_assign_ext)')


def _check_kv_format(kv_format):
    if kv_format in REFUSED_KV_FORMATS:
        raise NotImplementedError(
            f'kv format {kv_format!r} needs the kernels\' per-head byte count '
            '(K::kv_q4_bytes_per_head / sealkv_per_cell_bytes), which is not in the '
            'audited headers; derive it before adding it here')
    if kv_format not in SUPPORTED_KV_FORMATS:
        raise LayoutError(f'unknown kv format {kv_format!r}')


def kv_pool_bytes_per_layer(attn, max_ctx, kv_format='int8'):
    """Bytes of one attention layer's K and V pools (q4_attn.cu kv_pool_bytes).

    cells = pages * nkv * 4 with pages = max_ctx / 4, i.e. nkv * max_ctx cells, and every
    array is al16-rounded over the whole pool, not per cell.
    """
    _check_kv_format(kv_format)
    _check_max_ctx(max_ctx)
    cells = (max_ctx // 4) * attn.nkv * 4
    if kv_format == 'fp16':
        return 2 * al16(cells * attn.hd * 2)
    # int8 and fp8: K int8/e4m3, V the same, plus one fp16 scale per 64 columns each.
    return 2 * al16(cells * attn.hd) + 2 * al16(cells * (attn.hd // 64) * 2)


def attention_kv_bytes(attn, max_ctx, kv_format='int8'):
    return attn.layers * kv_pool_bytes_per_layer(attn, max_ctx, kv_format)


def qsa_index_tail_bytes(attn, max_ctx):
    """The QSA indexer state that has to travel: tail keys, dead key, pooled keys, counter.

    page_table is excluded on purpose: it is the device-local page mapping (identity
    today), and the design doc keeps GPU block IDs out of the wire representation.
    """
    _check_max_ctx(max_ctx)
    pages = max_ctx // 4
    per_layer = (al16(attn.tail_keys * attn.ixd * 4)   # ix_tail   [3][ixd] fp32
                 + al16(attn.ixd * 4)                  # ix_dead   [ixd] fp32
                 + al16((pages + 1) * attn.ixd * 4)    # ix_pooled [pages+1][ixd] fp32
                 + 16)                                 # ix_block_pos [1] int32, 16 B slot
    return attn.layers * per_layer


def page_table_bytes(attn, max_ctx):
    """Device-local page table: not transferred, exposed so the exclusion is testable."""
    _check_max_ctx(max_ctx)
    return attn.layers * al16((max_ctx // 4) * 4)


def gdn_recurrent_bytes(gdn, gdn_state='fp32'):
    width = {'fp32': 4, 'bf16': 2}.get(gdn_state)
    if width is None:
        raise LayoutError(f'unknown gdn state dtype {gdn_state!r}')
    return gdn.layers * gdn.hv * gdn.S * gdn.S * width


def conv_history_bytes(gdn):
    return gdn.layers * gdn.conv_dim() * (gdn.conv_k - 1) * 4


def build_layout(max_ctx, vocab=None, kv_format='int8', gdn_state='fp32', logits_rows=1,
                 attn=None, gdn=None):
    """The five envelope sections for one sequence at one context length.

    vocab None: the next_logits width is left to the caller (the pinned model's header
    supplies it); every other section is derived here.
    """
    attn = attn or AttnGeometry()
    gdn = gdn or GdnGeometry()
    _check_max_ctx(max_ctx)
    _check_kv_format(kv_format)
    if vocab is not None and (type(vocab) is not int or vocab <= 0):
        raise LayoutError('vocab must be a positive int or None')
    if type(logits_rows) is not int or logits_rows <= 0:
        raise LayoutError('logits_rows must be a positive int')

    kv_per_layer = kv_pool_bytes_per_layer(attn, max_ctx, kv_format)
    kv_cell = kv_per_layer // attn.layers // max_ctx if kv_per_layer % (attn.layers * max_ctx) == 0 else None
    kv_dtype = 'fp16' if kv_format == 'fp16' else 'int8' if kv_format == 'int8' else 'e4m3'
    kv_extra = ('+fp16 scale per 64 cols' if kv_format != 'fp16' else '')

    sections = [
        Section('attention_kv', kv_dtype,
                (attn.layers, max_ctx, attn.nkv, attn.hd), attention_kv_bytes(attn, max_ctx, kv_format),
                'q4_attn.cu kv_pool_bytes / attn_kv_pool_specs'),
        Section('qsa_index_tail', 'fp32',
                (attn.layers, attn.tail_keys + 1, attn.ixd), qsa_index_tail_bytes(attn, max_ctx),
                'q4_attn.cu attn_state_assign_ext (ix_tail, ix_dead, ix_pooled, ix_block_pos)'),
        Section('gdn_recurrent', gdn_state,
                (gdn.layers, gdn.S, gdn.hv, gdn.S), gdn_recurrent_bytes(gdn, gdn_state),
                'q4_gdn.hpp gdn_state_bytes[_bf16]: S row i, head, column'),
        Section('conv_history', 'fp32',
                (gdn.layers, gdn.conv_dim(), gdn.conv_k - 1), conv_history_bytes(gdn),
                'q4_gdn.hpp gdn_hist_bytes: [conv_dim][conv_k-1] per layer'),
        Section('next_logits', 'fp32', (logits_rows, vocab) if vocab else (logits_rows, 'vocab'),
                None if vocab is None else logits_rows * vocab * 4,
                'q4_engine.hpp forward(n_logits): model header supplies V'),
    ]
    if kv_cell is not None:
        sections[0] = Section(sections[0].name, sections[0].dtype, sections[0].shape,
                              sections[0].nbytes, sections[0].source + f'; {kv_cell} B/cell{(" " + kv_extra) if kv_extra else ""}')
    return Layout(ENGINE, MODEL, kv_format, gdn_state, max_ctx, vocab, logits_rows, sections)


def per_token_attention_bytes(attn=None, kv_format='int8', max_ctx=4096):
    """Exact per-token attention bytes at a context where the pools divide evenly."""
    attn = attn or AttnGeometry()
    return attention_kv_bytes(attn, max_ctx, kv_format) // max_ctx
