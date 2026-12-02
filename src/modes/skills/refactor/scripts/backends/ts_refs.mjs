import { Project } from "ts-morph";
import { resolve, dirname, relative } from "path";
import { existsSync, statSync, readFileSync } from "fs";

const [, , symbol, pathArg, position] = process.argv;

function jsonError(errorType, message, installHint = "", fallback = true) {
  console.log(JSON.stringify({ status: "error", error_type: errorType, message, install_hint: installHint, fallback_available: fallback }));
  process.exit(1);
}

function isDir(p) {
  try { return statSync(p).isDirectory(); } catch { return false; }
}

function locateTsConfig(startPath) {
  let dir = isDir(startPath) ? resolve(startPath) : dirname(resolve(startPath));
  while (dir !== "/") {
    const candidate = resolve(dir, "tsconfig.json");
    if (existsSync(candidate)) return candidate;
    dir = dirname(dir);
  }
  return null;
}

if (!symbol || !pathArg) {
  jsonError("missing_arg", "Usage: ts_refs.mjs <symbol> <path> [line:col]");
}

const resolvedPath = resolve(pathArg);
const tsConfigPath = locateTsConfig(resolvedPath);

let project;
if (tsConfigPath) {
  project = new Project({ tsConfigFilePath: tsConfigPath });
} else {
  project = new Project({ compilerOptions: { allowJs: true } });
  if (isDir(resolvedPath)) {
    project.addSourceFilesAtPaths(resolve(resolvedPath, "**/*.{ts,tsx}"));
  } else {
    project.addSourceFileAtPath(resolvedPath);
  }
}

function findDeclaration(name) {
  for (const sf of project.getSourceFiles()) {
    for (const fn of sf.getFunctions()) if (fn.getName() === name) return fn;
    for (const cls of sf.getClasses()) if (cls.getName() === name) return cls;
    for (const iface of sf.getInterfaces()) if (iface.getName() === name) return iface;
    for (const ta of sf.getTypeAliases()) if (ta.getName() === name) return ta;
    for (const v of sf.getVariableDeclarations()) if (v.getName() === name) return v;
    for (const e of sf.getEnums()) if (e.getName() === name) return e;
  }
  return null;
}

let target;

if (position && position !== "") {
  const [line, col] = position.split(":").map(Number);
  const sourceFile = project.getSourceFile(resolvedPath);
  if (!sourceFile) jsonError("invalid_path", `File not in project: ${resolvedPath}`);
  const pos = sourceFile.compilerNode.getPositionOfLineAndCharacter(line - 1, col - 1);
  const node = sourceFile.getDescendantAtPos(pos);
  if (!node) jsonError("symbol_not_found", `No node at ${line}:${col} in ${pathArg}`);
  target = node;
} else {
  target = findDeclaration(symbol);
  if (!target) jsonError("symbol_not_found", `Symbol '${symbol}' not found in ${pathArg}`);
}

const refs = target.findReferencesAsNodes();
const references = refs.map(ref => {
  const sf = ref.getSourceFile();
  const lineAndCol = sf.getLineAndColumnAtPos(ref.getStart());
  const lineText = sf.getFullText().split("\n")[lineAndCol.line - 1]?.trim() || "";
  return {
    path: sf.getFilePath(),
    line: lineAndCol.line,
    col: lineAndCol.column,
    context: lineText
  };
});

console.log(JSON.stringify({
  status: "success",
  command: "references",
  language: "typescript",
  symbol,
  references,
  total_references: references.length
}));
