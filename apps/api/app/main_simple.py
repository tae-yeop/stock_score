from fastapi import FastAPI

app = FastAPI()

@app.get("/healthz")
def health_check():
    return {"status": "ok"}

@app.get("/v1/tickers/{ticker}/snapshot")
def get_snapshot(ticker: str):
    return {
        "schema_version": "1.0",
        "ticker": ticker.upper(),
        "as_of_date": "2025-09-20",
        "currency": "USD",
        "source": "mvp_engine",
        "quality_badge": "med",
        "score": {
            "total": 67.0,
            "buckets": {
                "valuation": 65.0,
                "quality_profit": 72.0,
                "growth": 78.0,
                "momentum_flow": 58.0,
                "solvency": 82.0,
                "shareholder_return": 45.0,
                "risk_flags": 68.0,
            },
            "uplift": {"leading_contracts": None},
        },
        "drivers": [
            {
                "label": "growth",
                "value": 78.0,
                "contribution": 11.0,
                "direction": "positive",
                "reason": "Strong revenue and EPS growth",
                "metric_breakdown": [],
            },
            {
                "label": "solvency",
                "value": 82.0,
                "contribution": 15.0,
                "direction": "positive", 
                "reason": "Healthy balance sheet metrics",
                "metric_breakdown": [],
            },
            {
                "label": "shareholder_return",
                "value": 45.0,
                "contribution": -22.0,
                "direction": "negative",
                "reason": "Limited buybacks and no dividend",
                "metric_breakdown": [],
            },
        ],
        "metric_breakdown": [
            {
                "name": "ev_ebitda",
                "raw_value": 15.5,
                "z": 0.2,
                "score_0_100": 62.0,
                "metric_weight": None,
                "bucket": "valuation",
                "source": "demo",
                "last_updated": "2025-09-20",
            },
            {
                "name": "fcf_yield",
                "raw_value": 8.0,
                "z": 0.5,
                "score_0_100": 68.0,
                "metric_weight": None,
                "bucket": "valuation",
                "source": "demo",
                "last_updated": "2025-09-20",
            },
            {
                "name": "ebit_margin",
                "raw_value": 12.0,
                "z": 0.8,
                "score_0_100": 75.0,
                "metric_weight": None,
                "bucket": "quality_profit",
                "source": "demo",
                "last_updated": "2025-09-20",
            },
            {
                "name": "fcf_margin",
                "raw_value": 9.0,
                "z": 0.6,
                "score_0_100": 70.0,
                "metric_weight": None,
                "bucket": "quality_profit",
                "source": "demo",
                "last_updated": "2025-09-20",
            },
            {
                "name": "rev_cagr_3y",
                "raw_value": 18.0,
                "z": 1.2,
                "score_0_100": 82.0,
                "metric_weight": None,
                "bucket": "growth",
                "source": "demo",
                "last_updated": "2025-09-20",
            },
            {
                "name": "eps_cagr_3y",
                "raw_value": 22.0,
                "z": 1.0,
                "score_0_100": 78.0,
                "metric_weight": None,
                "bucket": "growth",
                "source": "demo",
                "last_updated": "2025-09-20",
            },
        ],
        "peerset": {"basis": "GICS:SubIndustry", "size": 10},
        "kill_switch": {"applied": False, "reason": None},
    }

@app.get("/v1/macro/snapshot")
def get_macro():
    return {
        "schema_version": "1.0",
        "as_of_date": "2025-09-20",
        "series": [
            {"id": "rate10y", "label": "US 10Y", "value": 4.0, "percentile10y": 70.0, "score": 40.0},
            {"id": "dxy_like", "label": "USD", "value": 105.0, "percentile10y": 60.0, "score": 40.0},
            {"id": "brent_wti", "label": "Oil", "value": 80.0, "percentile10y": 50.0, "score": 50.0},
            {"id": "ig_oas", "label": "IG OAS", "value": 1.2, "percentile10y": 40.0, "score": 60.0},
            {"id": "m2_yoy", "label": "M2 YoY", "value": 2.0, "percentile10y": 30.0, "score": 70.0},
        ],
        "headwind_tailwind": "mixed",
    }

@app.get("/v1/tickers/search")
def search_tickers(q: str = ""):
    return [{"ticker": q.upper() if q else "DEMO", "name": f"{q.upper()} Corp" if q else "Demo Corp"}]
