#!/usr/bin/env python3
"""Sequential streaming A/B probe. Standard library only; never launches engines."""
import argparse
import hashlib
import ipaddress
import json
import os
import time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


# Keep loopback traffic and the optional credential off inherited HTTP proxies.
HTTP = build_opener(ProxyHandler({}), NoRedirect())


def post(base, route, payload, timeout):
    url = urlsplit(base)
    if (url.scheme != 'http' or not url.hostname or
            not ipaddress.ip_address(url.hostname).is_loopback or
            url.username or url.password or url.path not in ('', '/') or
            url.query or url.fragment):
        raise ValueError('use a literal loopback base, e.g. http://127.0.0.1:8080')
    headers = {'Content-Type': 'application/json'}
    if os.getenv('GLIMMER_BENCH_KEY'):
        headers['Authorization'] = 'Bearer ' + os.environ['GLIMMER_BENCH_KEY']
    return HTTP.open(Request(base.rstrip('/') + route, json.dumps(payload).encode(), headers), timeout=timeout)


def fixture(size, trial, lines, task):
    run = f'{size}-{trial}-{task}'
    marker = hashlib.sha256(run.encode()).hexdigest()[:12]
    head = f'Fixture ID: {marker}. Archive prefix; do not quote it.\n'
    rows = ''.join(f'Archive row {i:06d}: courier logged crates at the loading dock.\n' for i in range(lines))
    if task == 'chat':
        ask = ('Write a 450-word onboarding note for a loading dock team. Explain '
               'what to do before unloading, how to handle a mislabeled crate, and what to log. '
               'Use headings and concrete examples. Do not mention the fixture ID.')
    else:
        ask = ('Return only Python source for a standalone CSV inventory CLI. Use argparse, csv, '
               'Decimal and pathlib. Read sku, quantity and unit_price, reject bad rows, sum stock '
               'value by sku, emit sorted CSV, and include self-tests behind --self-test. '
               'Do not use the fixture ID. Do not omit error handling.')
    return head + rows + f'\nEnd of archive. New task:\n{ask}\n'


def payload(prompt, model, output):
    return dict(model=model, messages=[{'role': 'user', 'content': prompt}], stream=True,
                stream_options={'include_usage': True}, temperature=0, top_p=1, seed=42,
                max_tokens=output, chat_template_kwargs={'enable_thinking': False},
                cache_prompt=False, timings_per_token=True)


def stream_summary(lines, start, now=time.perf_counter):
    usage, timing, text, thinking = {}, {}, [], []
    first, finish, done = None, None, False
    for line in lines:
        if not line.startswith(b'data:'):
            continue
        data = line[5:].strip()
        if data == b'[DONE]':
            done = True
            break
        frame = json.loads(data)
        if frame.get('error'):
            raise ValueError('server returned an SSE error')
        usage.update(frame.get('usage') or {})
        timing.update(frame.get('timings') or {})
        for choice in frame.get('choices') or []:
            delta = choice.get('delta') or {}
            buf = delta.get('content') or ''
            reason = delta.get('reasoning_content') or delta.get('reasoning') or ''
            if (buf or reason) and first is None:
                first = now() - start
            text.append(buf)
            thinking.append(reason)
            finish = choice.get('finish_reason') or finish
    wall = now() - start
    details = usage.get('prompt_tokens_details') or {}
    cache = details.get('cached_tokens', timing.get('cache_n'))
    proposed = timing.get('draft_n')
    accepted = timing.get('draft_n_accepted')
    acceptance = (accepted / proposed if isinstance(proposed, int) and proposed > 0
                  and isinstance(accepted, int) and 0 <= accepted <= proposed else None)
    return dict(usage=usage, timings=timing, occupied_prompt_tokens=usage.get('prompt_tokens'),
                generated_tokens=usage.get('completion_tokens'), cached_prompt_tokens=cache,
                prefill_ms=timing.get('prompt_ms'), prefill_tps=timing.get('prompt_per_second'),
                decode_ms=timing.get('predicted_ms'), decode_tps=timing.get('predicted_per_second'),
                draft_proposed=proposed, draft_accepted=accepted, draft_acceptance=acceptance,
                ttft_s=first, wall_s=wall, reasoning_tokens_reported=(usage.get('completion_tokens_details') or {}).get('reasoning_tokens'),
                finish_reason=finish, sse_done=done, content=''.join(text), has_reasoning=bool(''.join(thinking)))


