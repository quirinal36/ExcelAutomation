import { copyFileSync, lstatSync, mkdirSync, readdirSync } from "node:fs";

const root = new URL("../", import.meta.url);
const source = new URL("index.html", root);
const output = new URL("dist/", root);

// Only publish the landing page. The repository also contains training files.
const page = lstatSync(source);
if (!page.isFile() || page.size === 0) {
  throw new Error("Expected a non-empty index.html");
}
mkdirSync(output, { recursive: true });
if (lstatSync(new URL("dist", root)).isSymbolicLink()) {
  throw new Error("The output directory must not be a symbolic link");
}
for (const entry of readdirSync(output, { withFileTypes: true })) {
  if (entry.name !== "index.html" || !entry.isFile()) {
    throw new Error(`Unexpected file in dist: ${entry.name}`);
  }
}
copyFileSync(source, new URL("index.html", output));
