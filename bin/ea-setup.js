#!/usr/bin/env node
// Runs ea_setup.py with the first Python found (python3, python, py -3). Output streams as is.
const { spawnSync } = require("child_process");
const path = require("path");
const script = path.join(__dirname, "..", "ea_setup.py");
const args = process.argv.slice(2);
const tries = process.platform === "win32" ? [["py", ["-3"]], ["python", []], ["python3", []]] : [["python3", []], ["python", []]];
for (const [cmd, pre] of tries) {
  const probe = spawnSync(cmd, [...pre, "--version"], { encoding: "utf8" });
  if (probe.status === 0 && /Python 3/.test((probe.stdout || "") + (probe.stderr || ""))) {
    const r = spawnSync(cmd, [...pre, script, ...args], { stdio: "inherit" });
    process.exit(r.status === null ? 1 : r.status);
  }
}
console.error("NEED_PYTHON: Python 3 is not installed. Windows: winget install --id Python.Python.3.12 -e ; Mac: xcode-select --install");
process.exit(2);
