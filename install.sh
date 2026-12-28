#!/bin/bash
# Run it in ragflow/docker, the folder of RAGFlow's docker-compose.yml. It asks for the addresses and keys, writes eos/eos.env and starts the plugin next to RAGFlow. Run it again to update: eos/eos.env is kept.
set -euo pipefail
[ -f docker-compose.yml ] || { echo "Run this in ragflow/docker, where docker-compose.yml is."; exit 1; }
mkdir -p eos; curl -fsSL "${EOS_PLUGIN_PACKAGE:-https://github.com/geodesia-ai/geodesia-eos-ragflow/releases/latest/download/geodesia-eos-ragflow.tar.gz}" | tar -xz --strip-components=1 -C eos
ask() { local v=${!1:-}; if [ -z "$v" ]; then read -r ${3:+-s} -p "$2: " v < /dev/tty; [ -z "${3:-}" ] || echo > /dev/tty; fi; printf '%s=%s\n' "$1" "$v"; }
if [ ! -f eos/eos.env ]; then
  umask 077
  { ask EOS_URL "Address of EOS, for example http://192.168.1.20:8791"; ask EOS_KEY "EOS key" hidden; ask LLM_URL "Address of your language model, ending in /v1"; ask LLM_KEY "Key of the language model (empty if none)" hidden
    ask RAGFLOW_KEY "RAGFlow API key (avatar > API)" hidden; echo "PLUGIN_KEY=${PLUGIN_KEY:-$(od -An -tx1 -N24 /dev/urandom | tr -d ' \n')}"; } > eos/eos.env.new; mv eos/eos.env.new eos/eos.env
fi
docker compose -f docker-compose.yml -f eos/docker-compose.eos.yml up -d --build --no-deps eos-plugin
echo; echo "Ready. In RAGFlow: Model providers > OpenAI-API-Compatible > add: Base URL http://eos-plugin:8780/v1, API key = the PLUGIN_KEY written in $PWD/eos/eos.env, model name = the name your model server uses."
