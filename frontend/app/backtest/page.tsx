"use client";

import { useEffect, useState } from "react";
import { BarChart3, TrendingDown, TrendingUp, AlertCircle } from "lucide-react";
import MetricCard from "@/components/MetricCard";
import DataTable from "@/components/DataTable";
import { api } from "@/lib/api";
import { formatCurrency, formatPercentage, getRoiColor } from "@/lib/utils";
import { BacktestRun } from "@/lib/types";

export default function BacktestPage() {
  const [backtests, setBacktests] = useState<BacktestRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState({
    name: "My Backtest",
    model_id: "",
    start_date: "2024-08-01",
    end_date: "2024-10-31",
    initial_bankroll: "10000",
    kelly_fraction: "0.25",
    min_confidence: "0.55",
    max_exposure_pct: "5",
  });

  useEffect(() => {
    fetchBacktests();
  }, []);

  async function fetchBacktests() {
    try {
      setLoading(true);
      const response = await api.backtest.list(undefined, undefined, 20);
      setBacktests(response.data);
    } catch (error) {
      console.error("Failed to fetch backtests:", error);
    } finally {
      setLoading(false);
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    try {
      await api.backtest.create({
        name: formData.name,
        model_id: formData.model_id,
        start_date: `${formData.start_date}T00:00:00Z`,
        end_date: `${formData.end_date}T23:59:59Z`,
        initial_bankroll: parseFloat(formData.initial_bankroll),
        kelly_fraction: parseFloat(formData.kelly_fraction),
        min_confidence: parseFloat(formData.min_confidence),
        max_exposure_pct: parseFloat(formData.max_exposure_pct),
      });
      setShowForm(false);
      fetchBacktests();
    } catch (error) {
      console.error("Failed to create backtest:", error);
    }
  }

  const columns = [
    {
      key: "name" as const,
      label: "Name",
      render: (value: string) => (
        <span className="font-medium text-gray-900">{value}</span>
      ),
    },
    {
      key: "status" as const,
      label: "Status",
      render: (value: string) => (
        <span className="px-3 py-1 rounded-full text-xs font-medium bg-primary-100 text-primary-800">
          {value}
        </span>
      ),
    },
    {
      key: "roi" as const,
      label: "ROI",
      render: (value: number, row: BacktestRun) => (
        <span className={`font-bold ${getRoiColor(value || 0)}`}>
          {formatPercentage(value || 0)}
        </span>
      ),
    },
    {
      key: "win_rate" as const,
      label: "Win Rate",
      render: (value: number) => formatPercentage(value || 0),
    },
    {
      key: "total_predictions" as const,
      label: "Predictions",
      render: (value: number) => value || 0,
    },
    {
      key: "max_drawdown" as const,
      label: "Max Drawdown",
      render: (value: number) => (
        <span className="text-danger-600">{formatPercentage(value || 0)}</span>
      ),
    },
  ];

  const completedBacktests = backtests.filter((bt) => bt.status === "completed");

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex justify-between items-start">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Backtest Engine</h1>
          <p className="text-gray-600 mt-2">Test strategies on historical data</p>
        </div>
        <button
          onClick={() => setShowForm(!showForm)}
          className="btn-primary"
        >
          {showForm ? "Cancel" : "New Backtest"}
        </button>
      </div>

      {/* Form */}
      {showForm && (
        <div className="card">
          <h2 className="text-lg font-bold text-gray-900 mb-6">Create Backtest</h2>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Name
              </label>
              <input
                type="text"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Model ID
              </label>
              <input
                type="text"
                value={formData.model_id}
                onChange={(e) => setFormData({ ...formData, model_id: e.target.value })}
                placeholder="Enter model UUID..."
                className="w-full px-4 py-2 border border-gray-300 rounded-lg"
                required
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Start Date
                </label>
                <input
                  type="date"
                  value={formData.start_date}
                  onChange={(e) => setFormData({ ...formData, start_date: e.target.value })}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  End Date
                </label>
                <input
                  type="date"
                  value={formData.end_date}
                  onChange={(e) => setFormData({ ...formData, end_date: e.target.value })}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg"
                  required
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Initial Bankroll
              </label>
              <input
                type="number"
                value={formData.initial_bankroll}
                onChange={(e) => setFormData({ ...formData, initial_bankroll: e.target.value })}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg"
                required
              />
            </div>

            <div className="grid grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Kelly Fraction
                </label>
                <input
                  type="number"
                  min="0"
                  max="1"
                  step="0.05"
                  value={formData.kelly_fraction}
                  onChange={(e) => setFormData({ ...formData, kelly_fraction: e.target.value })}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Min Confidence
                </label>
                <input
                  type="number"
                  min="0"
                  max="1"
                  step="0.05"
                  value={formData.min_confidence}
                  onChange={(e) => setFormData({ ...formData, min_confidence: e.target.value })}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Max Exposure %
                </label>
                <input
                  type="number"
                  min="0"
                  max="100"
                  step="1"
                  value={formData.max_exposure_pct}
                  onChange={(e) => setFormData({ ...formData, max_exposure_pct: e.target.value })}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg"
                />
              </div>
            </div>

            <button type="submit" className="btn-primary w-full">
              Run Backtest
            </button>
          </form>
        </div>
      )}

      {/* Summary Metrics */}
      {completedBacktests.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <MetricCard
            title="Avg ROI"
            value={formatPercentage(
              completedBacktests.reduce((sum, bt) => sum + (bt.roi || 0), 0) /
                completedBacktests.length
            )}
            icon={TrendingUp}
          />
          <MetricCard
            title="Best ROI"
            value={formatPercentage(Math.max(...completedBacktests.map((bt) => bt.roi || 0)))}
            icon={TrendingUp}
          />
          <MetricCard
            title="Worst ROI"
            value={formatPercentage(Math.min(...completedBacktests.map((bt) => bt.roi || 0)))}
            icon={TrendingDown}
          />
          <MetricCard
            title="Total Backtests"
            value={completedBacktests.length}
            icon={BarChart3}
          />
        </div>
      )}

      {/* Backtest Runs */}
      <div className="card">
        <h2 className="text-lg font-bold text-gray-900 mb-6">Backtest Runs</h2>
        <DataTable columns={columns} data={backtests} loading={loading} />
      </div>

      {/* Info Card */}
      <div className="bg-primary-50 border border-primary-200 rounded-lg p-6">
        <div className="flex">
          <BarChart3 className="w-6 h-6 text-primary-600 mr-4 flex-shrink-0" />
          <div>
            <h3 className="font-bold text-primary-900">Backtesting Guide</h3>
            <ul className="text-primary-800 text-sm mt-2 space-y-1">
              <li>• <strong>ROI</strong>: Return on Investment as percentage</li>
              <li>• <strong>Win Rate</strong>: Percentage of winning predictions</li>
              <li>• <strong>Max Drawdown</strong>: Largest peak-to-trough decline</li>
              <li>• <strong>Kelly Fraction</strong>: 0.25 = quarter Kelly (conservative)</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
