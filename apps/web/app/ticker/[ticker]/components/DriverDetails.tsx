"use client"
import React, { useState } from 'react'

type Metric = {
  name: string
  raw_value?: number | null
  z?: number | null
  score_0_100?: number | null
  metric_weight?: number | null
  bucket?: string | null
  source?: string | null
  last_updated?: string | null
}

type Driver = {
  label: string
  value: number
  contribution: number
  direction?: string
  reason?: string
  metric_breakdown?: Metric[]
}

export default function DriverDetails({ driver }: { driver: Driver }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="mb-4 border rounded p-4 bg-[#20222a]">
      <div className="flex justify-between items-center">
        <div>
          <div className="text-lg font-medium">{driver.label}</div>
          <div className="text-sm text-gray-400">value: {driver.value}</div>
        </div>
        <div className="flex items-center gap-2">
          <div className={`text-lg ${driver.contribution > 0 ? 'text-green-400' : driver.contribution < 0 ? 'text-red-400' : 'text-gray-200'}`}>
            {driver.contribution.toFixed(2)}
          </div>
          <button
            onClick={() => setOpen(!open)}
            title={driver.reason}
            className="text-sm px-3 py-1 border rounded"
          >
            {open ? 'Hide' : 'Details'}
          </button>
        </div>
      </div>

      {open && (
        <div className="mt-3 text-sm">
          <div className="text-xs text-gray-400 mb-2">Formula: {driver.reason}</div>
          <div className="space-y-2">
            {(driver.metric_breakdown || []).map((m) => (
              <div key={m.name} className="p-2 border rounded bg-[#111218]">
                <div className="font-medium">{m.name}</div>
                <div className="text-gray-400 text-xs">
                  raw: {m.raw_value ?? '—'} | z: {m.z ?? '—'} | score: {m.score_0_100 ?? '—'}
                </div>
                <div className="text-gray-400 text-xs">weight: {m.metric_weight ?? '—'} | source: {m.source ?? '—'}</div>
              </div>
            ))}
            {(!driver.metric_breakdown || driver.metric_breakdown.length === 0) && (
              <div className="text-gray-400">No metric-level breakdown available.</div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
