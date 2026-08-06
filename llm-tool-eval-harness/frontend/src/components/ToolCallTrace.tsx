import type { ToolCallMade } from "../types";

export default function ToolCallTrace({ calls }: { calls: ToolCallMade[] }) {
  if (calls.length === 0) {
    return <div className="tool-trace-empty">No tool calls made</div>;
  }
  return (
    <div className="tool-trace">
      {calls.map((call, idx) => {
        const ok = (call.result as { ok?: boolean })?.ok !== false;
        return (
          <div key={idx} className={`tool-call ${ok ? "" : "tool-call-error"}`}>
            <div className="tool-call-name">
              <code>{call.name}</code>
              {!ok && <span className="tool-call-flag">tool error</span>}
            </div>
            <div className="tool-call-io">
              <div>
                <span className="io-label">args</span>
                <pre>{JSON.stringify(call.arguments, null, 2)}</pre>
              </div>
              <div>
                <span className="io-label">result</span>
                <pre>{JSON.stringify(call.result, null, 2)}</pre>
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
