#!/usr/bin/env python3
import asyncio
import sys
sys.path.append('/home/tyk/stock_score/apps/api')
from app.clients.edgar_client import EDGARClient

async def test():
    client = EDGARClient()
    print('Testing fixed EDGAR client...')
    result = await client.extract_leading_indicators('AAPL')
    print('\nFinal result:')
    print('Status:', result.get('status'))
    print('CIK:', result.get('cik'))
    print('Filings analyzed:', len(result.get('filings_analyzed', [])))
    print('Indicators:', list(result.get('indicators', {}).keys()))
    if result.get('indicators'):
        for k, v in result.get('indicators', {}).items():
            print(f'  {k}: ${v:,.0f}')

if __name__ == '__main__':
    asyncio.run(test())
