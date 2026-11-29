import { LucideIcon } from "lucide-react";
import { clsx } from "@/lib/utils";

interface MetricCardProps {
  title: string;
  value: string | number;
  change?: {
    value: number;
    isPositive: boolean;
  };
  icon?: LucideIcon;
  className?: string;
  valueClassName?: string;
}

export default function MetricCard({
  title,
  value,
  change,
  icon: Icon,
  className,
  valueClassName,
}: MetricCardProps) {
  return (
    <div className={clsx("card", className)}>
      <div className="flex justify-between items-start">
        <div>
          <p className="metric-label">{title}</p>
          <p className={clsx("metric-value", valueClassName)}>{value}</p>
          {change && (
            <div className={clsx("text-sm font-medium mt-2", change.isPositive ? "text-success-600" : "text-danger-600")}>
              {change.isPositive ? "↑" : "↓"} {Math.abs(change.value).toFixed(2)}%
            </div>
          )}
        </div>
        {Icon && (
          <div className="bg-primary-100 p-3 rounded-lg">
            <Icon className="w-6 h-6 text-primary-600" />
          </div>
        )}
      </div>
    </div>
  );
}
