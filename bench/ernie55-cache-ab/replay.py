#!/usr/bin/env python3
"""Offline static peer-residency replay; route counts, never timing."""
import argparse
from collections import Counter, defaultdict
import csv
import heapq
import json


def read_trace(path, layers, experts):
    counts = defaultdict(Counter)
    with open(path, newline='', encoding='utf-8') as f:
        rows = csv.DictReader(f)
        if rows.fieldnames != ['layer', 'expert', 'count']:
            raise ValueError(f'{path}: expected layer,expert,count header')
        for row in rows:
            a, b, n = (int(row[k]) for k in rows.fieldnames)
            if not (1 <= a <= layers and 0 <= b < experts and n > 0):
                raise ValueError(f'{path}: invalid layer, expert or count')
            counts[a][b] += n
    if len(counts) != layers:
        raise ValueError(f'{path}: missing one or more layers')
    return counts


def evaluate(cal, held, layers, experts, primary, peer, blob_bytes):
    if not (layers > 0 and 0 <= primary < experts and blob_bytes > 0
            and 0 <= peer <= layers * (experts - primary)):
        raise ValueError('invalid equal-size expert/cache geometry')
    order = {i: sorted(range(experts), key=lambda e: (-cal[i][e], e))
             for i in range(1, layers + 1)}
    flat = [peer // layers + int(i < peer % layers) for i in range(layers)]
    weighted = [0] * layers
    heap = [(-cal[i][order[i][primary]], i) for i in order]
    heapq.heapify(heap)
    for _ in range(peer):
        _, i = heapq.heappop(heap)
        weighted[i-1] += 1
        rank = primary + weighted[i-1]
        if rank < experts:
            heapq.heappush(heap, (-cal[i][order[i][rank]], i))

    def score(slots):
        result = Counter()
        detail = []
        for i, rank in enumerate(order.values(), 1):
            edges = primary + slots[i-1]
            h0 = sum(held[i][e] for e in rank[:primary])
            h1 = sum(held[i][e] for e in rank[primary:edges])
            miss = sum(held[i].values()) - h0 - h1
            row = dict(primary=h0, peer=h1, neither=miss)
            result.update(row)
            detail.append(dict(layer=i, peer_slots=slots[i-1], **row))
        return dict(lookups=dict(result), per_layer=detail)

    return dict(mode='static route replay: no timing or measured transfers',
                primary_bytes=primary*layers*blob_bytes, peer_bytes=peer*blob_bytes,
                uniform=score(flat), calibrated=score(weighted))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('calibration'); p.add_argument('heldout')
    p.add_argument('--layers', type=int, default=42)
    p.add_argument('--experts', type=int, default=512)
    for arg in ('primary-per-layer', 'peer-slots', 'blob-bytes'):
        p.add_argument('--'+arg, type=int, required=True)
    a = p.parse_args()
    try:
        from pathlib import Path
        if Path(a.calibration).samefile(a.heldout):
            raise ValueError('use separate calibration and held-out traces')
        cal, held = (read_trace(path, a.layers, a.experts) for path in (a.calibration, a.heldout))
        print(json.dumps(evaluate(cal, held, a.layers, a.experts, a.primary_per_layer,
                                  a.peer_slots, a.blob_bytes), indent=2))
    except (OSError, ValueError, TypeError) as e:
        p.error(str(e))


if __name__ == '__main__':
    main()
