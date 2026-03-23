import { useMemo, useState } from "react";
import axios from "axios";
import ScenarioChart from "./components/ScenarioChart";
import ScenarioTable from "./components/ScenarioTable";

const api = axios.create({
  baseURL: "http://localhost:8000",
});

export default function App() {
  const [cloudProvider, setCloudProvider] = useState("aws");
  const [numScenarios, setNumScenarios] = useState(24);
  const [horizon, setHorizon] = useState(24);
  const [maxLatency, setMaxLatency] = useState(200);
  const [maxCost, setMaxCost] = useState(150);
  const [agentQuery, setAgentQuery] = useState("Give cheapest config under 200ms latency");

  const [scenarios, setScenarios] = useState([]);
  const [pareto, setPareto] = useState([]);
  const [ranked, setRanked] = useState([]);
  const [selectedScenario, setSelectedScenario] = useState(null);
  const [explanation, setExplanation] = useState(null);
  const [agentDecision, setAgentDecision] = useState(null);
  const [terraform, setTerraform] = useState("");
  const [status, setStatus] = useState("Idle");

  const summary = useMemo(() => {
    if (!ranked.length) return null;
    const best = ranked[0];
    return `Best Rank: ${best.scenario_id} | $${best.cost_usd.toFixed(2)} | ${best.latency_ms.toFixed(1)}ms`;
  }, [ranked]);

  const generateScenarios = async () => {
    setStatus("Generating scenarios...");
    const { data } = await api.post("/generate_scenarios", {
      num_scenarios: Number(numScenarios),
      horizon: Number(horizon),
      cloud_provider: cloudProvider,
      base_workload: [],
    });
    setScenarios(data.scenarios);
    setPareto([]);
    setRanked([]);
    setSelectedScenario(null);
    setExplanation(null);
    setAgentDecision(null);
    setTerraform("");
    setStatus(`Generated ${data.scenarios.length} scenarios`);
  };

  const optimizeScenarios = async () => {
    if (!scenarios.length) return;
    setStatus("Optimizing with Pareto ranking...");
    const { data } = await api.post("/optimize", {
      scenarios,
      max_latency_ms: Number(maxLatency),
      max_cost_usd: Number(maxCost),
      min_diversity: 0,
    });
    setPareto(data.pareto_front);
    setRanked(data.ranked);
    setStatus(`Optimization complete. Pareto: ${data.pareto_front.length}`);
  };

  const explainScenario = async () => {
    if (!selectedScenario) return;
    setStatus("Generating explanation...");
    const { data } = await api.post("/explain", {
      scenario_id: selectedScenario.scenario_id,
      scenarios,
    });
    setExplanation(data.explanation);
    setStatus("Explanation ready");
  };

  const runAgentDecision = async () => {
    if (!scenarios.length) return;
    setStatus("Running agentic decision...");
    const { data } = await api.post("/agent_decide", {
      query: agentQuery,
      scenarios,
    });
    setAgentDecision(data);
    setSelectedScenario(data.selected_scenario);
    setStatus("Agent decision complete");
  };

  const generateDeployConfig = async () => {
    if (!selectedScenario) return;
    setStatus("Creating Terraform configuration...");
    const { data } = await api.post("/deploy_config", {
      scenario: selectedScenario,
      cloud_provider: cloudProvider,
      region: "us-east-1",
    });
    setTerraform(data.terraform);
    setStatus("Terraform template generated");
  };

  return (
    <div className="app-shell">
      <header>
        <h1>CloudTwin-X++</h1>
        <p>Generative AI Autonomous Cloud Scenario Simulator & Optimizer</p>
      </header>

      <section className="panel controls">
        <h3>What-If Control Center</h3>
        <div className="grid">
          <label>
            Cloud Provider
            <select value={cloudProvider} onChange={(e) => setCloudProvider(e.target.value)}>
              <option value="aws">AWS</option>
              <option value="gcp">GCP</option>
              <option value="azure">Azure</option>
            </select>
          </label>
          <label>
            Number of Scenarios
            <input type="number" value={numScenarios} onChange={(e) => setNumScenarios(e.target.value)} />
          </label>
          <label>
            Horizon (hours)
            <input type="number" value={horizon} onChange={(e) => setHorizon(e.target.value)} />
          </label>
          <label>
            Max Latency (ms)
            <input type="number" value={maxLatency} onChange={(e) => setMaxLatency(e.target.value)} />
          </label>
          <label>
            Max Cost ($)
            <input type="number" value={maxCost} onChange={(e) => setMaxCost(e.target.value)} />
          </label>
          <label className="wide">
            Agent Query
            <input value={agentQuery} onChange={(e) => setAgentQuery(e.target.value)} />
          </label>
        </div>

        <div className="btn-row">
          <button onClick={generateScenarios}>Generate Scenarios</button>
          <button onClick={optimizeScenarios}>Optimize</button>
          <button onClick={runAgentDecision}>Agent Decide</button>
          <button onClick={explainScenario}>Explain</button>
          <button onClick={generateDeployConfig}>Deploy Config</button>
        </div>
        <div className="status">{status}</div>
        {summary && <div className="summary">{summary}</div>}
      </section>

      <ScenarioChart scenarios={scenarios} pareto={pareto} />
      <ScenarioTable scenarios={ranked.length ? ranked : scenarios} onSelect={setSelectedScenario} />

      <section className="panel split">
        <div>
          <h3>Agent Decision</h3>
          {agentDecision ? (
            <>
              <p>{agentDecision.rationale}</p>
              <ul>
                {agentDecision.agent_trace.map((step, index) => (
                  <li key={index}>{step}</li>
                ))}
              </ul>
            </>
          ) : (
            <p>No agent output yet.</p>
          )}
        </div>

        <div>
          <h3>Explainability</h3>
          {explanation ? (
            <>
              <p>{explanation.summary}</p>
              <pre>{JSON.stringify(explanation.feature_importance, null, 2)}</pre>
            </>
          ) : (
            <p>Select a scenario and run explain.</p>
          )}
        </div>
      </section>

      <section className="panel">
        <h3>Terraform Output</h3>
        <pre className="tf-output">{terraform || "Run Deploy Config to generate template."}</pre>
      </section>
    </div>
  );
}
