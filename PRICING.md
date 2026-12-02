# Clemson material cost references

The backend prices AI candidates from the material catalog in [pricing.py](backend/app/services/pricing.py). Each saved estimate includes its benchmark URL, effective catalog version, pricing unit and assumption. Manual edits replace the estimate and survive later quantity edits. The example project's original fixture prices remain labeled Example.

The December 2, 2026 catalog uses published SC ready-mix guidance and Carolinas or national supplier proxies where a Clemson-specific listing is unavailable. The opening prices distinguish a slab, a solid-core prehung door and an exterior entry unit. Some references are historical retail flyers. Window area scaling is a preliminary allowance, not a supplier sizing formula. Confirm sizes, grade, assembly scope, freight and availability with local suppliers. No local multiplier, tax, installation, or labor is assumed. The ready-mix benchmark includes normal delivery. Steel uses a mill material benchmark before delivery.

An unknown material or unsupported assembly requires pricing. Annotation and room records are reference-only. The subtotal sums priced, non-rejected quantities including any entered waste. Project total adds the selected contingency. Unmeasured physical quantities remain zero until measured. Avoid pricing both an assembly and its constituent materials for the same work.
