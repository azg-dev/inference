"""Public, original C++17 problem statements and independent local test oracles."""
import random

TASKS = {
    'clock': ('basic', 'Read a signed integer m (minutes relative to midnight, |m| <= 10^12). Output the 24-hour time HH:MM with zeros and wrap both directions.'),
    'span': ('basic', 'Read n and n integer pairs l r with l <= r. Output the length of the union of the half-open intervals [l,r). n <= 200; coordinates between -10^9 and 10^9. Ignore empty spans.'),
    'runs': ('basic', 'Read one line of lowercase ASCII letters, possibly empty. Output adjacent runs as letter:count separated by one space, or an empty line. Example aabaaa becomes a:2 b:1 a:3.'),
    'shelf': ('basic', 'Read n then n whitespace-separated lowercase item names (n >= 1). Print the most frequent item and count. For equal counts use lexicographically smallest name.'),
    'window': ('basic', 'Read n w k, then n signed integers. Print how many of the n-w+1 contiguous windows of size w have sum >= k. 1 <= w <= n <= 200 and each input magnitude <= 10^9.'),
    'image-box': ('basic', 'Read height h and width w, then h ASCII rows of w characters (# or .). Output min_row min_col max_row max_col for all # (zero-based, inclusive), or EMPTY if none. 1 <= h,w <= 30.'),
    'glob': ('hard', 'Read a pattern on line 1 and text on line 2 (ASCII, each possibly empty, length <= 200). Full-string match. Unescaped ? matches one character, * matches zero or more, and backslash escapes the next character; trailing backslash is literal. Output YES or NO.'),
    'brackets': ('hard', 'Read one line with ASCII letters and brackets ()[]{}. Ignore letters. Output max nesting depth for balanced input, else INVALID. Closing brackets must match the most recent opener. Up to 10000 characters.'),
    'dag': ('hard', 'Read n m, then n nonnegative integer node durations, then m directed edges u v (0-based). Output the maximum sum of durations on any directed path, allowing a single node, or CYCLE if any cycle exists. 1 <= n <= 100, duration <= 10^9; parallel edges allowed.'),
}

SCENE = '''Create a standalone C++17 program with no arguments. Write a binary P6 PPM (no comments) to stdout at exactly 320 x 180, maxval 255. Render a dusk sculpture courtyard: dark navy sky, a distant subdued geometric skyline against the sky, and visible slate floor below y=130; a warm red sphere centered (75,90), radius 29; a green sphere centered (160,95), radius 33; a cool blue sphere centered (238,102), radius 22. Pixel coordinates start at the top left. Use diffuse shading with upper-left light, a little ambient light, and small neutral plinths and soft elliptical contact shadows to anchor objects. Keep the objects distinct and edges crisp. Generate pixels mathematically, no external assets, graphics libraries, filesystem reads, networking or other side effects. For this eval the machine tests location, color, shading and framing; a separate reviewer scores composition and shadows. Output only the complete C++17 source, no markdown.'''


def prompt(name):
    if name == 'scene':
        return SCENE
    if name == 'scene-camera':
        return SCENE.replace('with no arguments.', 'with no arguments. Read one integer camera_x from stdin, range -16 to +16. Move the orthographic camera laterally by camera_x pixels against one unchanged world, so each projected sphere center moves to (base_x minus camera_x, base_y); keep geometry, materials and light constant. Render this chosen view using the same procedural scene, never stored frames. A reviewer will edit the path and send unseen offsets after submission.')
    return ('Write a complete standalone C++17 program using stdin and stdout and only the standard library. '
            'Output only source code, no explanation or Markdown. Do not access files, tools or network.\n\n' + TASKS[name][1])


