export interface FileInput {
  path: string;
  content: string;
}

export interface CompileOptions {
  optimization_level?: 0 | 1 | 2;
  debug_level?: 0 | 1 | 2;
  output_arc56?: boolean;
  output_source_map?: boolean;
}

export interface CompileRequest {
  files: FileInput[];
  options?: CompileOptions;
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

export interface CompileResponse {
  success: boolean;
  contracts: CompiledContract[];
  errors: CompilationMessage[];
  warnings: CompilationMessage[];
  metrics: CompilationMetrics;
  puya_version?: string;
}

export interface HealthResponse {
  status: string;
  puya_version: string;
  api_version: string;
  available_versions: string[];
}

export interface VersionsResponse {
  versions: string[];
  default: string;
  latest_version: string;
}