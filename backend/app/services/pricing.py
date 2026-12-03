"""Material-only reference library for Clemson preliminary budgets, USD, 2026-12-02."""
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Rate:
    unit: str
    price: float
    basis: str
    url: str


CATALOG = {
    'door': Rate('EA', 76.99, 'Standard 36 in interior slab allowance; excludes jamb and hardware', 'https://buildersdiscount.net/shop-by/doors-and-windows/doors/interior-doors-doors/colonist-door-slab/'),
    'solid': Rate('EA', 248, '36 x 80 in solid-core prehung reference; verify opening size', 'https://www.homedepot.com/b/Doors-Windows/36-x-80/Solid-Core/Interior-Prehung/N-5yc1vZaqihZ1z0rbl2Z1z0v0i4Z1z18cn5'),
    'entry': Rate('EA', 299.99, 'Single glazed entry unit allowance, nominal 32 or 36 in', 'https://buildersdiscount.net/shop-by/doors-and-windows/doors/exterior-doors-doors/9-lite/'),
    'window': Rate('EA', 167.99, 'Historic Carolinas retail proxy, 24 x 38 in vinyl window; verify size, frame and operation', 'https://buildersdiscount.net/wp-content/uploads/2024/07/July-Insert_ONLINE-Final.pdf'),
    'vinyl': Rate('SF', 2.99, 'Rigid luxury vinyl tile, material only', 'https://www.flooranddecor.com/shop-by-wear-layer-vinyl'),
    'porcelain': Rate('SF', 1.99, '12 x 24 in matte porcelain tile allowance', 'https://www.flooranddecor.com/porcelain-tile'),
    'carpet': Rate('SF', 2.60, 'Commercial carpet tile allowance', 'https://www.greatmats.com/commercial-carpet-tiles.php'),
    'gypsum': Rate('SF', 0.45, 'Standard 1/2 in board: $14.29 per 32 SF; excludes joint treatment', 'https://buildersdiscount.net/wp-content/uploads/2024/02/BDC-35311-February-Insert-Online_LoRes.pdf'),
    'moisture': Rate('SF', 0.58, 'Moisture-resistant 1/2 in board: $18.49 per 32 SF', 'https://buildersdiscount.net/wp-content/uploads/2024/02/BDC-35311-February-Insert-Online_LoRes.pdf'),
    'concrete': Rate('CY', 165, 'SC standard ready-mix, midpoint of $140–190/CY delivered; excludes placing', 'https://www.knightscompanies.com/how-much-does-ready-mix-concrete-cost-in-summerville-sc-2026-pricing-guide/'),
    'steel': Rate('LB', 0.875, 'A992 wide-flange benchmark $87.50/cwt; mill base before freight and fabrication', 'https://nucoryamato.com/StaticData/PriceList.pdf'),
    'stud': Rate('EA', 3.19, 'Regional 2x4x8 spruce closeout benchmark; verify grade and local availability', 'https://buildersdiscount.net/seconds-and-closeouts/'),
}


def apply_reference(item):
    if item.get('calculation'):
        item.update(unit_price=0,pricing_source=None,pricing_version=None)
    category = item['category']
    evidence = (item['material_name'] + ' ' + item.get('description', '')).lower().replace('×', 'x')
    item.update(pricing_status='Pricing Required', pricing_basis='Material specification or comparable rate required.')
    if category in ('annotation', 'room'):
        item.update(pricing_status='Reference only', pricing_basis='Drawing reference; price the physical material separately.')
        return
    key = None
    factor = 1
    basis = ''
    unit = None
    if category == 'door':
        if re.search(r'overhead|revolving|storefront|fire.rated|rolling|garage', evidence):
            return
        key = 'entry' if re.search(r'entry|exterior|entrance', evidence) else 'solid' if re.search(r'solid.core', evidence) else 'door'
        if re.search(r'double.leaf|door pair|pair of doors', evidence):
            factor, basis = 2, 'Two single units per paired opening. '
    elif category == 'window':
        if re.search(r'curtain wall|storefront|skylight', evidence):
            return
        key = 'window'
        size = re.search(r'(\d+(?:\.\d+)?)\s*(?:ft|\x27)\s*x\s*(\d+(?:\.\d+)?)\s*(?:ft|\x27)', evidence)
        if size:
            area = float(size[1]) * float(size[2])
            if not 2 <= area <= 40:
                return
            factor, basis = area / (24 * 38 / 144), 'Budget proxy scaled by stated glazing area. '
    elif category == 'flooring':
        for term, code in [('carpet','carpet'),('porcelain','porcelain'),('vinyl','vinyl')]:
            if term in evidence:
                key = code
                break
    elif category == 'drywall':
        if re.search(r'5/8|fire.rated|type x', evidence):
            return
        key = 'moisture' if 'moisture' in evidence else 'gypsum'
    elif category in ('other', 'wall', 'framing'):
        if re.search(r'\bconcrete\b', evidence) and not re.search(r'block|masonry|precast|rebar', evidence):
            key = 'concrete'
        elif match := re.search(r'\bw\s*(\d+)\s*x\s*(\d+(?:\.\d+)?)\b', evidence):
            key, unit, factor = 'steel', 'LF', float(match[2])
            basis = f'Wide flange at {factor:g} lb/ft. '
        elif re.search(r'wide.flange|a992', evidence):
            key = 'steel'
        elif re.search(r'2\s*x\s*4', evidence) and 'stud' in evidence:
            if item['unit'] == 'EA' and category == 'framing' and 'wall' not in item['material_name'].lower():
                key = 'stud'
                length = re.search(r'\b(8|9|10|12)\s*(?:ft|foot|\x27)', evidence)
                if length:
                    factor = int(length[1]) / 8
                    basis = f'{length[1]} ft stud, prorated from 8 ft stock. '
            else:
                spacing = re.search(r'\b(16|24)\s*(?:in|")', evidence)
                height = re.search(r'\b(8|9|10)\s*(?:ft|foot|\x27)', evidence)
                if spacing and height:
                    key, unit = 'stud', 'LF'
                    factor = (int(height[1])*12/int(spacing[1])+3)/8
                    basis = 'Stud lumber plus three plates per wall LF. Excludes openings and connectors. '
    if key:
        rate = CATALOG[key]
        if item.get("calculation") and item["unit"] != (unit or rate.unit):
            return
        item.update(unit=unit or rate.unit, unit_price=round(rate.price*factor,2),
                    pricing_status='Estimated · review', pricing_basis=basis+rate.basis,
                    pricing_source=rate.url, pricing_version='Clemson budget 2026-12-02')
