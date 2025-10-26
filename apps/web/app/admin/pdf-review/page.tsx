"use client";

import { useState, useEffect } from 'react';

interface ExtractedMetric {
  metric_name: string;
  raw_value?: number;
  value_text: string;
  confidence: number;
  context: string;
  page_number: number;
  currency?: string;
  unit?: string;
}

interface PDFExtractionResult {
  document_id: string;
  ticker: string;
  document_type: string;
  filing_date?: string;
  quarter?: string;
  year?: number;
  extracted_metrics: ExtractedMetric[];
  extraction_summary: any;
  total_pages: number;
  processing_time_seconds: number;
  text_quality_score: number;
  extraction_confidence: number;
  manual_review_required: boolean;
  created_at: string;
  reviewed_at?: string;
  approved_at?: string;
}

function formatNum(val: any, decimals = 2): string {
  if (val == null) return '—';
  if (typeof val === 'number') return val.toFixed(decimals);
  return String(val);
}

function confidenceColor(confidence: number): string {
  if (confidence >= 0.8) return 'text-green-400';
  if (confidence >= 0.6) return 'text-yellow-400';
  return 'text-red-400';
}

function getMetricDisplayName(metricName: string): string {
  const names: Record<string, string> = {
    'rpo': 'Remaining Performance Obligations',
    'backlog': 'Contract Backlog',
    'book_to_bill': 'Book-to-Bill Ratio',
    'nrr': 'Net Revenue Retention',
    'tcv': 'Total Contract Value',
    'deferred_revenue': 'Deferred Revenue'
  };
  return names[metricName] || metricName.toUpperCase();
}

