#!/usr/bin/env node
/**
 * ShinobiRAG dev launcher
 * Installs Python dependencies and starts backend + frontend.
 *
 * Usage: node start.js
 *    or: npm start
 */

const { spawn, execSync } = require("child_process");
const fs = require("fs");
const path = require("path");

const ROOT = __dirname;

function log(message) {
  console.log(`\n[start] ${message}`);
}

function loadEnvFile() {
  const envPath = path.join(ROOT, ".env");
  const merged = { ...process.env };

  if (!fs.existsSync(envPath)) {
    log("No .env found — using defaults (copy .env.example to .env to customize).");
    return merged;
  }

  const lines = fs.readFileSync(envPath, "utf8").split(/\r?\n/);
  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#")) continue;
    const eq = trimmed.indexOf("=");
    if (eq === -1) continue;
    const key = trimmed.slice(0, eq).trim();
    const value = trimmed.slice(eq + 1).trim();
    merged[key] = value;
  }

  return merged;
}

function resolvePython() {
  for (const cmd of ["python3", "python"]) {
    try {
      execSync(`${cmd} --version`, { stdio: "ignore" });
      return cmd;
    } catch {
      // try next
    }
  }
  throw new Error(
    "Python not found. Activate your conda env first:\n  conda activate shinobirag"
  );
}

function runSync(python, args, label) {
  log(label);
  execSync([python, ...args].join(" "), {
    cwd: ROOT,
    stdio: "inherit",
    env: process.env,
  });
}

function spawnService(python, args, name, extraEnv = {}) {
  const child = spawn(python, args, {
    cwd: ROOT,
    env: { ...process.env, ...extraEnv },
    stdio: "inherit",
    shell: process.platform === "win32",
  });

  child.on("error", (err) => {
    console.error(`[${name}] failed to start:`, err.message);
  });

  child.on("exit", (code, signal) => {
    if (signal) {
      console.log(`[${name}] stopped (${signal})`);
    } else if (code !== 0 && code !== null) {
      console.error(`[${name}] exited with code ${code}`);
    }
  });

  return child;
}

function printLinks(apiPort, streamlitPort) {
  const backend = `http://localhost:${apiPort}`;
  const frontend = `http://localhost:${streamlitPort}`;

  console.log("\n╔══════════════════════════════════════════╗");
  console.log("║           ShinobiRAG is running          ║");
  console.log("╠══════════════════════════════════════════╣");
  console.log(`║  Frontend UI   →  ${frontend.padEnd(22)}║`);
  console.log(`║  Backend API   →  ${backend.padEnd(22)}║`);
  console.log(`║  API Docs      →  ${`${backend}/docs`.padEnd(22)}║`);
  console.log(`║  Health Check  →  ${`${backend}/health`.padEnd(22)}║`);
  console.log("╠══════════════════════════════════════════╣");
  console.log("║  Press Ctrl+C to stop both servers       ║");
  console.log("╚══════════════════════════════════════════╝\n");
}

function main() {
  const env = loadEnvFile();
  const python = resolvePython();

  const apiHost = env.API_HOST || "0.0.0.0";
  const apiPort = env.API_PORT || "8000";
  const streamlitPort = env.STREAMLIT_PORT || "8501";

  const indexPath = env.FAISS_INDEX_PATH || "knowledge/indexes/faiss/index.faiss";
  if (!fs.existsSync(path.join(ROOT, indexPath))) {
    log(
      "FAISS index not found. Chat may refuse answers until you run:\n" +
        `  ${python} -m shinobirag.cli.ingest`
    );
  }

  runSync(python, ["-m", "pip", "install", "-r", "requirements.txt"], "Installing dependencies...");
  runSync(python, ["-m", "pip", "install", "-e", "."], "Installing shinobirag package...");

  const backendEnv = {
    ...env,
    API_HOST: apiHost,
    API_PORT: String(apiPort),
  };

  const frontendEnv = {
    ...env,
    STREAMLIT_API_URL: `http://localhost:${apiPort}`,
  };

  log("Starting backend (FastAPI)...");
  const children = [];

  children.push(
    spawnService(
      python,
      ["-m", "uvicorn", "shinobirag.api.main:app", "--reload", "--host", apiHost, "--port", String(apiPort)],
      "backend",
      backendEnv
    )
  );

  // Give uvicorn a moment to bind before Streamlit tries to reach it
  setTimeout(() => {
    log("Starting frontend (Streamlit)...");
    children.push(
      spawnService(
        python,
        [
          "-m",
          "streamlit",
          "run",
          "frontend/streamlit_app.py",
          "--server.port",
          String(streamlitPort),
          "--server.headless",
          "true",
        ],
        "frontend",
        frontendEnv
      )
    );

    printLinks(apiPort, streamlitPort);
  }, 2000);

  const shutdown = () => {
    log("Shutting down...");
    for (const child of children) {
      child.kill("SIGTERM");
    }
    process.exit(0);
  };

  process.on("SIGINT", shutdown);
  process.on("SIGTERM", shutdown);
}

try {
  main();
} catch (err) {
  console.error(`\n[start] Error: ${err.message}\n`);
  process.exit(1);
}
