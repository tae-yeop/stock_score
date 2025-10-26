from __future__ import annotations

from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field
from datetime import datetime


class ExtractedMetric(BaseModel):
    """Single extracted metric from PDF"""
    metric_name: str  # e.g., "RPO", "Backlog", "NRR"
    raw_value: Optional[float] = None
    value_text: str  # Original text found in PDF
    confidence: float = Field(..., ge=0.0, le=1.0)  # Extraction confidence
    context: str  # Surrounding text for verification
    page_number: int
    position: Dict[str, float]  # x, y coordinates
    currency: Optional[str] = None
    unit: Optional[str] = None  # e.g., "millions", "billions"


class PDFExtractionResult(BaseModel):
    """Result of PDF processing"""
    document_id: str
    ticker: str
    document_type: Literal["10-K", "10-Q", "8-K", "IR-presentation", "earnings-transcript", "other"]
    filing_date: Optional[str] = None
    quarter: Optional[str] = None
    year: Optional[int] = None
    
    # Extraction results
    extracted_metrics: List[ExtractedMetric] = Field(default_factory=list)
    extraction_summary: Dict[str, Any] = Field(default_factory=dict)
    
    # Processing metadata
    total_pages: int
    processing_time_seconds: float
    extraction_method: str  # e.g., "pdfplumber", "pymupdf"
    nlp_model: str = "rule_based"
    
    # Quality indicators
    text_quality_score: float = Field(..., ge=0.0, le=1.0)
    extraction_confidence: float = Field(..., ge=0.0, le=1.0)
    manual_review_required: bool = False
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.now)
    reviewed_at: Optional[datetime] = None
    approved_at: Optional[datetime] = None


class PDFUploadRequest(BaseModel):
    """Request to upload and process PDF"""
    ticker: str
    document_type: str
    filing_date: Optional[str] = None
    quarter: Optional[str] = None
    year: Optional[int] = None
    extract_metrics: List[str] = Field(default_factory=list)  # Specific metrics to extract


class PDFReviewAction(BaseModel):
    """Action taken during manual review"""
    document_id: str
    metric_name: str
    action: Literal["approve", "reject", "modify"]
    corrected_value: Optional[float] = None
    reviewer_notes: Optional[str] = None
    reviewer_id: str = "system"


class PDFExtractionQueue(BaseModel):
    """Queue item for PDF processing"""
    queue_id: str
    ticker: str
    document_url: str
    priority: int = 5  # 1-10, higher = more urgent
    retry_count: int = 0
    max_retries: int = 3
    
    # Scheduling
    scheduled_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    # Status
    status: Literal["pending", "processing", "completed", "failed", "cancelled"]
    error_message: Optional[str] = None


class CompanyIRSources(BaseModel):
    """Company IR page sources for monitoring"""
    ticker: str
    company_name: str
    ir_base_url: str
    
    # Document patterns
    quarterly_earnings_pattern: Optional[str] = None
    annual_report_pattern: Optional[str] = None
    presentation_pattern: Optional[str] = None
    
    # Monitoring settings
    check_frequency_days: int = 30
    last_checked: Optional[datetime] = None
    active: bool = True
    
    # Detection patterns
    metric_keywords: Dict[str, List[str]] = Field(default_factory=dict)


class PDFMonitoringResult(BaseModel):
    """Result of IR page monitoring"""
    ticker: str
    check_timestamp: datetime
    new_documents_found: int
    documents_queued: int
    
    # Found documents
    new_documents: List[Dict[str, str]] = Field(default_factory=list)
    
    # Status
    check_successful: bool = True
    error_message: Optional[str] = None

