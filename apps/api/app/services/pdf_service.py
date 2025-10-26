from __future__ import annotations

import io
import re
import asyncio
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import uuid

import pdfplumber
import fitz  # PyMuPDF
import httpx
from bs4 import BeautifulSoup

from ..models.pdf_models import (
    PDFExtractionResult, ExtractedMetric, PDFUploadRequest,
    PDFExtractionQueue, CompanyIRSources, PDFMonitoringResult
)

logger = logging.getLogger(__name__)


class PDFProcessor:
    """Main PDF processing service for extracting leading indicators"""
    
    def __init__(self):
        self.extraction_patterns = self._build_extraction_patterns()
        self.processing_queue: List[PDFExtractionQueue] = []
        
    def _build_extraction_patterns(self) -> Dict[str, Dict[str, Any]]:
        """Build regex patterns for extracting leading indicators"""
        
        return {
            "rpo": {
                "patterns": [
                    r"remaining\s+performance\s+obligations?\s*:?\s*\$?\s*([\d,\.]+)",
                    r"rpo\s*:?\s*\$?\s*([\d,\.]+)",
                    r"deferred\s+revenue\s*:?\s*\$?\s*([\d,\.]+)",
                    r"contract\s+liabilities\s*:?\s*\$?\s*([\d,\.]+)"
                ],
                "context_window": 100,
                "units": ["millions", "billions", "thousands"],
                "confidence_threshold": 0.7
            },
            "backlog": {
                "patterns": [
                    r"backlog\s*:?\s*\$?\s*([\d,\.]+)",
                    r"contract\s+backlog\s*:?\s*\$?\s*([\d,\.]+)",
                    r"order\s+backlog\s*:?\s*\$?\s*([\d,\.]+)",
                    r"unfulfilled\s+orders?\s*:?\s*\$?\s*([\d,\.]+)"
                ],
                "context_window": 100,
                "units": ["millions", "billions"],
                "confidence_threshold": 0.7
            },
            "book_to_bill": {
                "patterns": [
                    r"book[- ]?to[- ]?bill\s*:?\s*([\d\.]+)",
                    r"book\/bill\s*:?\s*([\d\.]+)",
                    r"orders?\s+to\s+billing\s*:?\s*([\d\.]+)"
                ],
                "context_window": 80,
                "units": ["ratio"],
                "confidence_threshold": 0.8
            },
            "nrr": {
                "patterns": [
                    r"net\s+revenue\s+retention\s*:?\s*([\d\.]+)%?",
                    r"nrr\s*:?\s*([\d\.]+)%?",
                    r"net\s+retention\s+rate\s*:?\s*([\d\.]+)%?"
                ],
                "context_window": 80,
                "units": ["percent"],
                "confidence_threshold": 0.8
            },
            "tcv": {
                "patterns": [
                    r"total\s+contract\s+value\s*:?\s*\$?\s*([\d,\.]+)",
                    r"tcv\s*:?\s*\$?\s*([\d,\.]+)",
                    r"aggregate\s+contract\s+value\s*:?\s*\$?\s*([\d,\.]+)"
                ],
                "context_window": 100,
                "units": ["millions", "billions"],
                "confidence_threshold": 0.7
            },
            "deferred_revenue": {
                "patterns": [
                    r"deferred\s+revenue\s*:?\s*\$?\s*([\d,\.]+)",
                    r"unearned\s+revenue\s*:?\s*\$?\s*([\d,\.]+)",
                    r"advance\s+payments?\s*:?\s*\$?\s*([\d,\.]+)"
                ],
                "context_window": 100,
                "units": ["millions", "billions", "thousands"],
                "confidence_threshold": 0.7
            }
        }
    
    async def process_pdf_from_bytes(
        self, 
        pdf_bytes: bytes, 
        request: PDFUploadRequest
    ) -> PDFExtractionResult:
        """Process PDF from bytes and extract metrics"""
        
        document_id = str(uuid.uuid4())
        start_time = datetime.now()
        
        try:
            # Try multiple extraction methods
            extraction_results = []
            
            # Method 1: pdfplumber (better for tables)
            try:
                pdfplumber_results = await self._extract_with_pdfplumber(pdf_bytes, request)
                extraction_results.extend(pdfplumber_results)
            except Exception as e:
                logger.warning(f"pdfplumber extraction failed: {e}")
            
            # Method 2: PyMuPDF (better for layout)
            try:
                pymupdf_results = await self._extract_with_pymupdf(pdf_bytes, request)
                extraction_results.extend(pymupdf_results)
            except Exception as e:
                logger.warning(f"PyMuPDF extraction failed: {e}")
            
            # Deduplicate and score results
            final_metrics = self._deduplicate_metrics(extraction_results)
            
            # Calculate quality scores
            text_quality = self._calculate_text_quality_score(pdf_bytes)
            extraction_confidence = self._calculate_extraction_confidence(final_metrics)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return PDFExtractionResult(
                document_id=document_id,
                ticker=request.ticker,
                document_type=request.document_type,
                filing_date=request.filing_date,
                quarter=request.quarter,
                year=request.year,
                extracted_metrics=final_metrics,
                extraction_summary=self._create_extraction_summary(final_metrics),
                total_pages=self._get_page_count(pdf_bytes),
                processing_time_seconds=processing_time,
                extraction_method="hybrid",
                text_quality_score=text_quality,
                extraction_confidence=extraction_confidence,
                manual_review_required=extraction_confidence < 0.7
            )
            
        except Exception as e:
            logger.error(f"PDF processing failed: {e}")
            raise Exception(f"Failed to process PDF: {str(e)}")
    
    async def _extract_with_pdfplumber(
        self, 
        pdf_bytes: bytes, 
        request: PDFUploadRequest
    ) -> List[ExtractedMetric]:
        """Extract metrics using pdfplumber"""
        
        extracted_metrics = []
        
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page_num, page in enumerate(pdf.pages):
                text = page.extract_text()
                if not text:
                    continue
                
                # Extract metrics from this page
                page_metrics = self._extract_metrics_from_text(
                    text, page_num + 1, request.extract_metrics
                )
                extracted_metrics.extend(page_metrics)
        
        return extracted_metrics
    
    async def _extract_with_pymupdf(
        self, 
        pdf_bytes: bytes, 
        request: PDFUploadRequest
    ) -> List[ExtractedMetric]:
        """Extract metrics using PyMuPDF"""
        
        extracted_metrics = []
        
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        
        for page_num in range(doc.page_count):
            page = doc[page_num]
            text = page.get_text()
            
            if not text:
                continue
            
            # Extract metrics from this page
            page_metrics = self._extract_metrics_from_text(
                text, page_num + 1, request.extract_metrics
            )
            extracted_metrics.extend(page_metrics)
        
        doc.close()
        return extracted_metrics
    
    def _extract_metrics_from_text(
        self, 
        text: str, 
        page_num: int, 
        target_metrics: List[str] = None
    ) -> List[ExtractedMetric]:
        """Extract metrics from text using regex patterns"""
        
        extracted = []
        text_lower = text.lower()
        
        # If no specific metrics requested, extract all
        if not target_metrics:
            target_metrics = list(self.extraction_patterns.keys())
        
        for metric_name in target_metrics:
            if metric_name not in self.extraction_patterns:
                continue
                
            pattern_config = self.extraction_patterns[metric_name]
            
            for pattern in pattern_config["patterns"]:
                matches = re.finditer(pattern, text_lower, re.IGNORECASE)
                
                for match in matches:
                    try:
                        # Extract numeric value
                        value_str = match.group(1).replace(",", "")
                        raw_value = float(value_str)
                        
                        # Get context around the match
                        start = max(0, match.start() - pattern_config["context_window"])
                        end = min(len(text), match.end() + pattern_config["context_window"])
                        context = text[start:end].strip()
                        
                        # Calculate confidence based on context
                        confidence = self._calculate_match_confidence(
                            metric_name, match, context, pattern_config
                        )
                        
                        if confidence >= pattern_config["confidence_threshold"]:
                            # Detect units and currency
                            unit, currency = self._detect_units_and_currency(context)
                            
                            extracted.append(ExtractedMetric(
                                metric_name=metric_name,
                                raw_value=raw_value,
                                value_text=match.group(0),
                                confidence=confidence,
                                context=context,
                                page_number=page_num,
                                position={"x": 0, "y": 0},  # Simplified for now
                                currency=currency,
                                unit=unit
                            ))
                            
                    except (ValueError, IndexError) as e:
                        logger.debug(f"Failed to parse match for {metric_name}: {e}")
                        continue
        
        return extracted
    
    def _calculate_match_confidence(
        self, 
        metric_name: str, 
        match: re.Match, 
        context: str, 
        config: Dict[str, Any]
    ) -> float:
        """Calculate confidence score for a regex match"""
        
        base_confidence = 0.5
        
        # Boost confidence for exact metric name matches
        if metric_name.lower() in context.lower():
            base_confidence += 0.2
        
        # Boost for financial context keywords
        financial_keywords = ["million", "billion", "thousand", "$", "revenue", "quarter"]
        keyword_count = sum(1 for keyword in financial_keywords if keyword in context.lower())
        base_confidence += min(0.2, keyword_count * 0.05)
        
        # Penalize if the number seems unrealistic
        try:
            value = float(match.group(1).replace(",", ""))
            if metric_name in ["book_to_bill", "nrr"]:
                # Ratio or percentage metrics
                if 0.1 <= value <= 300:  # Reasonable range
                    base_confidence += 0.1
                else:
                    base_confidence -= 0.2
            else:
                # Dollar amount metrics
                if 0.1 <= value <= 100000:  # Reasonable range in millions/billions
                    base_confidence += 0.1
                else:
                    base_confidence -= 0.1
        except (ValueError, IndexError):
            base_confidence -= 0.1
        
        return max(0.0, min(1.0, base_confidence))
    
    def _detect_units_and_currency(self, context: str) -> Tuple[Optional[str], Optional[str]]:
        """Detect units and currency from context"""
        
        context_lower = context.lower()
        
        # Detect currency
        currency = None
        if "$" in context or "dollar" in context_lower:
            currency = "USD"
        elif "€" in context or "euro" in context_lower:
            currency = "EUR"
        
        # Detect units
        unit = None
        if "billion" in context_lower:
            unit = "billions"
        elif "million" in context_lower:
            unit = "millions"
        elif "thousand" in context_lower:
            unit = "thousands"
        elif "%" in context or "percent" in context_lower:
            unit = "percent"
        
        return unit, currency
    
    def _deduplicate_metrics(self, metrics: List[ExtractedMetric]) -> List[ExtractedMetric]:
        """Remove duplicate metrics, keeping highest confidence"""
        
        # Group by metric name
        grouped = {}
        for metric in metrics:
            key = metric.metric_name
            if key not in grouped:
                grouped[key] = []
            grouped[key].append(metric)
        
        # Keep best metric for each type
        final_metrics = []
        for metric_name, candidates in grouped.items():
            # Sort by confidence, then by page number (earlier pages preferred)
            candidates.sort(key=lambda x: (-x.confidence, x.page_number))
            final_metrics.append(candidates[0])
        
        return final_metrics
    
    def _calculate_text_quality_score(self, pdf_bytes: bytes) -> float:
        """Calculate overall text extraction quality score"""
        
        try:
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                total_chars = 0
                extractable_chars = 0
                
                for page in pdf.pages[:5]:  # Check first 5 pages
                    text = page.extract_text()
                    if text:
                        total_chars += len(text)
                        # Count alphabetic characters (good text)
                        extractable_chars += sum(1 for c in text if c.isalnum() or c.isspace())
                
                if total_chars == 0:
                    return 0.0
                
                return min(1.0, extractable_chars / total_chars)
                
        except Exception:
            return 0.5  # Default if we can't assess quality
    
    def _calculate_extraction_confidence(self, metrics: List[ExtractedMetric]) -> float:
        """Calculate overall extraction confidence"""
        
        if not metrics:
            return 0.0
        
        avg_confidence = sum(m.confidence for m in metrics) / len(metrics)
        return avg_confidence
    
    def _create_extraction_summary(self, metrics: List[ExtractedMetric]) -> Dict[str, Any]:
        """Create summary of extraction results"""
        
        summary = {
            "total_metrics_found": len(metrics),
            "metrics_by_type": {},
            "average_confidence": 0.0,
            "high_confidence_count": 0
        }
        
        if metrics:
            # Count by type
            for metric in metrics:
                metric_type = metric.metric_name
                if metric_type not in summary["metrics_by_type"]:
                    summary["metrics_by_type"][metric_type] = 0
                summary["metrics_by_type"][metric_type] += 1
            
            # Calculate averages
            summary["average_confidence"] = sum(m.confidence for m in metrics) / len(metrics)
            summary["high_confidence_count"] = sum(1 for m in metrics if m.confidence >= 0.8)
        
        return summary
    
    def _get_page_count(self, pdf_bytes: bytes) -> int:
        """Get total page count of PDF"""
        
        try:
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                return len(pdf.pages)
        except Exception:
            return 0


