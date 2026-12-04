import { copyFileSync, mkdirSync } from "node:fs";
import { build } from "esbuild";

mkdirSync("dist", { recursive: true });
await build({ entryPoints: ["src/main.jsx"], bundle: true, minify: true, jsx: "automatic",
  define: { "process.env.NODE_ENV": '"production"' }, outfile: "dist/app.js" });
for (const file of ["index.html", "styles.css"]) copyFileSync(`src/${file}`, `dist/${file}`);
