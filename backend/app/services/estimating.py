import math
from decimal import Decimal, ROUND_HALF_UP

def money(value):
    return float(Decimal(str(value)).quantize(Decimal('.01'), rounding=ROUND_HALF_UP))

def priced(item):
    adjusted = item['quantity'] * (1 + item.get('waste_percent', 0) / 100)
    return {**item, 'adjusted_quantity': round(adjusted, 4), 'extended_cost': money(Decimal(str(item['quantity'])) * (1 + Decimal(str(item.get('waste_percent', 0))) / 100) * Decimal(str(item['unit_price'])))}

def estimate(project, items):
    active = [priced(i) for i in items if i['review_status'] != 'Rejected']
    subtotal = money(sum(Decimal(str(i['extended_cost'])) for i in active))
    contingency = money(Decimal(str(subtotal)) * Decimal(str(project.get('contingency_percent', 0))) / 100)
    cats = {}
    for i in active:
        cats[i['category']] = money(cats.get(i['category'], 0) + i['extended_cost'])
    return {'subtotal': subtotal, 'contingency': contingency, 'grand_total': money(subtotal+contingency), 'categories': cats, 'item_count': len(items), 'pricing_required': sum(i.get('pricing_status') == 'Pricing Required' for i in active), 'unmeasured_estimates': sum(i.get('pricing_status') == 'Estimated · review' and not i['quantity'] for i in active), 'needs_review': sum(i['review_status'] == 'Needs Review' for i in items)}

def update_children(c, parent):
    from ..database import all_records, put, now
    for child in all_records(c, 'items', 'project_id', parent['project_id']):
        if child.get('parent_id') != parent['id']:
            continue
        if child.get('measurement') == 'drywall':
            child['quantity'] = round(max(0, parent['quantity'] * child['wall_height'] * child['finished_sides'] - child.get('opening_deduction', 0)), 4)
        elif child.get('measurement') == 'framing':
            child['quantity'] = math.ceil(parent['quantity'] * 12 / child['stud_spacing']) + 1
        child.update(review_status='Needs Review', updated_at=now())
        put(c, 'items', child)
