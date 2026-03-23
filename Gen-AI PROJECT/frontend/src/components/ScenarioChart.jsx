import {
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";

export default function ScenarioChart({ scenarios, pareto }) {
  return (
    <div className="panel chart-panel">
      <h3>Cost vs Latency</h3>
      <ResponsiveContainer width="100%" height={320}>
        <ScatterChart margin={{ top: 12, right: 12, bottom: 12, left: 2 }}>
          <CartesianGrid strokeDasharray="4 4" />
          <XAxis type="number" dataKey="cost_usd" name="Cost" unit="$" />
          <YAxis type="number" dataKey="latency_ms" name="Latency" unit="ms" />
          <ZAxis type="number" dataKey="diversity_score" range={[50, 250]} />
          <Tooltip cursor={{ strokeDasharray: "3 3" }} />
          <Legend />
          <Scatter name="All Scenarios" data={scenarios} fill="#1f8ef1" />
          <Scatter name="Pareto Front" data={pareto} fill="#f76f53" />
        </ScatterChart>
      </ResponsiveContainer>
    </div>
  );
}
