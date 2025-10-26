#!/usr/bin/env python3
import asyncio
import aiohttp
import json

async def test_edgar():
    headers = {'User-Agent': 'stock_score/1.0 (contact@example.com)'}
    
    # Test 1: Company tickers
    print('=== Testing Company Tickers ===')
    async with aiohttp.ClientSession() as session:
        url = 'https://www.sec.gov/files/company_tickers.json'
        async with session.get(url, headers=headers) as response:
            print(f'Status: {response.status}')
            if response.status == 200:
                data = await response.json()
                print(f'Data type: {type(data)}')
                print(f'Keys: {list(data.keys())[:5]}')
                
                # Find AAPL
                cik = None
                for key, entry in data.items():
                    if entry.get('ticker', '').upper() == 'AAPL':
                        print(f'Found AAPL: CIK={entry.get("cik_str")}')
                        cik = str(entry.get('cik_str', '')).zfill(10)
                        print(f'Padded CIK: {cik}')
                        break
                
                if not cik:
                    print('AAPL not found!')
                    return
    
    # Test 2: XBRL data
    print('\n=== Testing XBRL Data ===')
    async with aiohttp.ClientSession() as session:
        url = f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json'
        async with session.get(url, headers=headers) as response:
            print(f'XBRL Status: {response.status}')
            if response.status == 200:
                data = await response.json()
                us_gaap = data.get('facts', {}).get('us-gaap', {})
                print(f'US-GAAP keys: {len(us_gaap)}')
                
                # Check for deferred revenue
                if 'DeferredRevenueCurrent' in us_gaap:
                    print('Found DeferredRevenueCurrent!')
                    dr_data = us_gaap['DeferredRevenueCurrent']
                    if 'units' in dr_data and 'USD' in dr_data['units']:
                        usd_data = dr_data['units']['USD']
                        if usd_data:
                            latest = max(usd_data, key=lambda x: x.get('end', ''))
                            print(f'Latest deferred revenue: ${latest.get("val", 0):,}')
                else:
                    print('DeferredRevenueCurrent not found')
            else:
                print(f'XBRL fetch failed: {response.status}')

if __name__ == '__main__':
    asyncio.run(test_edgar())
