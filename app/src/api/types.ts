export interface FileInput {
  path: string;
  content: string;
}

export interface CompileOptions {
  optimization_level?: 0 | 1 | 2;
  debug_level?: 0 | 1 | 2;
  output_arc56?: boolean;
  output_source_map?: boolean;
  capture_pipeline?: boolean;
}

export type Language = "python" | "typescript";

export interface CompileRequest {
  files: FileInput[];
  options?: CompileOptions;
  language?: Language;
  puya_version?: string;
}

export interface SourceLocation {
  file: string;
  line: number;
  column?: number;
  end_line?: number;
  end_column?: number;
}

export interface CompilationMessage {
  severity: "error" | "warning" | "info";
  message: string;
  location?: SourceLocation;
  traceback?: string;
}

export interface ProgramStats {
  size_bytes: number;
  size_bytes_no_comments: number;
  op_count: number;
}

export interface ProgramOutput {
  teal: string;
  stats: ProgramStats;
}

export interface CompiledContract {
  name: string;
  approval_program: ProgramOutput;
  clear_program: ProgramOutput;
  arc56_spec?: Record<string, unknown>;
}

export interface CompilationMetrics {
  compilation_time_seconds: number;
}

export interface StageMetrics {
  line_count: number;
  block_count?: number;
  op_count?: number;
  size_bytes: number;
}

export type StageCategory =
  | "awst"
  | "ssa"
  | "ssa_opt"
  | "array"
  | "slot"
  | "destructured"
  | "mir"
  | "teal";

export interface PipelineStage {
  id: string;
  name: string;
  category: StageCategory;
  sequence: number;
  content: string;
  metrics: StageMetrics;
}

export interface ContractPipeline {
  name: string;
  approval_stages: PipelineStage[];
  clear_stages: PipelineStage[];
}

export interface CompileResponse {
  success: boolean;
  contracts: CompiledContract[];
  errors: CompilationMessage[];
  warnings: CompilationMessage[];
  metrics: CompilationMetrics;
  puya_version?: string;
  pipeline?: ContractPipeline[];
}

export interface HealthResponse {
  status: string;
  puya_version: string;
  api_version: string;
  python_versions: string[];
  typescript_versions: string[];
}

export interface VersionMetadata {
  targeted_puya_version?: string;
  supported_avm_versions?: number[];
  min_node_version?: string;
}

export interface VersionsResponse {
  python_versions: string[];
  typescript_versions: string[];
  default: string;
  latest_python_version: string;
  latest_typescript_version: string;
  typescript_metadata?: VersionMetadata;
}