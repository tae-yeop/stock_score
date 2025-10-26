"""
SEC EDGAR API client for automatic financial statement analysis.
Extracts leading indicators from 10-K and 10-Q filings.
"""

import asyncio
import aiohttp
import json
import re
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
import logging

logger = logging.getLogger(__name__)


class EDGARClient:
    """SEC EDGAR API client for financial data extraction"""
    
    def __init__(self, user_agent: str = "stock_score/1.0 (contact@example.com)"):
        self.base_url = "https://data.sec.gov"
        self.www_base_url = "https://www.sec.gov"
        self.user_agent = user_agent
        # SEC EDGAR requires a proper User-Agent
        self.headers = {
            "User-Agent": user_agent,
            "Accept": "application/json",
            "Accept-Encoding": "gzip, deflate"
        }
    
    async def get_company_cik(self, ticker: str) -> Optional[str]:
        """Get CIK number for a ticker symbol with robust fallbacks"""
        normalized = ticker.upper().strip()
        try:
            async with aiohttp.ClientSession() as session:
                # Primary: www.sec.gov (correct location for company_tickers.json)
                urls = [
                    f"{self.www_base_url}/files/company_tickers.json",
                    # Fallback (historical alternative structure)
                    f"{self.www_base_url}/files/company_tickers_exchange.json",
                ]
                for url in urls:
                    try:
                        async with session.get(url, headers=self.headers) as response:
                            if response.status != 200:
                                logger.warning(f"Company tickers fetch failed ({response.status}) at {url}")
                                continue
                            data = await response.json()

                            # Format 1: dict with numeric keys -> { 'ticker': 'AAPL', 'cik_str': 320193 }
                            if isinstance(data, dict) and all(k.isdigit() for k in data.keys()):
                                for entry in data.values():
                                    if str(entry.get('ticker', '')).upper() == normalized:
                                        cik = str(entry.get('cik_str', '')).zfill(10)
                                        return cik

                            # Format 2: { fields: [...], data: [[cik, ticker, title], ...] }
                            if isinstance(data, dict) and 'fields' in data and 'data' in data:
                                fields = data.get('fields', [])
                                idx_ticker = fields.index('ticker') if 'ticker' in fields else None
                                idx_cik = fields.index('cik') if 'cik' in fields else None
                                if idx_ticker is not None and idx_cik is not None:
                                    for row in data.get('data', []):
                                        try:
                                            if str(row[idx_ticker]).upper() == normalized:
                                                return str(row[idx_cik]).zfill(10)
                                        except Exception:
                                            continue

                            # Format 3: list of dicts
                            if isinstance(data, list):
                                for entry in data:
                                    if str(entry.get('ticker', '')).upper() == normalized:
                                        cik_val = entry.get('cik') or entry.get('cik_str') or entry.get('CIK')
                                        if cik_val is not None:
                                            return str(cik_val).zfill(10)
                    except Exception as e:
                        logger.warning(f"Error parsing company tickers from {url}: {e}")

                logger.warning(f"Ticker {ticker} not found in SEC database (after all fallbacks)")
                return None

        except Exception as e:
            logger.error(f"Error getting CIK for {ticker}: {str(e)}")
            return None
    
    async def get_recent_filings(
        self, 
        cik: str, 
        form_types: List[str] = ["10-K", "10-Q", "8-K"], 
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """Get recent SEC filings for a company"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/submissions/CIK{cik}.json"
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        filings = data.get('filings', {}).get('recent', {})
                        
                        # Extract relevant filings
                        recent_filings = []
                        forms = filings.get('form', [])
                        accession_numbers = filings.get('accessionNumber', [])
                        filing_dates = filings.get('filingDate', [])
                        report_dates = filings.get('reportDate', [])
                        
                        logger.info(f"Found {len(forms)} total filings for CIK {cik}")
                        logger.info(f"Recent forms: {forms[:10]}")
                        
                        for i, form in enumerate(forms):
                            if form in form_types and len(recent_filings) < limit:
                                recent_filings.append({
                                    'form_type': form,
                                    'accession_number': accession_numbers[i] if i < len(accession_numbers) else None,
                                    'filing_date': filing_dates[i] if i < len(filing_dates) else None,
                                    'report_date': report_dates[i] if i < len(report_dates) else None
                                })
                                logger.info(f"Added filing: {form} - {accession_numbers[i] if i < len(accession_numbers) else 'N/A'}")
                        
                        logger.info(f"Returning {len(recent_filings)} relevant filings")
                        return recent_filings[:limit]
                    else:
                        logger.error(f"Failed to fetch filings: {response.status}")
                        return []
                        
        except Exception as e:
            logger.error(f"Error getting filings for CIK {cik}: {str(e)}")
            return []
    
    async def extract_leading_indicators(
        self, 
        ticker: str, 
        max_filings: int = 3
    ) -> Dict[str, Any]:
        """
        Extract leading indicators from recent SEC filings.
        Returns RPO, Backlog, Book-to-Bill, NRR, TCV, Deferred Revenue etc.
        """
        try:
            logger.info(f"Starting extraction for ticker: {ticker}")
            
            # Get CIK first
            cik = await self.get_company_cik(ticker)
            if not cik:
                logger.error(f"CIK not found for ticker: {ticker}")
                return {
                    'ticker': ticker,
                    'status': 'error',
                    'error': 'Ticker not found in SEC database',
                    'indicators': {}
                }
            
            logger.info(f"Found CIK {cik} for ticker {ticker}")
            
            # Get recent filings
            filings = await self.get_recent_filings(cik, limit=max_filings)
            if not filings:
                logger.warning(f"No recent filings found for CIK {cik}")
                # Even if no recent filings, try XBRL companyfacts directly
                logger.info("Attempting direct XBRL extraction...")
                xbrl_indicators = await self._extract_from_xbrl(cik, "")
                if xbrl_indicators:
                    logger.info(f"Found XBRL indicators: {list(xbrl_indicators.keys())}")
                    return {
                        'ticker': ticker,
                        'cik': cik,
                        'status': 'success',
                        'extracted_at': datetime.now().isoformat(),
                        'filings_analyzed': [{'form_type': 'XBRL', 'filing_date': 'N/A', 'report_date': 'N/A', 'indicators_found': list(xbrl_indicators.keys())}],
                        'indicators': xbrl_indicators
                    }
                else:
                    return {
                        'ticker': ticker,
                        'status': 'error',
                        'error': 'No recent filings found and no XBRL data available',
                        'indicators': {}
                    }
            
            logger.info(f"Found {len(filings)} recent filings")
            
            # Extract indicators from filings
            extracted_indicators = {}
            filing_details = []
            
            for filing in filings:
                try:
                    indicators = await self._extract_from_filing(
                        cik, filing['accession_number'], filing['form_type']
                    )
                    
                    if indicators:
                        extracted_indicators.update(indicators)
                        filing_details.append({
                            'form_type': filing['form_type'],
                            'filing_date': filing['filing_date'],
                            'report_date': filing['report_date'],
                            'indicators_found': list(indicators.keys())
                        })
                        logger.info(f"Extracted {len(indicators)} indicators from {filing['form_type']}")
                    
                    # Add small delay to be respectful to SEC servers
                    await asyncio.sleep(0.1)
                    
                except Exception as e:
                    logger.warning(f"Error extracting from filing {filing['accession_number']}: {str(e)}")
                    continue
            
            # If no indicators from filings, try XBRL directly
            if not extracted_indicators:
                logger.info("No indicators from filings, trying direct XBRL...")
                xbrl_indicators = await self._extract_from_xbrl(cik, "")
                if xbrl_indicators:
                    extracted_indicators = xbrl_indicators
                    filing_details.append({
                        'form_type': 'XBRL',
                        'filing_date': 'N/A',
                        'report_date': 'N/A',
                        'indicators_found': list(xbrl_indicators.keys())
                    })
            
            logger.info(f"Final extraction result: {len(extracted_indicators)} indicators")
            
            return {
                'ticker': ticker,
                'cik': cik,
                'status': 'success',
                'extracted_at': datetime.now().isoformat(),
                'filings_analyzed': filing_details,
                'indicators': extracted_indicators
            }
            
        except Exception as e:
            logger.error(f"Error extracting leading indicators for {ticker}: {str(e)}")
            return {
                'ticker': ticker,
                'status': 'error',
                'error': str(e),
                'indicators': {}
            }
    
    async def _extract_from_filing(
        self, 
        cik: str, 
        accession_number: str, 
        form_type: str
    ) -> Dict[str, float]:
        """Extract specific indicators from a single filing"""
        try:
            # Clean accession number (remove dashes)
            clean_accession = accession_number.replace('-', '')
            
            # Try to get XBRL data first
            xbrl_indicators = await self._extract_from_xbrl(cik, clean_accession)
            if xbrl_indicators:
                return xbrl_indicators
            
            # Fallback to HTML parsing
            html_indicators = await self._extract_from_html(cik, clean_accession)
            return html_indicators
            
        except Exception as e:
            logger.warning(f"Error extracting from filing {accession_number}: {str(e)}")
            return {}
    
    async def _extract_from_xbrl(self, cik: str, clean_accession: str = "") -> Dict[str, float]:
        """Extract indicators from XBRL data"""
        try:
            async with aiohttp.ClientSession() as session:
                # Look for companyfacts.json which contains XBRL data
                url = f"{self.base_url}/api/xbrl/companyfacts/CIK{cik}.json"
                logger.info(f"Fetching XBRL data from: {url}")
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        logger.info(f"Successfully fetched XBRL data for CIK {cik}")
                        return self._parse_xbrl_indicators(data)
                    else:
                        logger.warning(f"XBRL fetch failed with status {response.status}")
                        return {}
        except Exception as e:
            logger.warning(f"Error extracting XBRL data: {str(e)}")
            return {}
    
    async def _extract_from_html(self, cik: str, clean_accession: str) -> Dict[str, float]:
        """Extract indicators from HTML filing using text pattern matching"""
        try:
            async with aiohttp.ClientSession() as session:
                # Get the filing index to find documents
                url = f"{self.base_url}/Archives/edgar/data/{cik}/{clean_accession}/index.json"
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        index_data = await response.json()
                        
                        # Find the main filing document (usually the .htm file)
                        main_doc = None
                        for item in index_data.get('directory', {}).get('item', []):
                            if item.get('name', '').endswith('.htm'):
                                main_doc = item['name']
                                break
                        
                        if main_doc:
                            # Get the HTML content
                            doc_url = f"{self.base_url}/Archives/edgar/data/{cik}/{clean_accession}/{main_doc}"
                            async with session.get(doc_url, headers=self.headers) as doc_response:
                                if doc_response.status == 200:
                                    html_content = await doc_response.text()
                                    return self._parse_html_indicators(html_content)
                        
                        return {}
                    else:
                        return {}
        except Exception as e:
            logger.warning(f"Error extracting HTML data: {str(e)}")
            return {}
    
    def _parse_xbrl_indicators(self, xbrl_data: Dict) -> Dict[str, float]:
        """Parse XBRL data to extract leading indicators"""
        indicators = {}
        
        try:
            facts = xbrl_data.get('facts', {})
            us_gaap = facts.get('us-gaap', {})
            
            logger.info(f"Available US-GAAP facts: {list(us_gaap.keys())[:20]}")
            
            # Look for common XBRL tags related to leading indicators
            xbrl_mappings = {
                'deferred_revenue': [
                    'DeferredRevenueCurrent',
                    'DeferredRevenue',
                    'ContractWithCustomerLiability',
                    'ContractWithCustomerLiabilityCurrent',
                    'DeferredRevenueAndCredits'
                ],
                'remaining_performance_obligations': [
                    'RemainingPerformanceObligations',
                    'RemainingPerformanceObligationsCurrent',
                    'ContractWithCustomerLiability'
                ],
                'contract_assets': [
                    'ContractWithCustomerAsset',
                    'ContractAssetNet'
                ]
            }
            
            for indicator_name, xbrl_tags in xbrl_mappings.items():
                for tag in xbrl_tags:
                    if tag in us_gaap:
                        logger.info(f"Found XBRL tag: {tag}")
                        # Get the most recent value
                        tag_data = us_gaap[tag]
                        
                        # Handle the direct structure: tag_data has 'units' key directly
                        if isinstance(tag_data, dict) and 'units' in tag_data:
                            for unit_type, unit_data in tag_data['units'].items():
                                if unit_type == 'USD' and isinstance(unit_data, list) and unit_data:
                                    # Get most recent value by end date
                                    try:
                                        latest_value = max(unit_data, key=lambda x: x.get('end', ''))
                                        value = float(latest_value.get('val', 0))
                                        if value > 0:
                                            indicators[indicator_name] = value
                                            logger.info(f"Extracted {indicator_name}: {value:,} from {tag}")
                                            break
                                    except (ValueError, TypeError) as e:
                                        logger.warning(f"Error parsing value for {tag}: {e}")
                                        continue
                            if indicator_name in indicators:
                                break
                        break
                if indicator_name in indicators:
                    break
            
            logger.info(f"Extracted indicators: {list(indicators.keys())}")
            
        except Exception as e:
            logger.warning(f"Error parsing XBRL indicators: {str(e)}")
        
        return indicators
    
    def _parse_html_indicators(self, html_content: str) -> Dict[str, float]:
        """Parse HTML content to extract leading indicators using pattern matching"""
        indicators = {}
        
        try:
            # Clean HTML and convert to text
            soup = BeautifulSoup(html_content, 'html.parser')
            text_content = soup.get_text()
            
            # Define regex patterns for common leading indicators
            patterns = {
                'remaining_performance_obligations': [
                    r'remaining\s+performance\s+obligations?\s*.*?[\$\s]*([0-9,]+\.?[0-9]*)\s*(?:million|billion)?',
                    r'RPO\s*.*?[\$\s]*([0-9,]+\.?[0-9]*)\s*(?:million|billion)?',
                    r'future\s+revenue\s*.*?[\$\s]*([0-9,]+\.?[0-9]*)\s*(?:million|billion)?'
                ],
                'deferred_revenue': [
                    r'deferred\s+revenue\s*.*?[\$\s]*([0-9,]+\.?[0-9]*)\s*(?:million|billion)?',
                    r'unearned\s+revenue\s*.*?[\$\s]*([0-9,]+\.?[0-9]*)\s*(?:million|billion)?'
                ],
                'backlog': [
                    r'backlog\s*.*?[\$\s]*([0-9,]+\.?[0-9]*)\s*(?:million|billion)?',
                    r'order\s+backlog\s*.*?[\$\s]*([0-9,]+\.?[0-9]*)\s*(?:million|billion)?'
                ],
                'total_contract_value': [
                    r'total\s+contract\s+value\s*.*?[\$\s]*([0-9,]+\.?[0-9]*)\s*(?:million|billion)?',
                    r'TCV\s*.*?[\$\s]*([0-9,]+\.?[0-9]*)\s*(?:million|billion)?'
                ],
                'net_revenue_retention': [
                    r'net\s+revenue\s+retention\s*.*?([0-9]+\.?[0-9]*)\s*%?',
                    r'NRR\s*.*?([0-9]+\.?[0-9]*)\s*%?'
                ]
            }
            
            for indicator_name, pattern_list in patterns.items():
                for pattern in pattern_list:
                    matches = re.finditer(pattern, text_content, re.IGNORECASE | re.DOTALL)
                    for match in matches:
                        try:
                            value_str = match.group(1).replace(',', '')
                            value = float(value_str)
                            
                            # Convert millions/billions to actual numbers
                            if 'million' in match.group(0).lower():
                                value *= 1_000_000
                            elif 'billion' in match.group(0).lower():
                                value *= 1_000_000_000
                            
                            indicators[indicator_name] = value
                            break
                        except (ValueError, IndexError):
                            continue
                    
                    if indicator_name in indicators:
                        break
            
        except Exception as e:
            logger.warning(f"Error parsing HTML indicators: {str(e)}")
        
        return indicators


# Helper function for the main app
async def get_auto_financials(ticker: str) -> Dict[str, Any]:
    """
    Main function to get automatic financial analysis for a ticker.
    This replaces the PDF upload functionality.
    """
    client = EDGARClient()
    return await client.extract_leading_indicators(ticker)
