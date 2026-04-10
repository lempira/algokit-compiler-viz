import type { Language } from "../api/types";

export interface DetectionResult {
  language: Language;
  confidence: "high" | "low";
}

// TypeScript strong signals (any one is sufficient for high confidence)
const TS_PATTERNS = [
  /import\s.*from\s+['"]@algorandfoundation\/algorand-typescript['"]/,
  /export\s+(default\s+)?class\s+\w+\s+extends\s+\w*Contract/,
  /^\s*@arc4\.\w+\(\)/m, // TS decorator with parentheses
  /:\s*(string|number|boolean|uint64|bytes)\b/, // TS type annotations
];

// Python strong signals (any one is sufficient for high confidence)
const PY_PATTERNS = [
  /(?:from\s+algopy\s+import|import\s+algopy)/,
  /class\s+\w+\(ARC4Contract\)/,
  /^\s*@arc4\.abimethod\s*$/m, // Python decorator without parentheses
  /^\s*def\s+\w+\s*\(/m, // Python function definition
];

export function detectLanguage(code: string): DetectionResult {
  if (!code.trim()) {
    return { language: "python", confidence: "low" };
  }

  for (const pattern of TS_PATTERNS) {
    if (pattern.test(code)) {
      return { language: "typescript", confidence: "high" };
    }
  }

  for (const pattern of PY_PATTERNS) {
    if (pattern.test(code)) {
      return { language: "python", confidence: "high" };
    }
  }

  return { language: "python", confidence: "low" };
}