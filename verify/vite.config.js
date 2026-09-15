const { defineConfig } = require("vite");
const { viteSingleFile } = require("vite-plugin-singlefile");
const path = require("path");

// Post-build declassify + merge (Phase 6 fragility spike). Two findings the
// spike surfaced, fixed at build time so the artefact honours the oracle's
// invariants byte-for-byte:
//  1. viteSingleFile inlines the chapter as <script type="module"> — the
//     sweep's evaluator and the file:// double-click (offline DoD) both
//     refuse modules; declassify to a classic <script>.
//  2. sweep.js assumes exactly ONE classic <script>; a componentized build
//     emits two (oracle body + chapter). Merge every attribute-less
//     <script> into one trailing block, in document (load) order.
const bundleAsOracle = {
  name: "bundle-as-oracle",
  enforce: "post",
  generateBundle(_, bundle) {
    for (const f of Object.values(bundle)) {
      if (f.type !== "asset" || !String(f.fileName).endsWith(".html")) continue;
      let s = String(f.source)
        .replace(/<script type="module"( crossorigin)?>/g, "<script>");
      const blocks = [];
      s = s.replace(/<script>([\s\S]*?)<\/script>/g, (m, body) => {
        blocks.push(body);
        return "";
      });
      // leading "\n" so sweep's /\n<script>/ extractor matches the block
      const merged = "\n<script>\n" + blocks.join("\n;\n") + "\n</script>";
      s = s.replace(/<\/body>/, merged + "</body>");
      f.source = s;
    }
  },
};

module.exports = defineConfig({
  root: path.join(__dirname, "..", "src"),
  plugins: [viteSingleFile(), bundleAsOracle],
  build: {
    outDir: path.join(__dirname, "..", "dist"),
    emptyOutDir: true,
    minify: false,              // byte-stability for sweep's string checks
    modulePreload: false,
    cssCodeSplit: false,
  },
});
