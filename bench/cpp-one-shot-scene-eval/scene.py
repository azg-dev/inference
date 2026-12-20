"""Parse the synthetic scene's small fixed PPM and score observable pixel checks."""
import hashlib
import re

WIDTH, HEIGHT = 320, 180


def parse(data):
    m = re.match(rb'P6\s+(\d{1,4})\s+(\d{1,4})\s+(255)(?:\r\n|[\n\t ])', data)
    if not m or (int(m[1]), int(m[2])) != (WIDTH, HEIGHT):
        raise ValueError('expected P6 320 x 180, maxval 255, no comments')
    pixels = data[m.end():]
    if len(pixels) != WIDTH * HEIGHT * 3:
        raise ValueError('wrong number of pixels')
    return pixels


def scores(data, camera_x=0):
    p = parse(data)
    def at(x, y):
        i = 3 * (y * WIDTH + x)
        return tuple(p[i:i+3])
    def lum(a): return sum(a)
    def tint(x, y, c):
        a = at(x, y); return a[c] >= max(a[i] for i in range(3) if i != c) + 25
    results = {}
    results['sky_and_floor'] = at(12, 14)[2] > at(12, 14)[0] and sum(at(12, 14)) < 150 and lum(at(15, 160)) > lum(at(12, 14)) + 20
    positions = [('left_red', 75, 90, 29, 0), ('middle_green', 160, 95, 33, 1), ('right_blue', 238, 102, 22, 2)]
    positions = [(k,x-camera_x,y,r,c) for k,x,y,r,c in positions]
    for key, x, y, r, c in positions:
        results[key] = all(tint(a, b, c) for a,b in ((x,y),(x-r//2,y),(x+r//2,y))) and not tint(x,y-r-5,c)
    results['light_direction'] = sum(lum(at(x-r//3, y-r//3)) > lum(at(x+r//3, y+r//3)) + 20 for _,x,y,r,_ in positions) >= 2
    return {'checks': results, 'passed': sum(results.values()), 'total': len(results),
            'ppm_sha256': hashlib.sha256(data).hexdigest()}


def qa_delta(before, after):
    keys = {'framing', 'shape_depth', 'light_shadow', 'separation'}
    first, second = before['ratings'], after['ratings']
    for ratings in (first, second):
        if set(ratings) != keys or any(type(v) is not int or not 0 <= v <= 2 for v in ratings.values()):
            raise ValueError('ratings must cover all four categories with integers 0–2')
    if not before['image_sha256'] or not after['image_sha256'] or before['review_protocol'] != after['review_protocol']:
        raise ValueError('need both image fingerprints and one identical review protocol')
    return {'first_visual': sum(first.values()), 'revised_visual': sum(second.values()),
            'delta_out_of_8': sum(second.values()) - sum(first.values()),
            'separate_stage_times_s': after.get('stage_times_s')}
