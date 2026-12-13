import { sensitiveTypes } from "@/lib/results";

/** Per type: how many labelled values were hidden in the exam documents. */
export function SensitiveTypes() {
  return (
    <div className="scroll">
      <table className="results">
        <thead><tr><th scope="col">Kind of data</th><th scope="col">Hidden</th></tr></thead>
        <tbody>
          {sensitiveTypes.map(([kind, hidden, total]) => (
            <tr key={kind}><th scope="row">{kind}</th><td>{hidden} of {total}</td></tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
