export type GradingType = "tool_call_match" | "output_contains" | "output_json_schema" | "rubric_keywords";
export type RunStatus = "pending" | "running" | "completed" | "failed";

export interface EvalSuite {
  id: number;
  slug: string;
  name: string;
  description: string;
  case_count: number;
}

export interface EvalCase {
  id: number;
  name: string;
  prompt: string;
  tags: string[];
  grading_type: GradingType;
}

export interface ToolCallMade {
  name: string;
  arguments: Record<string, unknown>;
  result: Record<string, unknown>;
}

export interface EvalCaseResult {
  id: number;
  case_id: number;
  case_name: string;
  passed: boolean;
  latency_ms: number;
  model_output: string;
  tool_calls_made: ToolCallMade[];
  grading_detail: Record<string, unknown>;
  error: string | null;
}

export interface EvalRun {
  id: number;
  suite_id: number;
  suite_name: string;
  provider: string;
  model: string;
  status: RunStatus;
  started_at: string;
  finished_at: string | null;
  total_cases: number;
  passed_cases: number;
  failed_cases: number;
  error_cases: number;
  avg_latency_ms: number | null;
}

export interface EvalRunDetail extends EvalRun {
  results: EvalCaseResult[];
}

export interface TelemetryEvent {
  id: number;
  run_id: number | null;
  case_result_id: number | null;
  event_type: string;
  payload: Record<string, unknown>;
  latency_ms: number | null;
  created_at: string;
}

export interface ToolSchema {
  name: string;
  description: string;
  input_schema: Record<string, unknown>;
}

export interface ChatTurn {
  role: string;
  content: string;
  tool_calls: ToolCallMade[];
}

export interface ChatResponse {
  turns: ChatTurn[];
  final_text: string;
  latency_ms: number;
  provider: string;
  model: string;
}
