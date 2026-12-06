import argparse
import csv
import os
import random


MESSY_VARIATIONS = [
    "ZAP", "zap imoveis", "Portal ZAP", "ZAP_IMOVEIS", "www.zapimoveis.com.br", "Zap Leads", "ZAP-Imóveis",
    "Portal Zap Imóveis", "zapimoveis", "ZAP IMÓVEIS SC", "Lead ZAP", "ZAP (Portal)", "zap.com.br",
    "VivaReal", "viva real", "Portal Viva Real", "VIVAREAL_LEADS", "Viva-Real", "vivareal.com.br", "Lead VivaReal",
    "Portal VivaReal", "VIVA REAL IMOVEIS", "Viva Real SC",
    "OLX", "olx imoveis", "Portal OLX", "OLX_BR", "olx.com.br", "OLX Imóveis", "Lead OLX", "OLX-SC",
    "Imovelweb", "Imóvel Web", "IMOVELWEB", "Portal Imovelweb", "imovelweb.com.br", "Imovel Web SC",
    "Facebook", "Instagram", "Meta Ads", "Face Ads", "Insta", "FB_ADS", "IG_ADS", "Instagram Stories",
    "Facebook Lead Ads", "Meta_Leads", "Campanha Instagram", "Campanha Facebook", "Insta Direct", "Face",
    "Google", "Google Ads", "AdWords", "Google Search", "GOOGLE_CPC", "Pesquisa Google", "Google Adwords",
    "Google_Leads", "Campanha Google", "Google Busca",
    "Site", "Site Orgânico", "Website", "Site Institucional", "SITE_ORGANICO", "Acesso Direto Site", "Organico Site",
    "WhatsApp", "Whats", "WPP", "WhatsApp Direto", "Contato WhatsApp", "Zap Direto Comercial", "Wpp Loja",
    "Indicação", "Indicacao", "Carteira", "Indicação Cliente", "Indicação Corretor", "Relacionamento", "Parceiro",
    "Placa", "Plantão", "Plantao de Vendas", "Placa no Imóvel", "Stand", "Visita Espontânea",
    "Feirão Caixa 2026", "Evento Construtora", "Panfleto Centro", "Outdoor SC-401", "Rádio CBN", "TikTok Imóveis",
    "LinkedIn Orgânico", "YouTube Tour Virtual", "CRM Antigo Import", "Base Fria",
]


def build_variations_pool(target_unique: int = 238, seed: int = 42) -> list:
    rng = random.Random(seed)
    pool = list(dict.fromkeys(MESSY_VARIATIONS))
    suffixes = [" - Floripa", " (2025)", " (2026)", " - Vendas", " - Locação", " / Comercial", " *"]
    while len(pool) < target_unique:
        base = rng.choice(MESSY_VARIATIONS[:65])
        variant = f"{base}{rng.choice(suffixes)}"
        if variant not in pool:
            pool.append(variant)
    return pool[:target_unique]


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic dirty master data CSV.")
    parser.add_argument("--records", type=int, default=1758)
    parser.add_argument("--variations", type=int, default=238)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=str, default="examples/synthetic_data/raw_lead_sources.csv")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    pool = build_variations_pool(args.variations, args.seed)
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    with open(args.output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["record_id", "entity_name", "raw_lead_source"])
        writer.writeheader()
        for idx in range(1, args.records + 1):
            raw_val = pool[idx - 1] if idx <= len(pool) else rng.choice(pool)
            writer.writerow(
                {
                    "record_id": f"REC-{idx:05d}",
                    "entity_name": f"Opportunity #{idx}",
                    "raw_lead_source": raw_val,
                }
            )

    print(f"Generated {args.records} records across {len(pool)} unique variations at {args.output}")


if __name__ == "__main__":
    main()
