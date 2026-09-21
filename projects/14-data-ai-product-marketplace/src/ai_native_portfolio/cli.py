from __future__ import annotations

from .product_marketplace import Product, ProductMarketplace, ProductType
from dataclasses import asdict

from .project_runtime import run_with_evidence

def demo():
    market = ProductMarketplace()
    p = Product('agent.recon.v1', ProductType.AGENT, 'bari-owner', {'ET'}, 'INTERNAL', True, True, True, True, True)
    market.register(p)
    market.publish(p.product_id)
    return {'product': p.product_id, 'lifecycle': p.lifecycle.value, 'access': asdict(market.request_access(p.product_id, 'ET', 'INTERNAL'))}

def main() -> None:
    import json
    payload = run_with_evidence('data-ai-marketplace', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
