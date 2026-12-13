export type AgentTest = { what: string; without: string; withHub: string };

export function AgentTests({ rows }: { rows: AgentTest[] }) {
  return (
    <div className="scroll">
      <table className="results">
        <thead>
          <tr><th scope="col">What happened</th><th scope="col">Without Trust Hub</th><th scope="col">With Trust Hub</th></tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.what}><th scope="row">{r.what}</th><td>{r.without}</td><td>{r.withHub}</td></tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