def oracle(name, s):
    if name == 'clock':
        h, m = divmod(int(s) % 1440, 60)
        return f'{h:02}:{m:02}'
    if name == 'span':
        a = list(map(int, s.split()))[1:]; last = None; total = 0
        for l, r in sorted(zip(a[::2], a[1::2])):
            total += max(0, r - max(l, last if last is not None else l)); last = r if last is None else max(r, last)
        return str(total)
    if name == 'runs':
        from itertools import groupby
        return ' '.join(f'{c}:{len(list(g))}' for c, g in groupby(s.rstrip('\n')))
    if name == 'shelf':
        from collections import Counter
        c = Counter(s.split()[1:]); k = min(c, key=lambda k: (-c[k], k)); return f'{k} {c[k]}'
    if name == 'window':
        n, w, k, *a = map(int, s.split()); return str(sum(sum(a[i:i+w]) >= k for i in range(n-w+1)))
    if name == 'image-box':
        pts = [(i, j) for i, row in enumerate(s.splitlines()[1:]) for j, c in enumerate(row) if c == '#']
        if not pts: return 'EMPTY'
        ys, xs = zip(*pts); return f'{min(ys)} {min(xs)} {max(ys)} {max(xs)}'
    if name == 'glob':
        from functools import lru_cache
        p, t, *_ = s.split('\n'); atoms = []; i = 0
        while i < len(p):
            c = p[i]; i += 1
            if c == '\\' and i < len(p): atoms.append(('L', p[i])); i += 1
            else: atoms.append((c if c in '*?' else 'L', c))
        @lru_cache(None)
        def match(i, j):
            if i == len(atoms): return j == len(t)
            k, c = atoms[i]
            if k == '*': return match(i+1, j) or (j < len(t) and match(i, j+1))
            return j < len(t) and (k == '?' or c == t[j]) and match(i+1, j+1)
        return 'YES' if match(0, 0) else 'NO'
    if name == 'brackets':
        stack = []; depth = 0
        for c in s:
            if c in '([{': stack.append(c); depth = max(depth, len(stack))
            if c in ')]}':
                if not stack or stack.pop() != '([{'[')]}'.index(c)]: return 'INVALID'
        return 'INVALID' if stack else str(depth)
    if name == 'dag':
        n, m, *a = map(int, s.split()); costs = a[:n]; edges = a[n:]; incoming = [[] for _ in range(n)]
        for u, v in zip(edges[::2], edges[1::2]): incoming[v].append(u)
        def cost(v):
            if state[v] == 1: raise ValueError('cycle')
            if state[v] == 2: return scores[v]
            state[v] = 1
            scores[v] = costs[v] + max((cost(u) for u in incoming[v]), default=0)
            state[v] = 2
            return scores[v]
        state = [0] * n; scores = [0] * n
        try: return str(max(cost(v) for v in range(n)))
        except ValueError: return 'CYCLE'
    raise KeyError(name)


def cases(name):
    r = random.Random(61317)
    inputs = {
        'clock': ['-1\n', '0\n', '1440\n', '-1441\n', '1000000000000\n'],
        'span': ['0\n', '5\n-10 1\n1 2\n-4 6\n8 8\n9 18\n', '2\n-1000000000 1000000000\n0 0\n'],
        'runs': ['\n', 'a\n', 'aabaaa\n', 'x'*121+'yz\n'],
        'shelf': ['1\nz\n', '4\nz a z a\n'],
        'window': ['1 1 3\n3\n', '5 3 0\n-3 0 3 -5 10\n', '4 4 3100000000\n900000000 900000000 900000000 900000000\n'],
        'image-box': ['1 1\n.\n', '1 1\n#\n', '3 4\n.#..\n....\n..#.\n'],
        'glob': ['\n\n', 'a*?c\nabc\n', '*\\?\nabc?\n', 'a\\\\b\na\\b\n', '\\\n\\\n', 'a*?\na\n', '**\n\n'],
        'brackets': ['\n', '([)]\n', '{[a(b)]}\n', 'a)b\n', 'a(\n', '(' * 200 + ')' * 200 + '\n'],
        'dag': ['1 0\n1000000000\n', '3 2\n1000000000 1000000000 1000000000\n0 1\n1 2\n',
                '4 3\n20 1 2 3\n1 2\n2 1\n2 3\n', '2 2\n4 7\n0 1\n0 1\n'],
    }[name]
    for _ in range(12):
        n = r.randrange(1, 35)
        if name == 'clock': x = f'{r.randrange(-10**12, 10**12)}\n'
        elif name == 'span': x = f'{n}\n' + ''.join(f'{a} {a+r.randrange(0, 25)}\n' for a in (r.randrange(-200, 200) for _ in range(n)))
        elif name == 'runs': x = ''.join(r.choices('abc', k=n*5)) + '\n'
        elif name == 'shelf': x = f'{n}\n' + ' '.join(r.choices(('spar', 'fern', 'coal', 'reed'), k=n)) + '\n'
        elif name == 'window': x = f'{n} {r.randrange(1,n+1)} {r.randrange(-60,60)}\n' + ' '.join(str(r.randrange(-10,11)) for _ in range(n)) + '\n'
        elif name == 'image-box': x = f'{min(n,30)} 17\n' + ''.join(''.join(r.choices('.#', k=17))+'\n' for _ in range(min(n,30)))
        elif name == 'glob': x = ''.join(r.choices('ab*?\\', k=n)) + '\n' + ''.join(r.choices('ab*?\\', k=n)) + '\n'
        elif name == 'brackets':
            balanced = '{[(' * n + 'x' + ')]}' * n; x = (balanced if r.randrange(2) else balanced[:-1]) + '\n'
        else:
            e = [(u,v) for u in range(n) for v in range(u+1,n) if r.randrange(6)==0]
            if e and r.randrange(3)==0: e.append(e[0][::-1])
            x = f'{n} {len(e)}\n'+' '.join(str(r.randrange(100)) for _ in range(n))+'\n'+''.join(f'{u} {v}\n' for u,v in e)
        inputs.append(x)
    return [(s, oracle(name, s)) for s in inputs]
