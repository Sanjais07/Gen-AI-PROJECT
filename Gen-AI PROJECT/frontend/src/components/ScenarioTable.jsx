export default function ScenarioTable({ scenarios, onSelect }) {
  return (
    <div className="panel">
      <h3>Generated Scenarios</h3>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Instance</th>
              <th>Cost ($)</th>
              <th>Latency (ms)</th>
              <th>Diversity</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {scenarios.map((scenario) => (
              <tr key={scenario.scenario_id}>
                <td>{scenario.scenario_id}</td>
                <td>{scenario.config.instance_type}</td>
                <td>{scenario.cost_usd.toFixed(2)}</td>
                <td>{scenario.latency_ms.toFixed(1)}</td>
                <td>{scenario.diversity_score.toFixed(3)}</td>
                <td>
                  <button className="mini-btn" onClick={() => onSelect(scenario)}>
                    Select
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
