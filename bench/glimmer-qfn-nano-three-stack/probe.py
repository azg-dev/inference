#!/usr/bin/env python3
"""Opt-in loopback-only benchmark. No install, launch, agent tools or remote requests."""
import argparse
import hashlib
import http.client
import json
from pathlib import Path
import random
import time

ARMS = json.loads(Path(__file__).with_name('arms.json').read_text())
BANDS = {'smoke': (8000, 16384), 'long': (245000, 262144)}
BUDGET = 256
HEX = set('0123456789abcdef')


def hash_text(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


def is_hash(s):
    return isinstance(s, str) and len(s) == 64 and set(s) <= HEX


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def save(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def fixture(rows, seed):
    r = random.Random(seed)
    keys = dict(zip((rows // 10, rows // 2, 9 * rows // 10), ('early', 'middle', 'late')))
    prompt = [f'Synthetic inventory report serial {seed}. Read the full report.']
    truth = {}
    for i in range(rows):
        if i in keys:
            name = keys[i]
            code = f'M{r.randrange(16**9):09X}'
            unit, count = r.randrange(12, 60), r.randrange(90, 140)
            prompt.append(f'Validated dispatch {name}: code {code}, {count} cartons, {unit} units per carton.')
            truth[name] = {'code': code, 'total_units': unit * count}
        else:
            prompt.append(f'Inventory line {i}: shelf {r.randrange(100, 999)} shows '
                          f'{r.randrange(10, 999)} crates, audit batch {r.randrange(1000, 9999)}.')
    prompt.append('Using only the three validated dispatch records, return a JSON object keyed by early, middle '
                  'and late. Each value must have code (string) and total_units (integer cartons times units). '
                  'No markdown, other keys, reasoning transcript or trailing text.')
    return '\n'.join(prompt), truth


def checked_profile(label, profile):
    pin = ARMS[label]
    if label == 'nano-pyroclast-xtx':
        raise ValueError('Pyroclast live requests are disabled in this revision; see supply-chain.md')
    if (profile.get('arm') != label or profile.get('revision') != pin['revision']
            or profile.get('target_sha256') != pin['target_sha256']
            or profile.get('os') != pin['os'] or profile.get('gpu') != pin['gpu']
            or not is_hash(profile.get('binary_sha256')) or profile.get('local_preflight_passed') is not True
            or not is_hash(profile.get('settings_id')) or not profile.get('rig_id')
            or (profile.get('draft') == 'native' and not is_hash(profile.get('draft_sha256')))
            or profile.get('effective_context') not in [upper for _, upper in BANDS.values()]
            or profile.get('slots') != 1 or profile.get('draft') not in ('off', 'native')
            or not isinstance(profile.get('model_id'), str) or not profile['model_id']):
        raise ValueError('profile has wrong pins, GPU/OS/cap/slot evidence, or lacks verified local preflight')
    if pin.get('reported_api_model', profile['model_id']) != profile['model_id']:
        raise ValueError('wrong model ID for this arm')


def sse(lines, since, model, clock=time.monotonic):
    first = visible = last_visible = usage = finish = timings = None
    text = []
    done = False
    for raw in lines:
        if not raw.startswith(b'data:'):
            continue
        s = raw[5:].strip()
        if s == b'[DONE]':
            done = True
            break
        e = json.loads(s)
        if e.get('error') or e.get('model') not in (model, None):
            raise ValueError('error frame or mismatched output identity')
        if e.get('usage'):
            usage = e['usage']
        if isinstance(e.get('timings'), dict):
            timings = {k: e['timings'][k] for k in ('prompt_n', 'prompt_ms', 'prompt_per_second', 'predicted_n',
                       'predicted_ms', 'predicted_per_second', 'draft_n', 'draft_n_accepted')
                       if type(e['timings'].get(k)) in (int, float)}
        for ch in e.get('choices', []):
            d = ch.get('delta', {})
            if d.get('tool_calls') or d.get('function_call'):
                raise ValueError('unexpected tool call; nothing executed')
            answer = d.get('content')
            if answer or d.get('reasoning_content'):
                last = clock()
                if first is None:
                    first = last
                if answer:
                    if visible is None:
                        visible = last
                    last_visible = last
                    text.append(answer)
            finish = ch.get('finish_reason') or finish
    if not done or not usage or visible is None or finish is None:
        raise ValueError('incomplete SSE, usage, or visible output')
    return {'generated_ttft_s': first - since, 'visible_ttft_s': visible - since,
            'visible_decode_span_s': last_visible - visible, 'total_client_s': clock() - since,
            'usage': usage, 'timings': timings, 'finish': finish, 'answer': ''.join(text)}


def grade(receipt, oracle, fit):
    arm = receipt['profile']['arm']
    if arm != 'nano-pyroclast-xtx':
        checked_profile(arm, receipt['profile'])
    else:
        # Published reference results stay separate from locally scored arms.
        raise ValueError('Pyroclast stays pending until exact source/artifact/runtime review; never score a substitute')
    lo, cap = BANDS[receipt['stage']]
    u = receipt['usage']
    counts_ok = (type(u.get('prompt_tokens')) is int and lo <= u['prompt_tokens'] <= cap - BUDGET
                 and type(u.get('completion_tokens')) is int and 0 < u['completion_tokens'] <= BUDGET
                 and u.get('prompt_tokens_details', {}).get('cached_tokens') == 0)
    flags = ('one_gpu_verified', 'no_swap_or_disk_paging', 'expected_placement', 'complete_telemetry')
    headroom = fit.get('min_vram_free_mib')
    if (receipt['prompt_sha256'] != oracle['prompt_sha256'] or not counts_ok or receipt['finish'] != 'stop'
            or receipt['profile']['effective_context'] != cap):
        raise ValueError('wrong fixture, output cap/finish, rendered occupancy or cold-prefix evidence')
    if (any(fit.get(k) is not True for k in flags) or type(headroom) is not int or headroom < 1024
            or not fit.get('evidence_ref') or fit.get('receipt_id') != rid(receipt)):
        raise ValueError('missing independently reviewed fit telemetry or <1 GiB observed free VRAM')
    if json.loads(receipt['answer']) != oracle['truth']:
        raise ValueError('visible task answer incorrect')


def rid(obj):
    return hash_text(json.dumps(obj, sort_keys=True))


def run(a):
    profile = read(a.profile)
    arm = profile.get('arm')
    if arm not in ARMS:
        raise ValueError('unknown arm')
    checked_profile(arm, profile)
    if profile['effective_context'] != BANDS[a.stage][1] or a.out.exists():
        raise ValueError('wrong context cap or receipt already exists')
    if a.stage == 'long':
        if not a.smoke:
            raise ValueError('long run requires prior smoke receipt, oracle and fit review')
        match, oracle, fit = map(read, a.smoke)
        if (match['stage'] != 'smoke' or any(match['profile'].get(n) != profile.get(n) for n in
                ('arm', 'revision', 'binary_sha256', 'rig_id', 'draft', 'target_sha256', 'draft_sha256', 'settings_id'))):
            raise ValueError('smoke profile mismatch')
        grade(match, oracle, fit)
    key = a.key_file.read_text(encoding='utf-8').strip() if a.key_file else None
    if a.key_file and (not key or '\n' in key or '\r' in key):
        raise ValueError('invalid local key file')
    if not 1024 <= a.port <= 65535:
        raise ValueError('invalid lab port')
    prompt = a.prompt.read_text(encoding='utf-8')
    model = profile['model_id']
    headers = {'Content-Type': 'application/json', 'Connection': 'close'}
    if key:
        headers['Authorization'] = 'Bearer ' + key
    c = http.client.HTTPConnection('127.0.0.1', a.port, timeout=1800)
    try:
        c.request('GET', '/v1/models', headers=headers)
        r = c.getresponse()
        if r.status != 200 or {m['id'] for m in json.load(r)['data']} != {model}:
            raise ValueError('not the one-model lab endpoint')
        body = json.dumps({'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'stream': True,
                           'temperature': 0, 'seed': 2026, 'max_tokens': BUDGET, 'cache_prompt': False,
                           'stream_options': {'include_usage': True}})
        start = time.monotonic()
        c.request('POST', '/v1/chat/completions', body, headers)
        r = c.getresponse()
        if r.status != 200:
            raise ValueError(f'lab refused request: HTTP {r.status}')
        receipt = sse(r, start, model)
    finally:
        c.close()
    save(a.out, {**receipt, 'profile': profile, 'stage': a.stage, 'prompt_sha256': hash_text(prompt)})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    fixture_args = sub.add_parser('fixture')
    fixture_args.add_argument('--rows', required=True, type=int)
    fixture_args.add_argument('--seed', required=True, type=int)
    for flag in ('prompt', 'oracle'):
        fixture_args.add_argument('--' + flag, required=True, type=Path)
    r = sub.add_parser('run')
    for flag in ('prompt', 'profile', 'out'):
        r.add_argument('--' + flag, required=True, type=Path)
    r.add_argument('--key-file', type=Path)
    r.add_argument('--port', required=True, type=int)
    r.add_argument('--stage', required=True, choices=BANDS)
    r.add_argument('--smoke', nargs=3, type=Path, metavar=('RECEIPT', 'ORACLE', 'FIT'))
    g = sub.add_parser('grade')
    for flag in ('receipt', 'oracle', 'fit'):
        g.add_argument('--' + flag, required=True, type=Path)
    i = sub.add_parser('receipt-id')
    i.add_argument('receipt', type=Path)
    a = p.parse_args()
    try:
        if a.cmd == 'fixture':
            if not 100 <= a.rows <= 42000 or a.prompt == a.oracle or a.oracle.exists():
                raise ValueError('100–42000 rows and different unused prompt and oracle paths required')
            prompt, truth = fixture(a.rows, a.seed)
            with a.prompt.open('x', encoding='utf-8', newline='\n') as f:
                f.write(prompt)
            save(a.oracle, {'prompt_sha256': hash_text(prompt), 'truth': truth})
        elif a.cmd == 'run':
            run(a)
        elif a.cmd == 'grade':
            grade(read(a.receipt), read(a.oracle), read(a.fit))
            print('Visible task and cold-fit receipt passed this stage only.')
        else:
            print(rid(read(a.receipt)))
    except (ValueError, TypeError, KeyError, OSError, http.client.HTTPException) as e:
        p.exit(1, f'{a.cmd}: {e}\n')


if __name__ == '__main__':
    main()
