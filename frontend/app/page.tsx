"use client";

import { useEffect, useState } from "react";
import { BarChart3, TrendingUp, Wallet, AlertCircle } from "lucide-react";
import MetricCard from "@/components/MetricCard";
import { api } from "@/lib/api";
import { formatCurrency, formatPercentage } from "@/lib/utils";
import { BacktestRun } from "@/lib/types";

export default function Dashboard() {
  const [backtests, setBacktests] = useState<BacktestRun[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchBacktests();
  }, []);

  async function fetchBacktests() {
    try {
      setLoading(true);
      const response = await api.backtest.list(undefined, "completed", 5);
      setBacktests(response.data);
    } catch (error) {
      console.error("Failed to fetch backtests:", error);
    } finally {
      setLoading(false);
    }
  }

  // Calculate aggregated metrics from latest backtests
  const latestBacktest = backtests[0];
  const totalPnL = backtests.reduce((sum, bt) => sum + (bt.total_profit_loss || 0), 0);
  const avgROI = backtests.length > 0
    ? backtests.reduce((sum, bt) => sum + (bt.roi || 0), 0) / backtests.length
    : 0;
  const totalBets = backtests.reduce((sum, bt) => sum + (bt.total_predictions || 0), 0);
  const totalWins = backtests.reduce((sum, bt) => sum + (bt.winning_predictions || 0), 0);
  const winRate = totalBets > 0 ? totalWins / totalBets : 0;

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-600 mt-2">AI-powered sports betting predictions & analysis</p>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <MetricCard
          title="Total P&L"
          value={formatCurrency(totalPnL)}
          change={totalPnL > 0 ? { value: 5.2, isPositive: true } : { value: 2.1, isPositive: false }}
          icon={Wallet}
        />
        <MetricCard
          title="Avg ROI"
          value={formatPercentage(avgROI)}
          change={avgROI > 0.1 ? { value: 2.3, isPositive: true } : { value: 1.5, isPositive: false }}
          icon={TrendingUp}
        />
        <MetricCard
          title="Total Predictions"
          value={totalBets}
          change={{ value: 12.5, isPositive: true }}
          icon={BarChart3}
        />
        <MetricCard
          title="Win Rate"
          value={formatPercentage(winRate)}
          change={winRate > 0.55 ? { value: 3.2, isPositive: true } : { value: 1.8, isPositive: false }}
          icon={TrendingUp}
        />
      </div>

      {/* Recent Backtests */}
      <div className="card">
        <h2 className="text-xl font-bold text-gray-900 mb-6">Recent Backtest Runs</h2>
        {loading ? (
          <div className="animate-pulse space-y-4">
            {[...Array(3)].map((_, i) => (
              <div key={i} className="h-12 bg-gray-200 rounded"></div>
            ))}
          </div>
        ) : backtests.length === 0 ? (
          <div className="text-center py-8 text-gray-500">
            <AlertCircle className="w-8 h-8 mx-auto mb-2 opacity-50" />
            <p>No backtest runs yet. Start by creating a backtest.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-200">
                  <th className="table-header">Name</th>
                  <th className="table-header">Status</th>
                  <th className="table-header">ROI</th>
                  <th className="table-header">Win Rate</th>
                  <th className="table-header">Predictions</th>
                  <th className="table-header">Max Drawdown</th>
                </tr>
              </thead>
              <tbody>
                {backtests.map((bt) => (
                  <tr key={bt.id} className="border-b border-gray-200 hover:bg-gray-50">
                    <td className="table-cell font-medium">{bt.name}</td>
                    <td className="table-cell">
                      <span className={`badge-success`}>{bt.status}</span>
                    </td>
                    <td className="table-cell">{formatPercentage(bt.roi || 0)}</td>
                    <td className="table-cell">{formatPercentage(bt.win_rate || 0)}</td>
                    <td className="table-cell">{bt.total_predictions || 0}</td>
                    <td className="table-cell">{formatPercentage(bt.max_drawdown || 0)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <a href="/predictions" className="card hover:shadow-lg transition-shadow cursor-pointer">
          <TrendingUp className="w-8 h-8 text-primary-600 mb-4" />
          <h3 className="font-bold text-gray-900">View Predictions</h3>
          <p className="text-gray-600 text-sm mt-2">Check live EV+ opportunities</p>
        </a>
        <a href="/backtest" className="card hover:shadow-lg transition-shadow cursor-pointer">
          <BarChart3 className="w-8 h-8 text-primary-600 mb-4" />
          <h3 className="font-bold text-gray-900">Run Backtest</h3>
          <p className="text-gray-600 text-sm mt-2">Test strategies on historical data</p>
        </a>
        <a href="/settings" className="card hover:shadow-lg transition-shadow cursor-pointer">
          <AlertCircle className="w-8 h-8 text-primary-600 mb-4" />
          <h3 className="font-bold text-gray-900">Configure Settings</h3>
          <p className="text-gray-600 text-sm mt-2">Manage risk parameters and APIs</p>
        </a>
      </div>
    </div>
  );
}
