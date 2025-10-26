from __future__ import annotations

from typing import Dict, List, Optional, Any
import re


# Policy keyword patterns (Sprint 7)
POLICY_KEYWORDS = {
    "fed_policy": [
        "federal reserve", "fed", "interest rate", "rate cut", "rate hike", 
        "monetary policy", "fomc", "powell", "central bank", "quantitative easing"
    ],
    "fiscal_policy": [
        "government spending", "stimulus", "infrastructure", "tax policy",
        "budget", "deficit", "treasury", "fiscal", "biden", "congress"
    ],
    "trade_policy": [
        "trade war", "tariff", "china trade", "export", "import", 
        "trade deal", "wto", "nafta", "usmca"
    ],
    "regulatory": [
        "regulation", "sec", "fda", "epa", "antitrust", "compliance",
        "lawsuit", "investigation", "fine", "penalty"
    ],
    "energy_policy": [
        "climate", "renewable", "carbon", "emission", "green energy",
        "oil policy", "gas policy", "environmental", "esg"
    ],
    "tech_policy": [
        "data privacy", "ai regulation", "crypto", "cryptocurrency",
        "section 230", "app store", "monopoly", "big tech"
    ]
}


def classify_policy_event(text: str) -> Optional[str]:
    """Classify an event text into policy categories (Sprint 7)"""
    if not text:
        return None
    
    text_lower = text.lower()
    
    # Count matches for each category
    category_scores = {}
    
    for category, keywords in POLICY_KEYWORDS.items():
        score = 0
        for keyword in keywords:
            # More sophisticated matching with word boundaries
            pattern = rf'\b{re.escape(keyword)}\b'
            matches = len(re.findall(pattern, text_lower))
            score += matches
        
        if score > 0:
            category_scores[category] = score
    
    # Return category with highest score
    if category_scores:
        return max(category_scores.items(), key=lambda x: x[1])[0]
    
    return None


def calculate_policy_impact_score(category: str, text: str) -> float:
    """Calculate policy impact score based on category and content (Sprint 7)"""
    if not category:
        return 0.0
    
    text_lower = text.lower()
    
    # Base scores by category impact
    base_scores = {
        "fed_policy": 8.0,      # High impact
        "fiscal_policy": 6.0,   # Medium-high impact
        "trade_policy": 7.0,    # High impact
        "regulatory": 5.0,      # Medium impact
        "energy_policy": 4.0,   # Medium impact
        "tech_policy": 5.0,     # Medium impact
    }
    
    base_score = base_scores.get(category, 3.0)
    
    # Sentiment modifiers
    positive_words = ["boost", "support", "favorable", "benefit", "positive", "growth", "stimulus"]
    negative_words = ["concern", "risk", "negative", "hurt", "decline", "uncertainty", "restrict"]
    
    positive_count = sum(1 for word in positive_words if word in text_lower)
    negative_count = sum(1 for word in negative_words if word in text_lower)
    
    # Adjust score based on sentiment
    sentiment_modifier = (positive_count - negative_count) * 0.5
    
    final_score = base_score + sentiment_modifier
    
    # Clip to reasonable range
    return max(-10.0, min(10.0, final_score))


def auto_tag_timeline_event(event_text: str, event_label: str) -> Dict[str, Any]:
    """Auto-tag a timeline event with policy classification (Sprint 7)"""
    full_text = f"{event_label} {event_text}"
    
    policy_category = classify_policy_event(full_text)
    
    if policy_category:
        impact_score = calculate_policy_impact_score(policy_category, full_text)
        
        return {
            "policy_category": policy_category,
            "impact_score": round(impact_score, 2),
            "auto_tagged": True,
            "confidence": get_classification_confidence(policy_category, full_text)
        }
    
    return {
        "policy_category": None,
        "impact_score": 0.0,
        "auto_tagged": False,
        "confidence": 0.0
    }


def get_classification_confidence(category: str, text: str) -> float:
    """Calculate confidence score for policy classification"""
    if not category:
        return 0.0
    
    text_lower = text.lower()
    keywords = POLICY_KEYWORDS.get(category, [])
    
    # Count unique keyword matches
    matched_keywords = sum(1 for keyword in keywords if keyword in text_lower)
    
    # Confidence based on number of matched keywords
    confidence = min(1.0, matched_keywords / 3.0)  # 3+ keywords = 100% confidence
    
    return round(confidence, 2)


def get_policy_summary_for_ticker(events: List[Dict]) -> Dict[str, Any]:
    """Generate policy impact summary for a ticker (Sprint 7)"""
    policy_events = []
    total_impact = 0.0
    
    for event in events:
        event_text = event.get("note", "") + " " + event.get("label", "")
        policy_info = auto_tag_timeline_event(event_text, event.get("label", ""))
        
        if policy_info["policy_category"]:
            policy_events.append({
                "date": event.get("date"),
                "category": policy_info["policy_category"],
                "impact": policy_info["impact_score"],
                "confidence": policy_info["confidence"]
            })
            total_impact += policy_info["impact_score"]
    
    # Categorize overall policy environment
    if total_impact > 5:
        environment = "Highly Favorable"
    elif total_impact > 2:
        environment = "Favorable"  
    elif total_impact > -2:
        environment = "Neutral"
    elif total_impact > -5:
        environment = "Unfavorable"
    else:
        environment = "Highly Unfavorable"
    
    return {
        "total_policy_impact": round(total_impact, 2),
        "policy_environment": environment,
        "policy_events_count": len(policy_events),
        "recent_policy_events": policy_events[-5:],  # Last 5 events
        "dominant_categories": get_dominant_policy_categories(policy_events)
    }


def get_dominant_policy_categories(policy_events: List[Dict]) -> List[str]:
    """Get the most frequent policy categories"""
    if not policy_events:
        return []
    
    category_counts = {}
    for event in policy_events:
        category = event["category"]
        category_counts[category] = category_counts.get(category, 0) + 1
    
    # Return top 3 categories
    sorted_categories = sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
    return [category for category, count in sorted_categories[:3]]
