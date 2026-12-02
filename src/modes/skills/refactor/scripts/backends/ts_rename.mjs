import { Project } from "ts-morph";
import { resolve, dirname, relative } from "path";
import { existsSync, statSync } from "fs";

const [, , symbol, newName, pathArg, position, dryRun] = process.argv;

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

if (!symbol || !newName || !pathArg) {
  jsonError("missing_arg", "Usage: ts_rename.mjs <symbol> <newName> <path> [line:col] [true|false]");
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

// Collect references before rename for reporting
const refsBeforeRename = target.findReferencesAsNodes();
const filesAffected = new Map();
for (const ref of refsBeforeRename) {
  const fp = ref.getSourceFile().getFilePath();
  filesAffected.set(fp, (filesAffected.get(fp) || 0) + 1);
}
// Include the declaration file itself
const declFile = target.getSourceFile().getFilePath();
if (!filesAffected.has(declFile)) filesAffected.set(declFile, 1);

if (dryRun === "true") {
  console.log(JSON.stringify({
    status: "success",
    command: "rename",
    language: "typescript",
    symbol,
    new_name: newName,
    dry_run: true,
    files_changed: [...filesAffected.entries()].map(([path, changes]) => ({
      path: path,
      changes
    })),
    total_changes: filesAffected.size
  }));
} else {
  target.rename(newName);
  project.saveSync();

  console.log(JSON.stringify({
    status: "success",
    command: "rename",
    language: "typescript",
    symbol,
    new_name: newName,
    files_changed: [...filesAffected.entries()].map(([path, changes]) => ({
      path: path,
      changes
    })),
    total_changes: filesAffected.size,
    dry_run: false
  }));
}
