#!/usr/bin/env bash
# Assemble a local Ibex site for lagomorph-leveret: Boyce's Ibex-with-Maze (www, controllers, css),
# PennController 2.0 (dist/PennController.js), and this repo's experiment folders.
# Usage: bash setup_site.sh SITE_DIR   (run from pipeline/test)
set -euo pipefail
SITE=${1:-/tmp/leveret-site}; REPO=$(cd ../.. && pwd); TMP=$(mktemp -d)
git clone -q --depth 1 https://github.com/vboyce/Ibex-with-Maze.git "$TMP/ibex"
git clone -q --depth 1 https://github.com/PennController/penncontroller.git "$TMP/pc"
rm -rf "$SITE"; mkdir -p "$SITE"/{js_includes,css_includes,data_includes,chunk_includes,other_includes}
cp -r "$TMP/ibex/www" "$SITE/www"; cp "$TMP/ibex/other_includes/main.js" "$SITE/other_includes/"
cp "$TMP/ibex/js_includes/"*.js "$SITE/js_includes/"; cp "$TMP/ibex/css_includes/"*.css "$SITE/css_includes/"
cp "$TMP/pc/dist/PennController.js" "$SITE/js_includes/"
cp "$REPO/js_includes/Maze.js" "$SITE/js_includes/"; cp "$REPO/data_includes/main.js" "$SITE/data_includes/"
cp "$REPO/chunk_includes/"* "$SITE/chunk_includes/"
echo "site ready: $SITE"
