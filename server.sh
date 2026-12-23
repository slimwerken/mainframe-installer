#!/bin/sh
# Je Mainframe op een server die je zelf al hebt (Ubuntu of Debian). In een terminal op die server:
#
#   curl -fsSL https://raw.githubusercontent.com/slimwerken/mainframe-installer/main/server.sh | sudo sh
#
# Dit haalt alleen mainframe-server.sh op, controleert hem en start hem. Dat script zegt eerst wat het gaat doen.
# Je firewall, ssh en alles wat er al draait blijven zoals ze zijn.
set -eu
BRONNEN="${MF_BRONNEN:-https://raw.githubusercontent.com/slimwerken/mainframe-installer/main https://slimwerken.ai/installeer}"
# Vastgezet door scripts/publiceer.py: een ander bestand wordt nooit gestart.
SERVER_SHA256="c93937a849effda2df08e2e203ceaa967e764ef63452ee4673a2c5ce6d43b7ea"

if [ "$(id -u)" != 0 ]; then
  echo "Zet sudo voor sh: curl -fsSL https://raw.githubusercontent.com/slimwerken/mainframe-installer/main/server.sh | sudo sh" >&2
  exit 1
fi
map="$(mktemp -d)"
trap 'rm -rf "$map"' EXIT
for basis in $BRONNEN; do
  curl -fsSL --retry 2 "$basis/mainframe-server.sh" -o "$map/mainframe-server.sh" || continue
  if [ "$(sha256sum "$map/mainframe-server.sh" | cut -d' ' -f1)" = "$SERVER_SHA256" ]; then
    bash "$map/mainframe-server.sh" eigen
    exit $?
  fi
done
echo "Het script kon niet worden opgehaald. Kijk of je server internet heeft en probeer het nog een keer." >&2
exit 1
