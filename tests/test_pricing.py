"""Keep duplicated public price tables aligned with recorded live challenges.

Refresh the public, credential-free fixture when verifying new API prices.
These are payment challenges, not proof of execution or metering units.
"""
import json
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = json.loads((ROOT / 'tests/fixtures/pricing-live.json').read_text())
NAMES = {
    '/v1/ai/tts': 'Text-to-Speech',
    '/v1/agents/resources/images/generate': 'Image Generation',
    '/v1/agents/resources/embeddings': 'Embeddings',
    '/v1/agents/resources/vision/analyze': 'Vision',
    '/v1/comms/email/send': 'Email',
    '/v1/agents/resources/search': 'Web Search',
}


def table_rows(filename):
    return [
        [cell.strip() for cell in line.strip('|').split('|')]
        for line in (ROOT / filename).read_text().splitlines()
        if line.startswith('| ')
    ]


class PricingTests(unittest.TestCase):
    def test_tables_match_live_challenges(self):
        for filename in ('README.md', 'docs/pricing.md', 'docs/api-reference.md'):
            self.assertIn('Last verified: ' + SNAPSHOT['last_verified'], (ROOT / filename).read_text())

        readme = table_rows('README.md')
        pricing = table_rows('docs/pricing.md')
        reference = table_rows('docs/api-reference.md')
        for response in SNAPSHOT['responses']:
            if response['status'] != 402:
                continue
            endpoint = response['endpoint']
            payload = response.get('request_body', SNAPSHOT['request_body'])
            is_hd = payload.get('quality') == 'hd'
            label = NAMES[endpoint] + (' (HD)' if is_hd else '')
            with self.subTest(resource=label):
                usd = Decimal(str(response['credits_cost']))
                self.assertEqual(usd * 1000000, Decimal(response['usdc_amount']))
                karma = f'{(usd * 1000).normalize():f} ₭'
                for rows in (readme, pricing):
                    self.assertEqual([row[1] for row in rows if row[0] == label], [karma])
                    self.assertEqual([Decimal(row[-1][1:]) for row in rows if row[0] == label], [usd])
                self.assertIn(
                    usd,
                    [
                        Decimal(row[-1][1:]) for row in pricing
                        if row[:2] == ['POST', f'`{endpoint}`'] and row[-2] == karma
                    ],
                )
                if not is_hd:
                    self.assertEqual(
                        [row[2] for row in reference if row[:2] == ['`POST`', f'`{endpoint}`']],
                        [f'{karma} observed request challenge'],
                    )
