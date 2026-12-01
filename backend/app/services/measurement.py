import math
from ..schemas import Calibration, PolygonGeometry

def page_distance(a, b, width, height):
    return math.hypot((b['x'] - a['x']) * width, (b['y'] - a['y']) * height)

def calibrate(value: Calibration, width, height):
    d = page_distance(value.start.model_dump(), value.end.model_dump(), width, height)
    if d < 1e-6:
        raise ValueError('Calibration endpoints must be different.')
    feet = value.distance * {'ft': 1, 'in': 1 / 12, 'm': 3.280839895013123}[value.unit]
    return {**value.model_dump(), 'feet_per_point': feet / d}

def length(geometry, width, height, scale):
    return sum(page_distance(a, b, width, height) for a, b in zip(geometry['points'], geometry['points'][1:])) * scale

def area(geometry, width, height, scale):
    PolygonGeometry.model_validate(geometry)
    pts = geometry['points']
    # Reject crossed or collapsed polygons; no signed-area cancellation or silent bow-ties.
    def orient(a, b, c):
        return (b['x']-a['x'])*(c['y']-a['y'])-(b['y']-a['y'])*(c['x']-a['x'])
    n = len(pts)
    if len({(p['x'], p['y']) for p in pts}) != n:
        raise ValueError('Polygon vertices must be distinct; do not repeat the first point.')
    for i in range(n):
        for j in range(i+1, n):
            if j == i+1 or (i == 0 and j == n-1):
                continue
            a,b,c,d = pts[i],pts[(i+1)%n],pts[j],pts[(j+1)%n]
            if orient(a,b,c)*orient(a,b,d) <= 0 and orient(c,d,a)*orient(c,d,b) <= 0:
                if max(min(a['x'],b['x']),min(c['x'],d['x'])) <= min(max(a['x'],b['x']),max(c['x'],d['x'])) and max(min(a['y'],b['y']),min(c['y'],d['y'])) <= min(max(a['y'],b['y']),max(c['y'],d['y'])):
                    raise ValueError('Polygon edges must not intersect.')
    raw = abs(sum(a['x'] * b['y'] - b['x'] * a['y'] for a,b in zip(pts, pts[1:]+pts[:1]))) / 2
    if raw < 1e-12:
        raise ValueError('Polygon must have a positive area.')
    return raw * width * height * scale * scale

def measure(item, sheet):
    scale = sheet['calibration']['feet_per_point']
    fn = length if item['measurement'] == 'length' else area
    return round(fn(item['geometry'], sheet['width'], sheet['height'], scale), 4)
