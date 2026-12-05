const fs = require("node:fs");
const { execFileSync } = require("node:child_process");
fs.copyFileSync("node_modules/react/LICENSE", "vendor/LICENSE");
fs.copyFileSync(
  "node_modules/react/umd/react.production.min.js",
  "vendor/react.js",
);
fs.copyFileSync(
  "node_modules/react-dom/umd/react-dom.production.min.js",
  "vendor/react-dom.js",
);
execFileSync(
  process.execPath,
  [
    "node_modules/tailwindcss/lib/cli.js",
    "-i",
    "tailwind.input.css",
    "-o",
    "utilities.css",
    "--minify",
  ],
  { stdio: "inherit" },
);