class IRPageMonitor:
    """Monitor company IR pages for new documents"""
    
    def __init__(self):
        self.company_sources: Dict[str, CompanyIRSources] = {}
        
    async def add_company_source(self, source: CompanyIRSources):
        """Add company IR source for monitoring"""
        self.company_sources[source.ticker] = source
    
    async def check_for_new_documents(self, ticker: str) -> PDFMonitoringResult:
        """Check a company's IR page for new documents"""
        
        if ticker not in self.company_sources:
            return PDFMonitoringResult(
                ticker=ticker,
                check_timestamp=datetime.now(),
                new_documents_found=0,
                documents_queued=0,
                check_successful=False,
                error_message="Company not configured for monitoring"
            )
        
        source = self.company_sources[ticker]
        
        try:
            # Scrape IR page for new documents
            new_docs = await self._scrape_ir_page(source)
            
            # Queue documents for processing
            queued_count = 0
            for doc in new_docs:
                # Add to processing queue (simplified)
                queued_count += 1
            
            # Update last checked timestamp
            source.last_checked = datetime.now()
            
            return PDFMonitoringResult(
                ticker=ticker,
                check_timestamp=datetime.now(),
                new_documents_found=len(new_docs),
                documents_queued=queued_count,
                new_documents=new_docs,
                check_successful=True
            )
            
        except Exception as e:
            logger.error(f"Failed to check IR page for {ticker}: {e}")
            return PDFMonitoringResult(
                ticker=ticker,
                check_timestamp=datetime.now(),
                new_documents_found=0,
                documents_queued=0,
                check_successful=False,
                error_message=str(e)
            )
    
    async def _scrape_ir_page(self, source: CompanyIRSources) -> List[Dict[str, str]]:
        """Scrape company IR page for documents"""
        
        found_docs = []
        
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.get(source.ir_base_url)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Look for PDF links
                pdf_links = soup.find_all('a', href=re.compile(r'\.pdf$', re.I))
                
                for link in pdf_links[:10]:  # Limit to first 10 PDFs
                    href = link.get('href')
                    text = link.get_text(strip=True)
                    
                    # Simple document type detection
                    doc_type = "other"
                    if any(term in text.lower() for term in ["10-k", "annual"]):
                        doc_type = "10-K"
                    elif any(term in text.lower() for term in ["10-q", "quarterly"]):
                        doc_type = "10-Q"
                    elif any(term in text.lower() for term in ["8-k", "current"]):
                        doc_type = "8-K"
                    elif any(term in text.lower() for term in ["presentation", "slides"]):
                        doc_type = "IR-presentation"
                    
                    found_docs.append({
                        "url": href,
                        "title": text,
                        "type": doc_type,
                        "found_date": datetime.now().isoformat()
                    })
        
        except Exception as e:
            logger.error(f"Failed to scrape IR page {source.ir_base_url}: {e}")
        
        return found_docs

