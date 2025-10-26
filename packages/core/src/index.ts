// Shared DTO types aligning with docs contracts (schema_version required)

export type QualityBadge = "high" | "med" | "low";

export type BucketKey =
  | "macro"
  | "sector_policy"
  | "quality_profit"
  | "growth"
  | "solvency"
  | "valuation"
  | "earnings_guidance"
  | "momentum_flow"
  | "shareholder_return"
  | "risk_flags";

export interface BucketScores {
  [bucket: string]: number; // 0-100 per bucket; use BucketKey in practice
}

export interface ScoreUplift {
  leading_contracts?: number; // optional, additive points
}

export interface ScoreBlock {
  total: number; // 0-100
  buckets: BucketScores;
  uplift?: ScoreUplift;
}

export interface DriverItem {
  label: string;
  value: number; // metric score (0-100) or raw contribution
  contribution?: number; // signed contribution to total
}

export interface PeersetMeta {
  basis: string; // e.g., GICS Sub-Industry
  size: number; // 8-20
}

export interface SnapshotDTO {
  schema_version: string;
  ticker: string;
  as_of_date: string; // YYYY-MM-DD
  currency: string; // base currency (e.g., USD)
  source: string;
  quality_badge: QualityBadge;
  score: ScoreBlock;
  drivers?: DriverItem[]; // Top3 recommended
  peerset?: PeersetMeta;
}

export interface PeerItem {
  ticker: string;
  name?: string;
  market_cap?: number;
  sector?: string;
  industry?: string;
}

export interface PeersDTO {
  schema_version: string;
  ticker: string;
  as_of_date: string;
  peers: PeerItem[];
  criteria?: { gics?: string; mcap_cut?: string };
}

export interface MacroSeriesItem {
  id: string; // e.g., rate10y
  label: string;
  value: number;
  percentile10y?: number;
  score?: number; // 0-100
}

export interface MacroSnapshotDTO {
  schema_version: string;
  as_of_date: string;
  series: MacroSeriesItem[];
  headwind_tailwind?: string; // badge-like summary
}

export type TimelineType =
  | "earnings"
  | "guidance"
  | "policy"
  | "buyback"
  | "dividend"
  | "large_deal";

export interface TimelineEvent {
  event_id: string;
  date: string; // YYYY-MM-DD
  type: TimelineType;
  label?: string;
  delta?: number; // score change
  note?: string;
}

export interface TimelineDTO {
  schema_version: string;
  ticker: string;
  events: TimelineEvent[];
}

export interface DataQualityBucket {
  bucket: BucketKey;
  required: number;
  observed: number;
  pct: number; // 0-1
}

export interface DataQualityDTO {
  schema_version: string;
  ticker: string;
  as_of_date: string;
  completeness_percent: number; // 0-1
  bucket_breakdown?: DataQualityBucket[];
}

// Constants: MVP bucket weights (sum 100)
export const MVP_BUCKET_WEIGHTS: Record<BucketKey, number> = {
  macro: 10,
  sector_policy: 10,
  quality_profit: 15,
  growth: 10,
  solvency: 10,
  valuation: 15,
  earnings_guidance: 10,
  momentum_flow: 10,
  shareholder_return: 5,
  risk_flags: 5,
};