def prepare(args):
    # Room for generation and chat wrappers within every launch cap.
    for occupied in args.occupied:
        for task in ('chat', 'code'):
            for trial in range(1, args.trials + 1):
                # Request the reference tokenizer on the same model without inference.
                target = occupied - 64
                lo, hi = 0, occupied // 4
                while hi - lo > 1:
                    mid = (lo + hi) // 2
                    prompt = fixture(occupied, trial, mid, task)
                    with post(args.base, '/tokenize', {'content': prompt}, args.timeout) as r:
                        count = len(json.load(r)['tokens'])
                    if count <= target:
                        lo = mid
                    else:
                        hi = mid
                result = dict(occupied_target=occupied, task=task, trial=trial,
                              prompt=fixture(occupied, trial, lo, task))
                print(json.dumps(result), flush=True)


def run(args):
    for line in args.fixtures.open(encoding='utf-8'):
        case = json.loads(line)
        target = case['occupied_target']
        if target not in args.occupied:
            continue
        prompt = case.pop('prompt')
        row = dict(case, arm=args.arm, configured_cap=args.cap, requested_output_tokens=args.output,
                   prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest())
        start = time.perf_counter()
        try:
            with post(args.base, '/v1/chat/completions', payload(prompt, args.model, args.output), args.timeout) as r:
                if 'text/event-stream' not in r.headers.get('Content-Type', ''):
                    raise ValueError('expected SSE, check endpoint')
                row.update(stream_summary(r, start))
            reasons = []
            actual = row['occupied_prompt_tokens']
            if not isinstance(actual, int) or abs(actual - target) > max(192, int(target * .005)):
                reasons.append('occupied prompt count missing or outside tolerance')
            if row['cached_prompt_tokens'] != 0:
                reasons.append('cold-cache status not confirmed; check server logs')
            if row['has_reasoning'] or row['reasoning_tokens_reported']:
                reasons.append('reasoning not off')
            if not row['sse_done'] or not row['finish_reason'] or not row['content']:
                reasons.append('incomplete stream')
            if isinstance(actual, int) and actual + args.output > args.cap:
                reasons.append('insufficient output headroom')
            row['checks'] = reasons
        except (OSError, ValueError, TypeError, KeyError) as err:
            row.update(error=type(err).__name__, detail=str(err), wall_s=time.perf_counter() - start)
        print(json.dumps(row), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for command in ('prepare', 'run'):
        p = sub.add_parser(command)
        p.add_argument('--base', required=True)
        p.add_argument('--occupied', type=int, nargs='+', required=True)
        p.add_argument('--timeout', type=int, default=1800)
        if command == 'prepare':
            p.add_argument('--trials', type=int, default=5)
        else:
            p.add_argument('--arm', required=True)
            p.add_argument('--model', required=True)
            p.add_argument('--cap', required=True, type=int)
            p.add_argument('--output', type=int, default=256)
            p.add_argument('--fixtures', required=True, type=Path)
    args = parser.parse_args()
    if min(args.occupied) < 512 or args.timeout < 1:
        parser.error('occupied must be at least 512 and timeout positive')
    if args.command == 'prepare':
        if args.trials < 1:
            parser.error('trials must be positive')
        prepare(args)
    else:
        if args.output < 1 or max(args.occupied) + args.output + 192 > args.cap:
            parser.error('cap needs room for requested prompt, output and template')
        run(args)


if __name__ == '__main__':
    main()
