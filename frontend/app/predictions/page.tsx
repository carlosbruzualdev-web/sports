"use client";

import { useEffect, useState } from "react";
import { TrendingUp, AlertCircle, Zap } from "lucide-react";
import DataTable from "@/components/DataTable";
import { api } from "@/lib/api";
import { formatCurrency, formatPercentage, formatOdds } from "@/lib/utils";
import { EVOpportunity } from "@/lib/types";

export default function PredictionsPage() {
  const [eventId, setEventId] = useState("");
  const [opportunities, setOpportunities] = useState<EVOpportunity[]>([]);
  const [loading, setLoading] = useState(false);
  const [minEv, setMinEv] = useState(0.05);

  async function findOpportunities() {
    if (!eventId) return;

    try {
      setLoading(true);
      const response = await api.predictions.opportunities(eventId, minEv);
      setOpportunities(response.data.opportunities || []);
    } catch (error) {
      console.error("Failed to fetch opportunities:", error);
      setOpportunities([]);
    } finally {
      setLoading(false);
    }
  }

  const columns = [
    {
      key: "outcome" as const,
      label: "Outcome",
      render: (value: string) => (
        <span className="font-medium text-gray-900">{value}</span>
      ),
    },
    {
      key: "model_probability" as const,
      label: "Model Prob",
      render: (value: number) => (
        <span className="text-primary-600 font-medium">{formatPercentage(value)}</span>
      ),
    },
    {
      key: "decimal_odds" as const,
      label: "Odds",
      render: (value: number) => (
        <span className="font-mono font-medium">{formatOdds(value)}</span>
      ),
    },
    {
      key: "devigged_probability" as const,
      label: "Fair Prob",
      render: (value: number) => (
        <span className="text-gray-600">{formatPercentage(value)}</span>
      ),
    },
    {
      key: "expected_value" as const,
      label: "Expected Value",
      render: (value: number) => (
        <div className="flex items-center">
          <Zap className="w-4 h-4 text-warning-500 mr-2" />
          <span className={value > 0.1 ? "text-success-600 font-bold" : "text-warning-600"}>
            {formatPercentage(value)}
          </span>
        </div>
      ),
    },
    {
      key: "bookmaker" as const,
      label: "Bookmaker",
      render: (value: string) => (
        <span className="text-gray-600">{value}</span>
      ),
    },
  ];

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900">EV+ Opportunities</h1>
        <p className="text-gray-600 mt-2">
          Find positive expected value betting opportunities
        </p>
      </div>

      {/* Search Section */}
      <div className="card">
        <h2 className="text-lg font-bold text-gray-900 mb-4">Find Opportunities</h2>
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Event ID
            </label>
            <input
              type="text"
              value={eventId}
              onChange={(e) => setEventId(e.target.value)}
              placeholder="Enter event UUID..."
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Minimum EV Threshold: {formatPercentage(minEv)}
            </label>
            <input
              type="range"
              min="0"
              max="0.5"
              step="0.01"
              value={minEv}
              onChange={(e) => setMinEv(parseFloat(e.target.value))}
              className="w-full"
            />
            <p className="text-xs text-gray-500 mt-2">
              Only show opportunities with EV greater than {formatPercentage(minEv)}
            </p>
          </div>

          <button
            onClick={findOpportunities}
            disabled={!eventId || loading}
            className="btn-primary w-full"
          >
            {loading ? "Searching..." : "Find Opportunities"}
          </button>
        </div>
      </div>

      {/* Results */}
      {opportunities.length > 0 && (
        <div className="card">
          <h2 className="text-lg font-bold text-gray-900 mb-6">
            Found {opportunities.length} Opportunity(ies)
          </h2>
          <DataTable columns={columns} data={opportunities} loading={loading} />

          {/* Summary Stats */}
          <div className="mt-6 pt-6 border-t border-gray-200">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <p className="text-sm text-gray-600">Average EV</p>
                <p className="text-2xl font-bold text-success-600">
                  {formatPercentage(
                    opportunities.reduce((sum, opp) => sum + opp.expected_value, 0) /
                      opportunities.length
                  )}
                </p>
              </div>
              <div>
                <p className="text-sm text-gray-600">Best Opportunity</p>
                <p className="text-2xl font-bold text-primary-600">
                  {formatPercentage(
                    Math.max(...opportunities.map((opp) => opp.expected_value))
                  )}
                </p>
              </div>
              <div>
                <p className="text-sm text-gray-600">Total Potential Stake</p>
                <p className="text-2xl font-bold text-gray-900">
                  {opportunities.length} bets
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Empty State */}
      {!loading && opportunities.length === 0 && eventId && (
        <div className="card text-center py-12">
          <AlertCircle className="w-12 h-12 mx-auto text-gray-400 mb-4" />
          <p className="text-gray-600 text-lg">No opportunities found</p>
          <p className="text-gray-500 text-sm mt-2">
            Try a different event ID or lower the EV threshold
          </p>
        </div>
      )}

      {/* Info Card */}
      <div className="bg-primary-50 border border-primary-200 rounded-lg p-6">
        <div className="flex">
          <TrendingUp className="w-6 h-6 text-primary-600 mr-4 flex-shrink-0" />
          <div>
            <h3 className="font-bold text-primary-900">About EV+</h3>
            <p className="text-primary-800 text-sm mt-2">
              Expected Value (EV) is calculated as: EV = (Model Probability × Decimal Odds) - 1.
              <br />
              Positive EV opportunities have mathematical edge over bookmaker odds.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