export default function PDFReviewPage() {
  const [extractions, setExtractions] = useState<PDFExtractionResult[]>([]);
  const [selectedExtraction, setSelectedExtraction] = useState<PDFExtractionResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [reviewLoading, setReviewLoading] = useState(false);
  const [message, setMessage] = useState('');

  useEffect(() => {
    fetchExtractions();
  }, []);

  async function fetchExtractions() {
    setLoading(true);
    try {
      const res = await fetch('http://localhost:8000/v1/pdf/extractions?review_required=true');
      if (res.ok) {
        const data = await res.json();
        setExtractions(data.extraction_results || []);
      }
    } catch (e) {
      console.error('Failed to fetch extractions:', e);
      setMessage('❌ Failed to load PDF extractions');
    } finally {
      setLoading(false);
    }
  }

  async function reviewMetric(documentId: string, metricName: string, action: string, correctedValue?: number) {
    setReviewLoading(true);
    setMessage('');

    try {
      const review = {
        document_id: documentId,
        metric_name: metricName,
        action: action,
        corrected_value: correctedValue,
        reviewer_notes: `${action} action via web UI`,
        reviewer_id: 'web_admin'
      };

      const res = await fetch('http://localhost:8000/v1/pdf/review', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(review),
      });

      if (res.ok) {
        setMessage(`✅ ${action} action applied successfully`);
        await fetchExtractions(); // Refresh list
        
        // Refresh selected extraction
        if (selectedExtraction?.document_id === documentId) {
          const updatedRes = await fetch(`http://localhost:8000/v1/pdf/extractions/${documentId}`);
          if (updatedRes.ok) {
            const updatedData = await updatedRes.json();
            setSelectedExtraction(updatedData.extraction_result);
          }
        }
      } else {
        setMessage('❌ Review action failed');
      }
    } catch (e) {
      setMessage('❌ Error processing review');
    } finally {
      setReviewLoading(false);
    }
  }

  return (
    <main className="p-6 max-w-7xl mx-auto">
      <div className="flex items-center gap-3 mb-6">
        <h1 className="text-2xl font-semibold">PDF Extraction Review</h1>
        <div className="text-sm text-gray-400">Sprint 10: Manual Verification</div>
      </div>

      {message && (
        <div className="mb-4 p-3 rounded bg-gray-800 text-sm">
          {message}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Extraction List */}
        <div>
          <h2 className="text-xl font-medium mb-4">Pending Reviews ({extractions.length})</h2>
          
          {loading ? (
            <div className="text-center py-8 text-gray-400">Loading extractions...</div>
          ) : extractions.length === 0 ? (
            <div className="text-center py-8 text-gray-400">
              No PDF extractions pending review
              <div className="text-xs mt-2">Upload PDFs via API to see extractions here</div>
            </div>
          ) : (
            <div className="space-y-4">
              {extractions.map((extraction) => (
                <div
                  key={extraction.document_id}
                  className={`p-4 border rounded cursor-pointer transition-colors ${
                    selectedExtraction?.document_id === extraction.document_id
                      ? 'border-blue-500 bg-blue-900/20'
                      : 'border-white/10 hover:border-white/20'
                  }`}
                  onClick={() => setSelectedExtraction(extraction)}
                >
                  <div className="flex items-center justify-between mb-2">
                    <div className="font-medium">{extraction.ticker}</div>
                    <div className="text-xs text-gray-400">{extraction.document_type}</div>
                  </div>
                  
                  <div className="text-sm text-gray-300 mb-2">
                    {extraction.extracted_metrics.length} metrics found
                  </div>
                  
                  <div className="flex items-center justify-between text-xs">
                    <div className="text-gray-400">
                      Confidence: {formatNum(extraction.extraction_confidence * 100, 0)}%
                    </div>
                    <div className="text-gray-400">
                      {new Date(extraction.created_at).toLocaleDateString()}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Extraction Details */}
        <div>
          {selectedExtraction ? (
            <div>
              <h2 className="text-xl font-medium mb-4">
                Review: {selectedExtraction.ticker} - {selectedExtraction.document_type}
              </h2>
              
              {/* Document Info */}
              <div className="border border-white/10 rounded p-4 mb-6 bg-[#20222a]">
                <h3 className="font-medium mb-3">Document Information</h3>
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <span className="text-gray-400">Pages:</span>
                    <span className="ml-2">{selectedExtraction.total_pages}</span>
                  </div>
                  <div>
                    <span className="text-gray-400">Processing Time:</span>
                    <span className="ml-2">{formatNum(selectedExtraction.processing_time_seconds, 1)}s</span>
                  </div>
                  <div>
                    <span className="text-gray-400">Text Quality:</span>
                    <span className="ml-2">{formatNum(selectedExtraction.text_quality_score * 100, 0)}%</span>
                  </div>
                  <div>
                    <span className="text-gray-400">Overall Confidence:</span>
                    <span className={`ml-2 ${confidenceColor(selectedExtraction.extraction_confidence)}`}>
                      {formatNum(selectedExtraction.extraction_confidence * 100, 0)}%
                    </span>
                  </div>
                </div>
              </div>

              {/* Extracted Metrics */}
              <div className="space-y-4">
                <h3 className="font-medium">Extracted Metrics ({selectedExtraction.extracted_metrics.length})</h3>
                
                {selectedExtraction.extracted_metrics.map((metric, index) => (
                  <div key={index} className="border border-white/10 rounded p-4 bg-[#20222a]">
                    <div className="flex items-center justify-between mb-3">
                      <div className="font-medium">{getMetricDisplayName(metric.metric_name)}</div>
                      <div className={`text-sm ${confidenceColor(metric.confidence)}`}>
                        {formatNum(metric.confidence * 100, 0)}% confidence
                      </div>
                    </div>
                    
                    <div className="grid grid-cols-2 gap-4 mb-4 text-sm">
                      <div>
                        <span className="text-gray-400">Extracted Value:</span>
                        <span className="ml-2 font-medium">
                          {metric.currency}{formatNum(metric.raw_value)} {metric.unit}
                        </span>
                      </div>
                      <div>
                        <span className="text-gray-400">Page:</span>
                        <span className="ml-2">{metric.page_number}</span>
                      </div>
                    </div>
                    
                    <div className="mb-4">
                      <div className="text-xs text-gray-400 mb-1">Original Text:</div>
                      <div className="text-sm bg-gray-800 p-2 rounded font-mono">
                        "{metric.value_text}"
                      </div>
                    </div>
                    
                    <div className="mb-4">
                      <div className="text-xs text-gray-400 mb-1">Context:</div>
                      <div className="text-xs bg-gray-800 p-2 rounded max-h-20 overflow-y-auto">
                        {metric.context}
                      </div>
                    </div>
                    
                    {/* Review Actions */}
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => reviewMetric(selectedExtraction.document_id, metric.metric_name, 'approve')}
                        disabled={reviewLoading}
                        className="px-3 py-1 bg-green-600 hover:bg-green-700 disabled:bg-gray-600 rounded text-sm transition-colors"
                      >
                        ✓ Approve
                      </button>
                      
                      <button
                        onClick={() => {
                          const corrected = prompt('Enter corrected value:', formatNum(metric.raw_value));
                          if (corrected !== null) {
                            const numValue = parseFloat(corrected);
                            if (!isNaN(numValue)) {
                              reviewMetric(selectedExtraction.document_id, metric.metric_name, 'modify', numValue);
                            }
                          }
                        }}
                        disabled={reviewLoading}
                        className="px-3 py-1 bg-yellow-600 hover:bg-yellow-700 disabled:bg-gray-600 rounded text-sm transition-colors"
                      >
                        ✏️ Modify
                      </button>
                      
                      <button
                        onClick={() => reviewMetric(selectedExtraction.document_id, metric.metric_name, 'reject')}
                        disabled={reviewLoading}
                        className="px-3 py-1 bg-red-600 hover:bg-red-700 disabled:bg-gray-600 rounded text-sm transition-colors"
                      >
                        ✗ Reject
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="text-center py-12 text-gray-400">
              Select an extraction from the list to review
            </div>
          )}
        </div>
      </div>

      <div className="mt-8 p-4 border border-blue-600/30 rounded bg-blue-900/20">
        <h3 className="font-medium mb-2">💡 PDF Upload Instructions</h3>
        <div className="text-sm text-gray-300 space-y-1">
          <p>• Use the API endpoint: <code className="bg-gray-800 px-2 py-1 rounded">POST /v1/pdf/upload</code></p>
          <p>• Upload 10-K, 10-Q, or IR presentation PDFs containing leading indicators</p>
          <p>• System will extract RPO, Backlog, Book-to-Bill, NRR, TCV, and Deferred Revenue</p>
          <p>• Review extracted values here and approve/modify/reject as needed</p>
        </div>
      </div>
    </main>
  );
}

