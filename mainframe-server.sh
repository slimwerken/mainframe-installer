#!/bin/bash
# Mainframe op een server: de server inrichten (Ubuntu 24.04 of nieuwer, x86_64 of arm64).
#
# Bart, 10 december 2026: alles wat op zijn proefserver met de hand ging, moet voor een lid vanzelf gaan.
# Ontwerp en metingen: projecten/mainframe-os/docs/mainframe-op-een-server.md.
#
# Twee delen:
#
#   1. Zonder argument, als root (Hostinger draait hem als post-install script: /post_install, uitvoer naar
#      /post_install.log). Alles wat zonder het lid kan: gebruiker mainframe, veiligheidsupdates, ssh dicht
#      voor wachtwoorden en root, ufw, Tailscale, Claude Code, Codex, Bun, de Orca-server. Bevat geen
#      gegevens van het lid en geen sleutels. Twee keer draaien maakt niets kapot.
#
#   2. Opdrachten die de app daarna over ssh geeft (als gebruiker mainframe; de root-opdrachten via een
#      smalle sudo-regel die alleen dit script toestaat):
#        stand                       de voortgang als JSON (geen geheimen)
#        tailscale-login [--sleutel-stdin] [--label]   (root) Tailscale aan; de inloglink komt in de voortgang
#        dicht                       (root) als Tailscale draait: ssh alleen nog via Tailscale, Orca aan
#        lid                         de Mainframe-installer met ophalen, sleutelpaar, app, inloggen
#                                    (leest {"code","email","repo"} als JSON van stdin)
#        claude-code                 de code van de Claude-inlogpagina doorgeven (van stdin)
#        codex-overslaan             Codex later inloggen
#        hoofdsleutel                de hoofdsleutel van het lid, na een ja in de app (van stdin, nooit in een log)
#        orca-koppelcode             de koppelcode van de Orca-server (alleen naar stdout, voor de app)
#
#   3. eigen (root, in een terminal): een server die je al hebt (Bart, 23 december 2026: "zo makkelijk mogelijk").
#      Alles in een keer, met de vragen in de terminal. Laat je firewall en ssh met rust: daar kan al van alles op
#      draaien. bootstrap/server.sh van de installer haalt dit bestand op en start het zo.
#
# Voortgang voor de app: /var/log/mainframe-server/voortgang.jsonl (root-deel) en
# ~mainframe/.local/state/mainframe-server/voortgang.jsonl (lid-deel). Een regel per stap, JSON, zonder
# sleutels. Het leesbare logboek: /var/log/mainframe-server/inrichten.log. Alles wat dit script schrijft
# gaat eerst door een filter dat sleutels, codes en inloglinks onleesbaar maakt. Nooit set -x.
set -uo pipefail
umask 022
export DEBIAN_FRONTEND=noninteractive
export LC_ALL=C.UTF-8
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

GEBRUIKER=mainframe
THUIS=/home/$GEBRUIKER
LOGMAP=/var/log/mainframe-server
VOORTGANG=$LOGMAP/voortgang.jsonl
LOGBOEK=$LOGMAP/inrichten.log
EIGEN=/usr/local/sbin/mainframe-server
RUN=/run/mainframe-server
ETC=/etc/mainframe-server
LID_STAAT=$THUIS/.local/state/mainframe-server
LID_CONF=$THUIS/.config/mainframe-server
# Voor tests: andere bronnen (een eigen spiegel). Standaard de officiele plekken.
ORCA_RELEASE="${MF_ORCA_RELEASE:-https://github.com/stablyai/orca/releases/latest/download}"
NPM_REGISTER="${MF_NPM_REGISTER:-https://registry.npmjs.org}"
# Twee plekken met hetzelfde bestand: een webhost geeft een adres uit een datacenter soms een tussenpagina (23 dec 2026).
INSTALLER_BRON="${MF_INSTALLER_BRON:-https://raw.githubusercontent.com/slimwerken/mainframe-installer/main/installeer.sh https://slimwerken.ai/installeer/installeer.sh}"

# ---------------------------------------------------------------------------------------------------------
# Sleutels nooit in een log. Patronen: Tailscale-authkey, Anthropic, OpenAI, GitHub, Gemini, licentiecodes,
# Orca-koppelcodes, inloglinks (wie de link heeft kan de server aan een ander account hangen), Bearer, en
# lange hex-sleutels. MF_KANARIE (alleen tests) wordt ook weggehaald, zodat een test kan bewijzen dat het filter werkt.
# ---------------------------------------------------------------------------------------------------------
schoon() {
  sed -u -E \
    -e 's/tskey-[A-Za-z0-9_-]+/tskey-****/g' \
    -e 's/sk-ant-[A-Za-z0-9_-]+/sk-ant-****/g' \
    -e 's/sk-(proj-)?[A-Za-z0-9_-]{20,}/sk-****/g' \
    -e 's/(gh[pousr]_|github_pat_)[A-Za-z0-9_]{10,}/\1****/g' \
    -e 's/AIza[0-9A-Za-z_-]{20,}/AIza****/g' \
    -e 's/AQ\.[0-9A-Za-z_.-]{20,}/AQ.****/g' \
    -e 's/MF-[A-Z0-9]{4}-[A-Z0-9]{4}/MF-****/g' \
    -e 's#orca://pair[^[:space:]"]*#orca://pair?****#g' \
    -e 's#(login\.tailscale\.com/a/)[A-Za-z0-9]+#\1****#g' \
    -e 's#(claude\.(ai|com)/[^[:space:]"]*[?&](code|state)=)[^[:space:]&"]+#\1****#g' \
    -e 's/([Bb]earer )[A-Za-z0-9._~+\/=-]+/\1****/g' \
    -e 's/[0-9a-fA-F]{64}/****/g' \
    -e "s/${MF_KANARIE:-@@geen-kanarie@@}/****/g"
}

nu() { date -u +%Y-%m-%dT%H:%M:%SZ; }
log() { printf '%s %s\n' "$(nu)" "$*"; }

# Een regel voortgang. Alleen namen en gewone tekst; extra velden als sleutel=waarde (link, code, adres).
# Python bouwt de JSON, zodat aanhalingstekens in een tekst nooit de regel breken.
meld() {
  local stap=$1 stand=$2 tekst=$3; shift 3
  python3 - "$VOORTGANG" "$stap" "$stand" "$tekst" "$@" <<'PY'
import json, sys, time
pad, stap, stand, tekst, *rest = sys.argv[1:]
regel = {"t": int(time.time()), "fase": "root", "stap": stap, "stand": stand, "tekst": tekst}
for kv in rest:
    k, _, v = kv.partition("=")
    regel[k] = v
with open(pad, "a", encoding="utf-8") as f:
    f.write(json.dumps(regel, ensure_ascii=False) + "\n")
PY
  log "[$stap] $stand: $tekst"
}

# Een stap: eerst kijken of hij al gedaan is (dan alleen "klaar" melden), anders doen.
stap() {
  local naam=$1 tekst=$2 functie=$3
  meld "$naam" bezig "$tekst"
  if "$functie"; then
    meld "$naam" klaar "$tekst"
  else
    meld "$naam" fout "$tekst lukte niet. Kijk in $LOGBOEK."
    FOUTEN=$((FOUTEN + 1))
  fi
}

apt_installeer() {
  # Uitvoer van apt in een eigen bestand: bij een fout komen alleen de laatste regels in het logboek.
  export NEEDRESTART_MODE=a NEEDRESTART_SUSPEND=1
  apt-get -o DPkg::Lock::Timeout=900 -qq update >"$RUN/apt.uit" 2>&1 || true
  if ! apt-get -o DPkg::Lock::Timeout=900 -y -qq install --no-install-recommends "$@" >>"$RUN/apt.uit" 2>&1; then
    tail -15 "$RUN/apt.uit"
    return 1
  fi
}

als_lid() {
  # Een opdracht als de gebruiker mainframe, met een eigen thuismap en een gewone PATH.
  # Instellingen die naar de mappen van een ander wijzen (na sudo) gaan niet mee.
  runuser -u "$GEBRUIKER" -- env -u XDG_CONFIG_HOME -u XDG_DATA_HOME -u XDG_STATE_HOME -u XDG_CACHE_HOME HOME="$THUIS" USER="$GEBRUIKER" LOGNAME="$GEBRUIKER" \
    PATH="$THUIS/.local/bin:$THUIS/.bun/bin:/usr/local/bin:/usr/bin:/bin" "$@"
}

als_lid_systemctl() {
  systemctl --user -M "$GEBRUIKER@" "$@"
}

machine() {
  case "$(uname -m)" in
    x86_64 | amd64) echo x64 ;;
    aarch64 | arm64) echo arm64 ;;
    *) echo onbekend ;;
  esac
}

# Een download controleren tegen een SHA-256 of SHA-512 (base64, zoals npm hem geeft).
controleer_sha256() { [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$2" ]; }
controleer_npm() {
  python3 - "$1" "$2" <<'PY'
import base64, hashlib, sys
pad, integriteit = sys.argv[1:]
soort, _, waarde = integriteit.partition("-")
h = hashlib.new(soort, open(pad, "rb").read()).digest()
sys.exit(0 if base64.b64encode(h).decode() == waarde else 1)
PY
}

# =========================================================================================================
# Deel 1: de stappen zonder het lid
# =========================================================================================================

is_eigen_server() { [ -f "$ETC/eigen" ]; }

doe_basis() {
  if is_eigen_server; then
    apt_installeer ca-certificates curl git python3 bubblewrap unzip jq sudo tar xz-utils procps
    return
  fi
  apt_installeer ca-certificates curl git python3 ufw unattended-upgrades bubblewrap unzip jq openssh-server \
    sudo tar xz-utils procps
}

doe_updates() {
  # Automatische veiligheidsupdates. 50unattended-upgrades van Ubuntu doet standaard alleen de security-bron.
  cat >/etc/apt/apt.conf.d/20auto-upgrades <<'EOF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
APT::Periodic::AutocleanInterval "7";
EOF
  systemctl enable --now unattended-upgrades >/dev/null 2>&1 || true
  [ -f /etc/apt/apt.conf.d/50unattended-upgrades ] || return 1
  doe_swap
}

doe_swap() {
  # Stresstest 10 dec 2026 op een KVM 2 (2 kernen, 8 GB, zonder swap): bij 24 agents tegelijk bleef er 66 MB
  # geheugen over. Een swapbestand van 4 GB vangt zo'n piek op (trager in plaats van een agent die wegvalt);
  # swappiness 10 houdt het gewone werk in het geheugen.
  if [ -z "$(swapon --noheadings --show=NAME 2>/dev/null)" ]; then
    [ -f /swapfile ] || { fallocate -l 4G /swapfile 2>/dev/null || dd if=/dev/zero of=/swapfile bs=1M count=4096 status=none; } || return 1
    chmod 600 /swapfile
    mkswap /swapfile >/dev/null || return 1
    swapon /swapfile || return 1
  fi
  grep -q '^/swapfile ' /etc/fstab || echo '/swapfile none swap sw 0 0' >>/etc/fstab
  echo 'vm.swappiness=10' >/etc/sysctl.d/90-mainframe-swap.conf
  sysctl -q -p /etc/sysctl.d/90-mainframe-swap.conf >/dev/null 2>&1 || true
  [ -n "$(swapon --noheadings --show=NAME 2>/dev/null)" ]
}

doe_gebruiker() {
  if ! id "$GEBRUIKER" >/dev/null 2>&1; then
    useradd --create-home --shell /bin/bash "$GEBRUIKER" || return 1
  fi
  passwd -l "$GEBRUIKER" >/dev/null 2>&1 || true
  loginctl enable-linger "$GEBRUIKER" || return 1
  install -d -m 0700 -o "$GEBRUIKER" -g "$GEBRUIKER" "$THUIS/.local" "$THUIS/.local/bin" "$THUIS/.local/share" \
    "$THUIS/.local/state" "$LID_STAAT" "$THUIS/.config" "$LID_CONF" "$THUIS/.config/systemd" "$THUIS/.config/systemd/user"
  if is_eigen_server; then
    chgrp "$GEBRUIKER" "$LOGMAP" "$VOORTGANG" "$LOGBOEK" 2>/dev/null
    chmod 0750 "$LOGMAP"
    chmod 0640 "$VOORTGANG" "$LOGBOEK"
    return 0
  fi
  # De ssh-sleutel die de app bij Hostinger opgaf staat bij root; de app logt in als mainframe.
  # Hostinger kan de sleutel net na de start neerzetten: even wachten als hij er nog niet is.
  local tot=0
  while [ ! -s /root/.ssh/authorized_keys ] && [ $tot -lt 120 ]; do sleep 5; tot=$((tot + 5)); done
  install -d -m 0700 -o "$GEBRUIKER" -g "$GEBRUIKER" "$THUIS/.ssh"
  touch "$THUIS/.ssh/authorized_keys"
  if [ -s /root/.ssh/authorized_keys ]; then
    while IFS= read -r regel; do
      case "$regel" in
        ssh-ed25519\ * | ecdsa-sha2-*\ * | sk-ssh-ed25519*\ *)
          grep -qxF "$regel" "$THUIS/.ssh/authorized_keys" || printf '%s\n' "$regel" >>"$THUIS/.ssh/authorized_keys" ;;
      esac
    done </root/.ssh/authorized_keys
  fi
  chown "$GEBRUIKER:$GEBRUIKER" "$THUIS/.ssh/authorized_keys"
  chmod 0600 "$THUIS/.ssh/authorized_keys"
  # Smalle sudo-regel: mainframe mag alleen deze drie opdrachten van dit script als root draaien.
  local regel="$GEBRUIKER ALL=(root) NOPASSWD: $EIGEN tailscale-login, $EIGEN tailscale-login --sleutel-stdin, $EIGEN tailscale-login --label, $EIGEN tailscale-login --sleutel-stdin --label, $EIGEN dicht"
  printf '%s\n' "$regel" >"$ETC/sudoers.nieuw"
  if visudo -cf "$ETC/sudoers.nieuw" >/dev/null; then
    install -m 0440 "$ETC/sudoers.nieuw" /etc/sudoers.d/mainframe-server
  fi
  rm -f "$ETC/sudoers.nieuw"
  chgrp "$GEBRUIKER" "$LOGMAP" "$VOORTGANG" "$LOGBOEK" 2>/dev/null
  chmod 0750 "$LOGMAP"
  chmod 0640 "$VOORTGANG" "$LOGBOEK"
  [ -s "$THUIS/.ssh/authorized_keys" ] || { log "Nog geen ssh-sleutel bij root gevonden; de app kan nog niet inloggen."; return 1; }
}

doe_ssh() {
  # Wachtwoorden altijd uit. Root uit zodra mainframe een sleutel heeft (anders kom je er nooit meer in).
  local root=prohibit-password
  [ -s "$THUIS/.ssh/authorized_keys" ] && root=no
  cat >/etc/ssh/sshd_config.d/10-mainframe.conf <<EOF
# Mainframe-server: alleen met een sleutel, nooit als root.
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin $root
PubkeyAuthentication yes
# Versie niet uitschreeuwen (verbergt het -Nubuntu-staartje in de banner) en alleen
# sterke algoritmen; de zwakke MAC's (sha1, umac-64, md5) eruit. Veiligheidsscan 18 dec 2026.
DebianBanner no
KexAlgorithms sntrup761x25519-sha512@openssh.com,curve25519-sha256,curve25519-sha256@libssh.org,diffie-hellman-group16-sha512,diffie-hellman-group18-sha512
Ciphers chacha20-poly1305@openssh.com,aes256-gcm@openssh.com,aes128-gcm@openssh.com,aes256-ctr,aes192-ctr,aes128-ctr
MACs hmac-sha2-512-etm@openssh.com,hmac-sha2-256-etm@openssh.com,umac-128-etm@openssh.com
EOF
  # Een bestand van de cloud-image dat wachtwoorden weer aanzet (50-cloud-init.conf) wint anders: het eerste wint.
  for f in /etc/ssh/sshd_config.d/*.conf; do
    [ "$f" = /etc/ssh/sshd_config.d/10-mainframe.conf ] && continue
    grep -qiE '^\s*PasswordAuthentication\s+yes' "$f" 2>/dev/null && sed -i -E 's/^\s*PasswordAuthentication\s+yes/PasswordAuthentication no/I' "$f"
  done
  install -d -m 0755 /run/sshd
  sshd -t || return 1
  systemctl reload ssh 2>/dev/null || systemctl reload sshd 2>/dev/null || systemctl restart ssh
}

tailscale_draait() {
  command -v tailscale >/dev/null 2>&1 || return 1
  tailscale status --json 2>/dev/null | python3 -c 'import json,sys; sys.exit(0 if json.load(sys.stdin).get("BackendState")=="Running" else 1)'
}

doe_firewall() {
  ufw --force default deny incoming >/dev/null
  ufw --force default allow outgoing >/dev/null
  # Alles via Tailscale mag binnen (ssh, Orca, de app). Van buiten niets.
  ufw allow in on tailscale0 comment 'mainframe: alles via Tailscale' >/dev/null
  ufw --force delete limit 22/tcp >/dev/null 2>&1 || true
  if [ -f "$ETC/dicht" ] && tailscale_draait; then
    ufw --force delete allow 22/tcp >/dev/null 2>&1 || true
  else
    # Tijdelijke deur voor de app tot Tailscale draait: alleen ssh, en ssh kan alleen met een sleutel. Geen "limit":
    # die liet de app zelf buiten (6 verbindingen per 30 seconden, gemeten 10 dec 2026).
    ufw allow 22/tcp comment 'mainframe-tijdelijk: tot Tailscale draait' >/dev/null
  fi
  ufw --force enable >/dev/null
  grep -q 'Status: active' <<<"$(ufw status)"
}

doe_tailscale() {
  if ! command -v tailscale >/dev/null 2>&1; then
    curl -fsSL --retry 3 https://tailscale.com/install.sh -o "$RUN/tailscale-install.sh" || return 1
    sh "$RUN/tailscale-install.sh" >/dev/null 2>&1 || return 1
    rm -f "$RUN/tailscale-install.sh"
  fi
  systemctl enable --now tailscaled >/dev/null 2>&1
  command -v tailscale >/dev/null
}

doe_claude() {
  if ! als_lid "$THUIS/.local/bin/claude" --version >/dev/null 2>&1; then
    local poging
    for poging in 1 2 3; do
      als_lid bash -c 'curl -fsSL https://claude.ai/install.sh | bash' >/dev/null 2>&1 && break
      sleep $((poging * 10))
    done
  fi
  als_lid "$THUIS/.local/bin/claude" --version >/dev/null 2>&1
}

doe_bwrap() {
  # Codex werkt in een zandbak (bubblewrap). Ubuntu 24.04 verbiedt die zonder AppArmor-profiel (gemeten:
  # "bwrap: loopback: Failed RTM_NEWADDR"). Ubuntu 26.04 heeft zelf bwrap-userns-restrict; dan niets doen.
  local p=/etc/apparmor.d/bwrap-mainframe
  if [ "$(cat /proc/sys/kernel/apparmor_restrict_unprivileged_userns 2>/dev/null)" = 1 ] \
    && [ ! -f /etc/apparmor.d/bwrap-userns-restrict ] && [ ! -f "$p" ]; then
    cat >"$p" <<'PROFIEL'
# Mainframe-server: bubblewrap mag een user namespace maken (zandbak van Codex), zoals Ubuntu het aanraadt.
abi <abi/4.0>,
include <tunables/global>
profile bwrap /usr/bin/bwrap flags=(unconfined) {
  userns,
  include if exists <local/bwrap>
}
PROFIEL
    apparmor_parser -r "$p" || return 1
  fi
  als_lid bwrap --ro-bind / / --dev /dev --proc /proc --unshare-all /bin/true
}

doe_codex() {
  # Het npm-pakket van OpenAI uitpakken (geen Node nodig). Het losse GitHub-bestand mist codex-code-mode-host.
  local m triple tag meta versie url integriteit doel
  m=$(machine)
  case "$m" in
    x64) triple=x86_64-unknown-linux-musl; tag=linux-x64 ;;
    arm64) triple=aarch64-unknown-linux-musl; tag=linux-arm64 ;;
    *) return 1 ;;
  esac
  meta=$(curl -fsSL --retry 3 "$NPM_REGISTER/@openai/codex") || return 1
  versie=$(printf '%s' "$meta" | jq -r --arg t "$tag" '."dist-tags"[$t] // empty')
  [ -n "$versie" ] || return 1
  doel="$THUIS/.local/share/codex-npm/$versie"
  if [ ! -x "$doel/package/vendor/$triple/bin/codex" ]; then
    url=$(printf '%s' "$meta" | jq -r --arg v "$versie" '.versions[$v].dist.tarball // empty')
    integriteit=$(printf '%s' "$meta" | jq -r --arg v "$versie" '.versions[$v].dist.integrity // empty')
    [ -n "$url" ] && [ -n "$integriteit" ] || return 1
    case "$url" in "$NPM_REGISTER"/*) ;; *) return 1 ;; esac
    curl -fsSL --retry 3 "$url" -o "$RUN/codex.tgz" || return 1
    controleer_npm "$RUN/codex.tgz" "$integriteit" || { log "Codex: de download klopt niet met npm; niet uitgepakt."; rm -f "$RUN/codex.tgz"; return 1; }
    install -d -o "$GEBRUIKER" -g "$GEBRUIKER" "$doel"
    tar -xzf "$RUN/codex.tgz" -C "$doel" --no-same-owner || return 1
    chown -R "$GEBRUIKER:$GEBRUIKER" "$THUIS/.local/share/codex-npm"
    rm -f "$RUN/codex.tgz"
  fi
  ln -sfn "$doel/package/vendor/$triple/bin/codex" "$THUIS/.local/bin/codex"
  chown -h "$GEBRUIKER:$GEBRUIKER" "$THUIS/.local/bin/codex"
  als_lid "$THUIS/.local/bin/codex" --version >/dev/null 2>&1
}

doe_bun() {
  if ! als_lid "$THUIS/.bun/bin/bun" --version >/dev/null 2>&1; then
    als_lid bash -c 'curl -fsSL https://bun.sh/install | bash' >/dev/null 2>&1 || return 1
  fi
  als_lid "$THUIS/.bun/bin/bun" --version >/dev/null 2>&1
}

doe_orca() {
  # De serverversie van Orca, met de controlesom van dezelfde release. De dienst start pas na Tailscale
  # (hij luistert alleen op het Tailscale-adres), zie dicht.
  local m bestand basis
  m=$(machine)
  [ "$m" = onbekend ] && return 1
  bestand="orca-server-linux-$m.tar.gz"
  basis="$THUIS/.local/share/orca-server"
  curl -fsSL --retry 3 "$ORCA_RELEASE/orca-server-sha256sums.txt" -o "$RUN/orca-sommen.txt" || return 1
  local som
  som=$(awk -v b="$bestand" '$2==b || $2=="*"b {print $1}' "$RUN/orca-sommen.txt" | head -1)
  [ -n "$som" ] || return 1
  if [ -f "$basis/.som" ] && [ "$(cat "$basis/.som")" = "$som" ] && [ -x "$basis/huidig/bin/orca-ide" ]; then
    return 0
  fi
  curl -fsSL --retry 3 "$ORCA_RELEASE/$bestand" -o "$RUN/$bestand" || return 1
  controleer_sha256 "$RUN/$bestand" "$som" || { log "Orca: de download klopt niet met de controlesom; niet uitgepakt."; rm -f "$RUN/$bestand"; return 1; }
  install -d -o "$GEBRUIKER" -g "$GEBRUIKER" "$basis"
  tar -xzf "$RUN/$bestand" -C "$basis" --no-same-owner || return 1
  local map
  map=$(tar -tzf "$RUN/$bestand" | head -1 | cut -d/ -f1)
  ln -sfn "$basis/$map" "$basis/huidig"
  printf '%s\n' "$som" >"$basis/.som"
  chown -R "$GEBRUIKER:$GEBRUIKER" "$basis"
  rm -f "$RUN/$bestand" "$RUN/orca-sommen.txt"
  [ -x "$basis/huidig/bin/orca-ide" ]
}

hoofd_root() {
  [ "$(id -u)" = 0 ] || { echo "Dit deel draait als root (Hostinger doet dat vanzelf)." >&2; exit 1; }
  install -d -m 0755 "$ETC" "$RUN"
  install -d -m 0750 "$LOGMAP"
  touch "$VOORTGANG" "$LOGBOEK"
  # Alles wat hierna komt gaat door het filter, ook naar /post_install.log.
  exec 4>&1
  exec > >(schoon | tee -a "$LOGBOEK" >&4) 2>&1
  SCHOON_PID=$!
  log "Mainframe-server inrichten (versie $(sha256sum "$0" | cut -c1-12))."
  # Het script bewaart zichzelf, zodat de app hem later kan aanroepen.
  if [ "$(readlink -f "$0")" != "$EIGEN" ]; then install -m 0755 "$0" "$EIGEN"; fi
  FOUTEN=0
  stap basis "Basisprogramma's" doe_basis
  stap gebruiker "Gebruiker mainframe" doe_gebruiker
  if ! is_eigen_server; then
    stap ssh "Inloggen alleen met een sleutel" doe_ssh
    stap updates "Automatische veiligheidsupdates" doe_updates
    stap firewall "Firewall" doe_firewall
  fi
  stap tailscale "Tailscale" doe_tailscale
  stap claude-programma "Claude Code" doe_claude
  stap codex-programma "Codex" doe_codex
  stap zandbak "Zandbak voor Codex" doe_bwrap
  stap bun "Bun" doe_bun
  stap orca "Orca-server" doe_orca
  if [ "$FOUTEN" = 0 ]; then
    date -u +%s >"$ETC/voorbereid"
    meld voorbereid klaar "De server is voorbereid. De app gaat verder."
  else
    meld voorbereid fout "$FOUTEN stap(pen) lukten niet. Draai dit script nog eens; wat al klaar is blijft staan."
  fi
  # Het filter eerst laten leeglopen, anders mist /post_install.log de laatste regels.
  exec >&4 2>&4
  wait "$SCHOON_PID" 2>/dev/null || true
  return "$FOUTEN"
}

# =========================================================================================================
# Deel 2: opdrachten van de app
# =========================================================================================================

ts_naam() {
  local naam=mainframe-server
  [ -f "$ETC/naam" ] && naam=$(tr -cd 'a-z0-9-' <"$ETC/naam" | cut -c1-40)
  echo "${naam:-mainframe-server}"
}

opdracht_tailscale_login() {
  [ "$(id -u)" = 0 ] || { echo '{"ok":false,"fout":"alleen als root"}'; return 1; }
  exec 3>&1
  exec > >(schoon >>"$LOGBOEK") 2>&1
  local sleutel=0 label=0 a
  for a in "$@"; do
    case "$a" in
      --sleutel-stdin) sleutel=1 ;;
      --label) label=1 ;;
      *) echo '{"ok":false,"fout":"onbekende optie"}' >&3; return 2 ;;
    esac
  done
  if tailscale_draait; then
    meld tailscale-login klaar "Tailscale draait al." adres="$(tailscale ip -4 2>/dev/null | head -1)"
    echo '{"ok":true,"stand":"klaar"}' >&3
    return 0
  fi
  install -d -m 0700 "$RUN"
  local args=(up --hostname="$(ts_naam)" --timeout=30m)
  [ "$label" = 1 ] && args+=(--advertise-tags=tag:mainframe-server)
  # Alleen voor de proef met een eigen Tailscale-server (headscale); leden gebruiken altijd die van Tailscale.
  [ -f "$ETC/proef-login-server" ] && args+=(--login-server="$(head -1 "$ETC/proef-login-server")")
  if [ "$sleutel" = 1 ]; then
    # De authkey komt van stdin in een bestand dat alleen root kan lezen, en via file: naar Tailscale.
    # Zo staat hij nooit op een opdrachtregel, in een proceslijst of in een log.
    (umask 077; head -c 400 | tr -d '\r\n ' >"$RUN/ts.sleutel")
    args+=(--auth-key="file:$RUN/ts.sleutel")
  fi
  rm -f "$RUN/ts-up.uit"
  # 3>&- : anders houdt tailscale up de ssh-verbinding van de app open tot hij klaar is (gemeten: de app hing).
  (umask 077; setsid tailscale "${args[@]}" >"$RUN/ts-up.uit" 2>&1 </dev/null 3>&- &)
  local tot=0 link=""
  while [ $tot -lt 60 ]; do
    sleep 1; tot=$((tot + 1))
    tailscale_draait && break
    link=$(grep -oE 'https://login\.tailscale\.com/a/[A-Za-z0-9]+' "$RUN/ts-up.uit" 2>/dev/null | head -1)
    # Proef met een eigen Tailscale-server (headscale): die geeft een eigen registratielink.
    [ -z "$link" ] && [ -f "$ETC/proef-login-server" ] \
      && link=$(grep -oE 'https?://[^[:space:]]+/register/[A-Za-z0-9_-]+' "$RUN/ts-up.uit" 2>/dev/null | head -1)
    [ -n "$link" ] && break
  done
  if [ "$sleutel" = 1 ]; then sleep 5; shred -u "$RUN/ts.sleutel" 2>/dev/null || rm -f "$RUN/ts.sleutel"; fi
  if tailscale_draait; then
    meld tailscale-login klaar "Tailscale draait." adres="$(tailscale ip -4 | head -1)"
    echo '{"ok":true,"stand":"klaar"}' >&3
  elif [ -n "$link" ]; then
    # De link alleen in de voortgang (leesbaar voor root en mainframe), nooit in het logboek.
    python3 - "$VOORTGANG" "$link" <<'PY'
import json, sys, time
with open(sys.argv[1], "a", encoding="utf-8") as f:
    f.write(json.dumps({"t": int(time.time()), "fase": "root", "stap": "tailscale-login", "stand": "wacht",
                        "tekst": "Log in bij Tailscale met de link.", "link": sys.argv[2]}) + "\n")
PY
    log "[tailscale-login] wacht: inloglink staat klaar in de voortgang."
    echo '{"ok":true,"stand":"wacht"}' >&3
  else
    local fout
    fout=$(tail -3 "$RUN/ts-up.uit" 2>/dev/null | schoon | tr '\n' ' ' | cut -c1-300)
    meld tailscale-login fout "Tailscale startte niet: $fout"
    echo '{"ok":false,"stand":"fout"}' >&3
    return 1
  fi
}

orca_dienst() {
  # Orca: alleen op het Tailscale-adres, nooit van buiten. Elke start maakt een nieuwe koppelcode in ready.log.
  local ip=$1
  install -d -m 0700 -o "$GEBRUIKER" -g "$GEBRUIKER" "$THUIS/.local/state/orca-server"
  cat >"$THUIS/.config/systemd/user/orca-server.service" <<EOF
[Unit]
Description=Orca zonder scherm (alleen via Tailscale)
After=network-online.target

[Service]
Environment=PATH=%h/.local/bin:%h/.bun/bin:/usr/local/bin:/usr/bin:/bin
UMask=0077
ExecStart=%h/.local/share/orca-server/huidig/bin/orca-ide serve --port 6768 --bind $ip --pairing-address $ip --refuse-public --project-root %h/Mainframe --json
StandardOutput=append:%h/.local/state/orca-server/ready.log
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
EOF
  chown "$GEBRUIKER:$GEBRUIKER" "$THUIS/.config/systemd/user/orca-server.service"
  als_lid_systemctl daemon-reload
  als_lid_systemctl enable orca-server.service >/dev/null 2>&1
  als_lid_systemctl restart orca-server.service
  # De app mag zichzelf binnen je Tailscale openzetten (mainframe_app.py altijd aan, in het lid-deel).
  tailscale set --operator="$GEBRUIKER" >/dev/null 2>&1 || log "tailscale set --operator lukte niet."
}

opdracht_dicht() {
  [ "$(id -u)" = 0 ] || { echo '{"ok":false,"fout":"alleen als root"}'; return 1; }
  exec 3>&1
  exec > >(schoon >>"$LOGBOEK") 2>&1
  if ! tailscale_draait; then
    meld dicht fout "Tailscale draait nog niet. Eerst inloggen bij Tailscale."
    echo '{"ok":false,"fout":"tailscale draait niet"}' >&3
    return 1
  fi
  local ip
  ip=$(tailscale ip -4 | head -1)
  case "$ip" in 100.*) ;; *) echo '{"ok":false,"fout":"geen tailscale-adres"}' >&3; return 1 ;; esac
  orca_dienst "$ip"
  # Pas nu de tijdelijke deur dicht: ssh kan alleen nog via Tailscale.
  touch "$ETC/dicht"
  ufw --force delete allow 22/tcp >/dev/null 2>&1 || true
  # Geen pijp: met pipefail kan grep -q bij een treffer toch 'mislukt' geven (shellcheck SC2337), en dan
  # zou dicht 'gelukt' melden terwijl de deur nog open staat.
  grep -qE '^22/tcp +(ALLOW|LIMIT)' <<<"$(ufw status)" && { meld dicht fout "De tijdelijke ssh-deur ging niet dicht."; echo '{"ok":false}' >&3; return 1; }
  # De app op https binnen je eigen Tailscale (werkt als HTTPS in je Tailscale aan staat; anders later).
  timeout 20 tailscale serve --bg 8081 >/dev/null 2>&1 || log "tailscale serve lukte niet (HTTPS staat misschien uit in Tailscale)."
  meld dicht klaar "De server is alleen nog via Tailscale bereikbaar." adres="$ip"
  echo "{\"ok\":true,\"adres\":\"$ip\"}" >&3
}

opdracht_stand() {
  python3 - "$VOORTGANG" "$LID_STAAT/voortgang.jsonl" "$ETC" <<'PY'
import json, os, sys
uit = {"regels": [], "stappen": {}}
for pad in sys.argv[1:3]:
    try:
        with open(pad, encoding="utf-8") as f:
            for r in f:
                try:
                    d = json.loads(r)
                except ValueError:
                    continue
                uit["regels"].append(d)
                uit["stappen"][d.get("stap", "?")] = d
    except OSError:
        pass
# Tailscale live: het inloggen gebeurt in de browser van het lid, dus niemand schrijft dan een regel. Draait hij,
# dan is die stap klaar, met het adres erbij.
try:
    import subprocess
    ts = json.loads(subprocess.run(["tailscale", "status", "--json"], capture_output=True, text=True, timeout=15).stdout or "{}")
    if ts.get("BackendState") == "Running":
        v4 = [a for a in (ts.get("Self") or {}).get("TailscaleIPs") or [] if a.count(".") == 3]
        if v4:
            uit["stappen"]["tailscale-login"] = {"fase": "root", "stap": "tailscale-login", "stand": "klaar",
                                                 "tekst": "Tailscale draait.", "adres": v4[0]}
except (OSError, ValueError, subprocess.SubprocessError):
    pass
uit["regels"].sort(key=lambda d: d.get("t", 0))
uit["regels"] = uit["regels"][-60:]
uit["voorbereid"] = os.path.exists(os.path.join(sys.argv[3], "voorbereid"))
uit["dicht"] = os.path.exists(os.path.join(sys.argv[3], "dicht"))
print(json.dumps(uit, ensure_ascii=False))
PY
}

# Staat de Hostinger-code in een sleutelbestand? De namen zijn leesbaar, de waarden niet. Een lege waarde telt niet.
heeft_hostinger_code() {
  [ -n "$(find "$1" \( -name .git -o -name node_modules \) -prune -o -type f \( -name '.env*' -o -name '*.versleuteld' \) \
    -exec grep -lE "^[[:space:]]*(export[[:space:]]+)?HOSTINGER_API_(TOKEN|KEY)[[:space:]]*=[[:space:]]*[\"']?[^[:space:]\"'#]" {} + 2>/dev/null)" ]
}

opdracht_hoofdsleutel() {
  # Zonder hoofdsleutel gaan de vergrendelde sleutels uit de back-up hier niet open en doet elke automatisering die
  # een sleutel nodig heeft niets (gemeten op een echte server, 25 dec 2026). Het lid zegt eerst ja in de app.
  # De sleutel gaat van stdin rechtstreeks naar het sleutelscript: nooit op een opdrachtregel en nooit in een log.
  [ "$(id -un)" = "$GEBRUIKER" ] || { echo '{"ok":false,"fout":"alleen als mainframe"}'; return 1; }
  # De hoofdsleutel opent alles. Staat de Hostinger-code tussen de sleutels, dan kon wie op de server komt je servers
  # wissen of bijkopen. Dan gaat er niets open. Eerst bijwerken: misschien heeft het lid hem net weggehaald.
  timeout 60 git -C "$THUIS/Mainframe" pull -q --ff-only </dev/null >/dev/null 2>&1 || true
  if heeft_hostinger_code "$THUIS/Mainframe"; then
    echo '{"ok":false,"reden":"hostinger"}'
    return 0
  fi
  local uit
  uit=$(cd "$THUIS/Mainframe" && head -c 200 | head -1 | timeout 120 python3 overig/scripts/mainframe_sleutels.py plak "$THUIS/Mainframe" 2>/dev/null | tail -1)
  python3 - "$LID_STAAT/voortgang.jsonl" "$uit" <<'PY'
import json, sys, time
try:
    d = json.loads(sys.argv[2])
except ValueError:
    d = {}
if isinstance(d, dict) and d.get("ok"):
    with open(sys.argv[1], "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": int(time.time()), "fase": "lid", "stap": "sleutels", "stand": "klaar",
                            "tekst": "Je server kan bij je sleutels."}) + "\n")
    print(json.dumps({"ok": True}))
else:
    print(json.dumps({"ok": False, "fout": str((d or {}).get("fout") or "")[:300]}))
PY
}

opdracht_orca_koppelcode() {
  # Alleen de laatste koppelcode, alleen naar de app (stdout). Nooit in een log of de voortgang.
  python3 - "$THUIS/.local/state/orca-server/ready.log" <<'PY'
import json, sys
code = ""
try:
    for r in open(sys.argv[1], encoding="utf-8"):
        r = r.strip()
        if not r.startswith("{"):
            continue
        try:
            d = json.loads(r)
        except ValueError:
            continue
        url = ((d.get("pairing") or {}).get("url") if isinstance(d, dict) else None) or ""
        if url.startswith("orca://pair"):
            code = url
except OSError:
    pass
print(json.dumps({"ok": bool(code), "code": code}))
PY
}

opdracht_app_koppellink() {
  # Een link om het Mainframe op deze server in de browser van het lid te openen. De app hier maakt de code (tien
  # minuten geldig, een keer te gebruiken). Alleen naar stdout, voor de app; nooit in een log of de voortgang.
  [ "$(id -un)" = "$GEBRUIKER" ] || { echo '{"ok":false,"fout":"alleen als mainframe"}'; return 1; }
  python3 - "$THUIS/Mainframe" <<'PY'
import json, subprocess, sys
from pathlib import Path
map_ = Path(sys.argv[1])
sys.path.insert(0, str(map_ / "overig/scripts"))


def tailscale(*a):
    r = subprocess.run(["tailscale", *a], capture_output=True, text=True, timeout=15)
    return json.loads(r.stdout or "{}")


def adres_van_tailscale(poort):
    """Zette "altijd aan" het adres nog niet klaar, dan weet Tailscale zelf waar de app openstaat."""
    naam = str((tailscale("status", "--json").get("Self") or {}).get("DNSName") or "").rstrip(".")
    web = (tailscale("serve", "status", "--json").get("Web") or {}).get(f"{naam}:443") or {}
    doel = str(((web.get("Handlers") or {}).get("/") or {}).get("Proxy") or "")
    return f"https://{naam}" if naam and doel.rstrip("/").endswith(f":{poort}") else None


url, fout = "", ""
try:
    import mainframe_app as app
    paden = app.Paden(map_, (map_ / ".mainframe/app").resolve())
    info = app.draaiende_server(paden)
    if not info:
        fout = "de app draait niet"
    else:
        adres = app.tailscale_adres(paden) or adres_van_tailscale(int(info["poort"]))
        code = app.vraag_koppelcode(f"http://127.0.0.1:{int(info['poort'])}") if adres else None
        fout = "de app staat niet open in Tailscale" if not adres else "" if code else "de app gaf geen code"
        url = f"{adres}/__telefoon/koppelen#code={code.replace('-', '')}" if code else ""
except Exception as e:  # noqa: BLE001 - alleen de soort fout, nooit de inhoud
    fout = type(e).__name__
print(json.dumps({"ok": bool(url), "url": url, "fout": fout}))
PY
}

opdracht_netwerk() {
  # Je andere computers: een ronde koppelen, en zeggen bij welke vaste computer deze server op een ja wacht. De computer die
  # hem inrichtte geeft dat ja door. Stdin: {} of {"toelaten": {"id", "hash"}} om die computer hier zelf toe te laten.
  [ "$(id -un)" = "$GEBRUIKER" ] || { echo '{"ok":false,"fout":"alleen als mainframe"}'; return 1; }
  python3 -c "$(cat <<'PY'
import json, re, sys
from pathlib import Path
map_ = Path(sys.argv[1])
sys.path.insert(0, str(map_ / "overig/scripts"))
uit = {"ok": False, "zelf": "", "klaar": [], "wacht": [], "fout": ""}
try:
    wens = (json.loads(sys.stdin.read() or "{}").get("toelaten") or {})
    import mainframe_netwerk as mn
    st = mn.netstatus()
    app = mn.eigen_app(st)[1]
    if not app:
        uit["fout"] = "de app staat nog niet open in Tailscale"
    else:
        if wens:
            leden = json.loads((mn.config_map() / "netwerk-server.json").read_text()).get("leden") or []
            if any(l.get("id") == wens.get("id") and l.get("hash") == wens.get("hash") and l.get("stand") == "wacht" for l in leden):
                mn.zeg_lokaal(app, "toelaten", {"id": wens["id"], "hash": wens["hash"]})
        mn.ronde("vast", lambda _: None)
        uit.update(ok=True, zelf=str((st.get("Self") or {}).get("ID") or ""))
        for n, s in mn.lees()["servers"].items():
            if s.get("stand") == "toegelaten":
                uit["klaar"].append(n)
            elif s.get("stand") == "wacht" and s.get("geheim"):
                uit["wacht"].append({"id": n, "naam": str(s.get("naam") or ""), "hash": mn.hash_van(s["geheim"])})
except Exception as e:  # noqa: BLE001 - alleen de soort fout, nooit de inhoud
    uit["fout"] = type(e).__name__
print(json.dumps(uit))
PY
)" "$THUIS/Mainframe"
}

opdracht_invoer() {
  # claude-code: een regel van stdin naar een bestand dat alleen mainframe kan lezen; de inlog pakt hem op.
  local naam=$1
  install -d -m 0700 "$LID_CONF"
  (umask 077; head -c 300 | head -1 | tr -d '\r' >"$LID_CONF/$naam.nieuw" && mv "$LID_CONF/$naam.nieuw" "$LID_CONF/$naam")
  echo '{"ok":true}'
}

opdracht_lid() {
  [ "$(id -un)" = "$GEBRUIKER" ] || { echo '{"ok":false,"fout":"alleen als mainframe"}'; return 1; }
  install -d -m 0700 "$LID_STAAT" "$LID_CONF" "$THUIS/.local/share/mainframe-server"
  export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
  # Code, adres en de gekozen back-up komen van stdin (nooit op de opdrachtregel).
  (umask 077; head -c 2000 >"$LID_CONF/invoer.json")
  python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); assert isinstance(d,dict)' "$LID_CONF/invoer.json" 2>/dev/null \
    || { rm -f "$LID_CONF/invoer.json"; echo '{"ok":false,"fout":"geen geldige invoer"}'; return 1; }
  sed -n '/^#@@LID-BEGIN@@$/,/^#@@LID-EINDE@@$/p' "$EIGEN" | sed '1d;$d' >"$THUIS/.local/share/mainframe-server/lid.py"
  if systemctl --user is-active --quiet mainframe-server-lid.service 2>/dev/null; then
    echo '{"ok":true,"stand":"loopt al"}'
    return 0
  fi
  systemctl --user reset-failed mainframe-server-lid.service >/dev/null 2>&1 || true
  # Als eigen dienst: hij loopt door als de app de verbinding verbreekt.
  systemd-run --user --unit=mainframe-server-lid --collect \
    --setenv=PATH="$THUIS/.local/bin:$THUIS/.bun/bin:/usr/local/bin:/usr/bin:/bin" \
    --setenv=MF_INSTALLER_BRON="$INSTALLER_BRON" ${MF_KANARIE:+--setenv=MF_KANARIE="$MF_KANARIE"} \
    ${MF_PROEF_REPO:+--setenv=MF_PROEF_REPO="$MF_PROEF_REPO"} ${MF_PROEF_ZONDER_INLOG:+--setenv=MF_PROEF_ZONDER_INLOG=1} \
    /usr/bin/python3 "$THUIS/.local/share/mainframe-server/lid.py" >/dev/null 2>&1 \
    || { echo '{"ok":false,"fout":"starten lukte niet"}'; return 1; }
  echo '{"ok":true,"stand":"gestart"}'
}

opdracht_eigen() {
  # In een terminal, door de eigenaar van de server. Mag vaker: wat er al is blijft staan.
  [ "$(id -u)" = 0 ] || { echo "Zet sudo voor de opdracht: dit deel heeft beheerdersrechten nodig." >&2; return 1; }
  if ! command -v apt-get >/dev/null 2>&1 || ! command -v systemctl >/dev/null 2>&1 || [ "$(machine)" = onbekend ]; then
    echo "Dit werkt op Ubuntu en Debian (x86_64 of arm64). Op je server staat iets anders; volg de stappen in de installer." >&2
    return 1
  fi
  [ -r /dev/tty ] || { echo "Open een gewone terminal op je server en plak de opdracht daar." >&2; return 1; }
  if [ ! -f "$ETC/voorbereid" ] || is_eigen_server; then
    install -d -m 0755 "$ETC"; touch "$ETC/eigen"
  fi
  local vrij; vrij=$(df --output=avail -BG / | tail -1 | tr -dc 0-9)
  [ "${vrij:-99}" -ge 8 ] || { echo "Er is te weinig ruimte op je server: ${vrij} GB vrij, en er is ongeveer 8 GB nodig." >&2; return 1; }
  cat <<'TEKST'

  Mainframe op je server

  Dit komt erbij:      een gebruiker mainframe, Tailscale, Claude Code, Codex, Bun, Orca en je Mainframe.
  Dit blijft zoals het is: je firewall, ssh, je gebruikers en alles wat er al draait.
  Je Mainframe komt uit je back-up op GitHub. Houd je licentiecode bij de hand.

TEKST
  local antwoord=""
  read -r -p "  Druk op Enter om te beginnen, of op Ctrl en C om te stoppen. " antwoord </dev/tty || return 1
  # De vragen eerst, dan kun je daarna weglopen tot er iets te klikken valt.
  local code="" email=""
  if [ ! -f "$LID_STAAT/mainframe.klaar" ]; then
    while ! [[ "$code" =~ ^MF-[A-Z0-9]{4}-[A-Z0-9]{4}$ ]]; do
      read -r -p "  Je licentiecode (MF-XXXX-XXXX): " code </dev/tty || return 1
      code=$(printf %s "$code" | tr -d ' ' | tr '[:lower:]' '[:upper:]')
    done
    while ! [[ "$email" =~ ^[^[:space:]]+@[^[:space:]]+$ ]]; do read -r -p "  Het e-mailadres van je aankoop: " email </dev/tty || return 1; done
  fi
  printf '\n  Programma'"'"'s installeren. Dit duurt een paar minuten.\n'
  if ! (hoofd_root) >/dev/null 2>&1; then
    printf '\n  Niet alles lukte. Dit ging mis:\n'
    opdracht_stand | jq -r '.stappen[] | select(.stand == "fout") | "  - " + .tekst'
    echo "  Draai de opdracht nog een keer; wat al klaar is blijft staan."
    return 1
  fi
  if ! tailscale_draait; then
    (opdracht_tailscale_login) >/dev/null 2>&1
    local link; link=$(opdracht_stand | jq -r '.stappen["tailscale-login"].link // empty')
    if ! tailscale_draait; then
      [ -n "$link" ] || { echo "  Tailscale gaf geen inloglink. Draai de opdracht nog een keer." >&2; return 1; }
      printf '\n  Open deze link en log in met hetzelfde Tailscale-account als op je andere computers:\n\n  %s\n\n' "$link"
      local tot=0
      while ! tailscale_draait; do
        sleep 3; tot=$((tot + 3)); [ $tot -lt 1800 ] || { echo "  Geen login gezien. Draai de opdracht nog een keer." >&2; return 1; }
      done
    fi
  fi
  echo "  Tailscale staat aan."
  # Heb je zelf ufw aan staan, dan een regel erbij: verkeer van je eigen computers mag binnen. Verder niets.
  if command -v ufw >/dev/null 2>&1 && grep -q 'Status: active' <<<"$(ufw status)"; then
    ufw allow in on tailscale0 comment 'mainframe: alles via Tailscale' >/dev/null
    echo "  In je firewall mag verkeer via Tailscale nu binnen. De rest is niet veranderd."
  fi
  orca_dienst "$(tailscale ip -4 | head -1)"
  # Zegt Tailscale nee, dan staat HTTPS nog uit in het account. Tailscale geeft zelf de link om het aan te zetten.
  local serve tot=0
  while ! serve=$(timeout 20 tailscale serve --bg 8081 2>&1); do
    if [ $tot = 0 ]; then
      link=$(grep -oE 'https://login\.tailscale\.com/[^[:space:]]+' <<<"$serve" | head -1)
      printf '\n  Zet HTTPS een keer aan in Tailscale, dan kunnen je computers je Mainframe openen:\n\n  %s\n\n' "${link:-https://login.tailscale.com/admin/dns}"
    fi
    sleep 10; tot=$((tot + 10)); [ $tot -lt 1800 ] || { echo "  HTTPS staat nog uit. Draai de opdracht straks nog een keer." >&2; return 1; }
  done
  local uid; uid=$(id -u "$GEBRUIKER")
  als_mf() { (cd "$THUIS" && als_lid env XDG_RUNTIME_DIR="/run/user/$uid" "$EIGEN" "$@"); }
  jq -n --arg code "$code" --arg email "$email" '{code: $code, email: $email} | with_entries(select(.value != ""))' | als_mf lid >/dev/null \
    || { echo "  Je Mainframe klaarzetten startte niet. Draai de opdracht nog een keer." >&2; return 1; }
  # Meelezen met de voortgang: elke nieuwe regel een keer, en vragen wat er gevraagd moet worden.
  local vorige="" stand sleutel
  sleep 3
  while :; do
    stand=$(opdracht_stand | jq -c '[.regels[] | select(.fase == "lid")] | last // {}')
    sleutel=$(jq -r '[.t, .stap, .stand] | join("|")' <<<"$stand")
    if [ "$sleutel" != "$vorige" ]; then
      vorige=$sleutel
      printf '  %s\n' "$(jq -r '.tekst // empty' <<<"$stand")"
      case "$(jq -r '[.stap, .stand] | join(" ")' <<<"$stand")" in
        "github wacht") printf '\n  Open: %s\n  Code: %s\n\n' "$(jq -r .link <<<"$stand")" "$(jq -r .code <<<"$stand")" ;;
        "claude wacht")
          printf '\n  %s\n\n' "$(jq -r .link <<<"$stand")"
          read -r -p "  Plak hier de code van Claude: " antwoord </dev/tty && printf '%s\n' "$antwoord" | als_mf claude-code >/dev/null ;;
        "codex wacht")
          printf '\n  Open: %s\n  Code: %s\n\n' "$(jq -r .link <<<"$stand")" "$(jq -r .code <<<"$stand")"
          read -r -p "  Klaar? Druk op Enter. Codex later doen? Typ later. " antwoord </dev/tty
          [ "$antwoord" = later ] && als_mf codex-overslaan >/dev/null ;;
        "lid klaar") break ;;
        "lid fout") printf '\n  Draai de opdracht nog een keer; wat al klaar is blijft staan.\n'; return 1 ;;
      esac
    fi
    sleep 2
  done
  # Vergrendelde sleutels uit de back-up gaan hier pas open met de hoofdsleutel. Hij blijft onzichtbaar bij het typen.
  if [ "$(opdracht_stand | jq -r '.stappen.sleutels.stand // empty')" = hoofdsleutel ]; then
    printf '\n  Je sleutels staan vergrendeld. Je hoofdsleutel vind je op je andere computer in Mainframe:\n  Instellingen, Sleutels, Toon mijn hoofdsleutel.\n\n'
    while :; do
      read -r -s -p "  Plak je hoofdsleutel en druk op Enter (of alleen Enter voor later): " antwoord </dev/tty || break
      printf '\n'
      [ -n "$antwoord" ] || { echo "  Later kan ook: draai deze opdracht dan nog een keer."; break; }
      antwoord=$(printf '%s\n' "$antwoord" | als_mf hoofdsleutel | jq -r 'if .ok then "ja" else (.reden // "nee") end' 2>/dev/null)
      if [ "$antwoord" = ja ]; then
        echo "  Je server kan nu bij je sleutels."
        break
      fi
      if [ "$antwoord" = hostinger ]; then
        printf '  Je Hostinger-code staat tussen je sleutels, en die mag nooit op een server. Er is niets geopend.\n  Verwijder de code bij Hostinger, haal hem uit je sleutels op je andere computer en draai deze opdracht opnieuw.\n'
        break
      fi
      echo "  Deze hoofdsleutel past niet. Er is niets veranderd."
    done
    antwoord=""
  fi
  printf '\n  Klaar. Je server heet %s.\n  Ga terug naar de installer op je computer en klik op Zoek opnieuw.\n\n' \
    "$(tailscale status --json | jq -r '.Self.DNSName' | cut -d. -f1)"
}

case "${1:-}" in
  "") hoofd_root; exit $? ;;
  stand) opdracht_stand ;;
  tailscale-login) shift; opdracht_tailscale_login "$@" ;;
  dicht) opdracht_dicht ;;
  eigen) opdracht_eigen; exit $? ;;
  lid) opdracht_lid ;;
  claude-code) opdracht_invoer claude-code ;;
  codex-overslaan) opdracht_invoer codex-overslaan </dev/null ;;
  hoofdsleutel) opdracht_hoofdsleutel ;;
  orca-koppelcode) opdracht_orca_koppelcode ;;
  app-koppellink) opdracht_app_koppellink ;;
  netwerk) opdracht_netwerk ;;
  *) echo "Onbekende opdracht." >&2; exit 2 ;;
esac
exit $?

# =========================================================================================================
# Het lid-deel (Python, alleen standaardbibliotheek). Draait als mainframe, als eigen dienst.
# =========================================================================================================
: <<'LID_PYTHON'
#@@LID-BEGIN@@
import json, os, re, subprocess, sys, time, hashlib, shutil, urllib.request, zipfile
from pathlib import Path

THUIS = Path.home()
STAAT = THUIS / ".local/state/mainframe-server"
CONF = THUIS / ".config/mainframe-server"
VOORTGANG = STAAT / "voortgang.jsonl"
LOG = STAAT / "lid.log"
MAP = THUIS / "Mainframe"
KANARIE = os.environ.get("MF_KANARIE", "")
PATRONEN = [
    (r"tskey-[A-Za-z0-9_-]+", "tskey-****"), (r"sk-ant-[A-Za-z0-9_-]+", "sk-ant-****"),
    (r"sk-(proj-)?[A-Za-z0-9_-]{20,}", "sk-****"), (r"(gh[pousr]_|github_pat_)[A-Za-z0-9_]{10,}", r"\1****"),
    (r"AIza[0-9A-Za-z_-]{20,}", "AIza****"), (r"AQ\.[0-9A-Za-z_.-]{20,}", "AQ.****"),
    (r"MF-[A-Z0-9]{4}-[A-Z0-9]{4}", "MF-****"), (r"orca://pair\S*", "orca://pair?****"),
    (r"(login\.tailscale\.com/a/)[A-Za-z0-9]+", r"\1****"), (r"https://\S*oauth/authorize\S*", "https://****"),
    (r"([Bb]earer )[A-Za-z0-9._~+/=-]+", r"\1****"), (r"[0-9a-fA-F]{64}", "****"),
]


def schoon(t: str) -> str:
    t = str(t)
    for p, v in PATRONEN:
        t = re.sub(p, v, t)
    return t.replace(KANARIE, "****") if KANARIE else t


def log(regel: str) -> None:
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%dT%H:%M:%SZ ", time.gmtime()) + schoon(regel) + "\n")


def meld(stap: str, stand: str, tekst: str, **extra) -> None:
    """Een regel voor de app. Link en code staan alleen hier (0600), nooit in het logboek."""
    d = {"t": int(time.time()), "fase": "lid", "stap": stap, "stand": stand, "tekst": schoon(tekst)}
    d.update({k: str(v) for k, v in extra.items()})
    # 0600: hier staan de inloglinks en de goedkeurcode (gemeten 10 dec 2026: zonder dit 0664).
    fd = os.open(VOORTGANG, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    os.fchmod(fd, 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as f:
        f.write(json.dumps(d, ensure_ascii=False) + "\n")
    log(f"[{stap}] {stand}: {tekst}")


def gedaan(stap: str) -> bool:
    return (STAAT / f"{stap}.klaar").exists()


def zet_gedaan(stap: str) -> None:
    (STAAT / f"{stap}.klaar").write_text(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))


def lees_invoer() -> dict:
    try:
        return json.loads((CONF / "invoer.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def wacht_op_bestand(naam: str, seconden: int):
    pad = CONF / naam
    einde = time.time() + seconden
    while time.time() < einde:
        if pad.exists():
            try:
                w = pad.read_text(encoding="utf-8").strip()
            finally:
                pad.unlink(missing_ok=True)
            return w
        time.sleep(2)
    return None


def haal(url: str, timeout: int = 120) -> bytes:
    """Met curl, net als installeer.sh: slimwerken.ai weigert Pythons eigen downloader (403, gemeten 10 dec 2026)."""
    r = subprocess.run(["curl", "-fsSL", "--retry", "2", "--max-time", str(timeout), url], capture_output=True, timeout=timeout + 30)
    if r.returncode != 0:
        raise OSError(f"downloaden lukte niet ({r.returncode})")
    return r.stdout


def installer() -> Path:
    """De Mainframe-installer, net als installeer.sh: de zip die Slim Werken vastzette, met controlesom."""
    zipnaam = som = bronnen = None
    for bron in os.environ.get("MF_INSTALLER_BRON", "https://slimwerken.ai/installeer/installeer.sh").split():
        try:
            sh = haal(bron, 60).decode("utf-8", "replace")
        except (OSError, subprocess.SubprocessError):
            log(f"{bron} antwoordt niet.")
            continue
        zipnaam = re.search(r'^WIZARD_ZIP="([^"]+)"', sh, re.M)
        som = re.search(r'^WIZARD_SHA256="([0-9a-f]{64})"', sh, re.M)
        bronnen = re.search(r'BRONNEN="\$\{MF_BRONNEN:-([^}]+)\}"', sh)
        if zipnaam and som and bronnen:
            break
        log(f"{bron} gaf iets anders terug: {sh[:120]!r}")
    if not (zipnaam and som and bronnen):
        raise RuntimeError("de installer van Slim Werken is niet te lezen")
    wmap = THUIS / ".mainframe-installer"
    klaar = wmap / "wizard" / ".som"
    if klaar.exists() and klaar.read_text().strip() == som.group(1):
        return wmap / "wizard"
    wmap.mkdir(parents=True, exist_ok=True)
    for basis in bronnen.group(1).split():
        try:
            data = haal(f"{basis}/{zipnaam.group(1)}", 300)
        except (OSError, subprocess.SubprocessError):
            continue
        if hashlib.sha256(data).hexdigest() != som.group(1):
            log(f"Installer van {basis} klopt niet met de controlesom; niet gebruikt.")
            continue
        tijdelijk = wmap / "wizard.nieuw"
        shutil.rmtree(tijdelijk, ignore_errors=True)
        (wmap / "wizard-download.zip").write_bytes(data)
        with zipfile.ZipFile(wmap / "wizard-download.zip") as z:
            z.extractall(tijdelijk)
        (wmap / "wizard-download.zip").unlink()
        shutil.rmtree(wmap / "wizard", ignore_errors=True)
        tijdelijk.rename(wmap / "wizard")
        klaar.write_text(som.group(1))
        return wmap / "wizard"
    raise RuntimeError("de installer kon niet worden gedownload")


def backup_op_naam(ophalen, gh: str, repo: str) -> str:
    """De url van precies deze back-up, of leeg als dit account er niet bij kan of er geen Mainframe in staat.
    GitHub volgt zelf een nieuwe naam. Zonder internet is het een fout, niet het verkeerde account."""
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        return ""
    r = subprocess.run([gh, "api", f"repos/{repo}", "--jq", ".full_name"], capture_output=True, text=True, timeout=30,
                       env=ophalen.gh_omgeving())
    if r.returncode != 0:
        if "HTTP 404" in r.stderr or "HTTP 403" in r.stderr or "HTTP 401" in r.stderr:
            return ""
        raise RuntimeError("GitHub is nu niet te bereiken; probeer het zo opnieuw")
    naam = r.stdout.strip()
    return f"https://github.com/{naam}" if naam and ophalen.is_mainframe_repo(gh, naam) else ""


def github(ophalen, stappen) -> str:
    """Inloggen bij GitHub met een code (zelfde route als de installer) en de back-up kiezen. Geeft de url."""
    proef = os.environ.get("MF_PROEF_REPO", "")
    if proef:
        return proef
    gh = ophalen.vind_gh() or ophalen.installeer_gh(log)
    gewenst = str(lees_invoer().get("repo") or "")

    def inloggen(tekst: str) -> bool:
        for _ in range(3):
            inlog = ophalen.Inloggen(gh)
            try:
                code = inlog.wacht_op_code()
                if not code:
                    continue
                meld("github", "wacht", tekst, code=code, link=ophalen.DEVICE_URL)
                einde = time.time() + 1800
                while time.time() < einde and not inlog.klaar():
                    time.sleep(2)
                if inlog.klaar() and inlog.proces.returncode == 0 and ophalen.ingelogd_als(gh):
                    return True
            finally:
                inlog.stop()
        return False

    if not ophalen.ingelogd_als(gh) and not inloggen("Log in bij GitHub met deze code."):
        raise RuntimeError("inloggen bij GitHub lukte niet")
    if gewenst:
        # Rechtstreeks vragen: zo telt ook een back-up met een nieuwe naam of van een organisatie. Kan dit account er niet
        # bij, dan een nieuwe inlogkaart. Zonder die kaart bleef het verkeerde account staan en hielp opnieuw proberen niet.
        # Nooit stil een ander Mainframe op je server zetten (Bart, 25 december 2026).
        for poging in range(3):
            url = backup_op_naam(ophalen, gh, gewenst)
            if url:
                ophalen.zet_git_op_gh(gh)
                return url
            if poging == 2 or not inloggen(f"Dit GitHub-account kan niet bij je back-up {gewenst}. Log in met het account "
                                           "waar je back-up staat."):
                break
        raise RuntimeError(f"de back-up {gewenst} van je eigen computer staat niet in dit GitHub-account; "
                           "log in met het account waar je back-up staat")
    ophalen.zet_git_op_gh(gh)
    gevonden = ophalen.zoek_backups(gh, log)
    if not gevonden:
        raise RuntimeError("geen back-up van je Mainframe op GitHub gevonden; zet de back-up aan op je eigen computer")
    if len(gevonden) > 1:
        log(f"Meer dan een back-up; ik neem {gevonden[0]['repo']} (mijn-mainframe gaat voor).")
    return gevonden[0]["url"]


def claude_inloggen() -> None:
    claude = str(THUIS / ".local/bin/claude")
    if subprocess.run([claude, "auth", "status"], capture_output=True, timeout=30).returncode == 0:
        meld("claude", "klaar", "Claude is al ingelogd.")
        return
    # Een verkeerde of verlopen code: nieuwe link, nog een keer (gemeten 10 dec 2026: anders stopte alles).
    for poging in range(1, 4):
        p = subprocess.Popen([claude, "auth", "login", "--claudeai"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True)
        link = ""
        einde = time.time() + 60
        while time.time() < einde and not link and p.poll() is None:
            regel = p.stdout.readline()
            m = re.search(r"https://\S+oauth/authorize\S+", regel or "")
            if m:
                link = m.group(0)
        if not link:
            p.kill()
            raise RuntimeError("Claude gaf geen inloglink")
        tekst = "Log in bij Claude met de link en plak daarna de code in de app."
        if poging > 1:
            tekst = "Die code werkte niet. Open de nieuwe link en plak de nieuwe code."
        meld("claude", "wacht", tekst, link=link)
        code = wacht_op_bestand("claude-code", 1800)
        if not code:
            p.kill()
            raise RuntimeError("geen code van de Claude-inlogpagina ontvangen")
        p.stdin.write(code + "\n")
        p.stdin.flush()
        try:
            p.wait(timeout=120)
        except subprocess.TimeoutExpired:
            p.kill()
        if subprocess.run([claude, "auth", "status"], capture_output=True, timeout=30).returncode == 0:
            meld("claude", "klaar", "Claude is ingelogd.")
            return
    raise RuntimeError("Claude zegt drie keer dat je niet bent ingelogd. Start opnieuw vanuit de app.")


def zonder_welkom(stappen) -> None:
    """Op je eigen computer slaat de installer de eerste-keer-vragen van Claude over; hier loggen we zelf in. Zonder dit
    staat de eerste sessie die je vanuit Orca op de server start stil op "kies een thema" (gemeten 25 dec 2026)."""
    try:
        stappen._onboarding_klaar()
        stappen.vertrouw_map(MAP)
    except Exception as fout:  # noqa: BLE001 - de server werkt ook zonder, dan zie je de vragen een keer
        log(f"De welkomstvragen van Claude staan nog aan ({type(fout).__name__}).")


def codex_inloggen() -> None:
    codex = str(THUIS / ".local/bin/codex")
    if subprocess.run([codex, "login", "status"], capture_output=True, timeout=30).returncode == 0:
        meld("codex", "klaar", "Codex is al ingelogd.")
        return
    p = subprocess.Popen([codex, "login", "--device-auth"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True)
    tekst, link, code = "", "", ""
    einde = time.time() + 60
    while time.time() < einde and not (link and code) and p.poll() is None:
        tekst += re.sub(r"\x1b\[[0-9;]*m", "", p.stdout.readline() or "")
        link = (re.findall(r"https://auth\.openai\.com/\S+", tekst) or [""])[0]
        code = (re.findall(r"\b[A-Z0-9]{4,5}-[A-Z0-9]{4,5}\b", tekst) or [""])[0]
    if not (link and code):
        p.kill()
        meld("codex", "overgeslagen", "Codex gaf geen inlogcode; inloggen kan later met codex login.")
        return
    meld("codex", "wacht", "Log in bij Codex met deze code (mag ook later).", link=link, code=code)
    einde = time.time() + 1800
    while time.time() < einde and p.poll() is None:
        if wacht_op_bestand("codex-overslaan", 2) is not None:
            p.kill()
            meld("codex", "overgeslagen", "Codex later. Inloggen kan met codex login --device-auth.")
            return
    meld("codex", "klaar" if p.poll() == 0 else "overgeslagen",
         "Codex is ingelogd." if p.poll() == 0 else "Codex later. Inloggen kan met codex login --device-auth.")


def app_antwoordt() -> bool:
    try:
        with urllib.request.urlopen("http://127.0.0.1:8081/", timeout=10) as a:
            return a.status == 200
    except (OSError, ValueError):
        return False


def zet_dienst_op_server() -> None:
    """Op een server geen Orca-motor in de app (de Orca-server draait apart), nooit een browser, en altijd --lokaal: ziet
    hij via Tailscale een ander Mainframe van je, dan verwees de dienst daarheen en draaide er hier niets (gemeten op een
    echte server, 25 dec 2026)."""
    d_in = THUIS / ".config/systemd/user/mainframe-app.service.d"
    d_in.mkdir(parents=True, exist_ok=True)
    script = MAP / "overig/scripts/mainframe_app.py"
    (d_in / "server.conf").write_text("[Service]\nEnvironment=MAINFRAME_ZONDER_ORCA=1\n"
                                     "Environment=MAINFRAME_NIET_OPENEN=1\n"
                                     f'ExecStart=\nExecStart="{sys.executable}" "{script}" start --geen-browser --lokaal\n')
    (THUIS / ".mainframe/app-elders.json").unlink(missing_ok=True)


def app_als_dienst() -> None:
    """De installer startte de app vanuit dit script, en dan stopt hij ook als dit script klaar is (gemeten 23 dec 2026).
    Daarom eerst stoppen en hem dan door zijn eigen dienst laten starten. Klaar is pas klaar als hij antwoordt."""
    subprocess.run([sys.executable, str(MAP / "overig/scripts/mainframe_app.py"), "stop"], cwd=str(MAP), capture_output=True, timeout=120)
    subprocess.run(["systemctl", "--user", "daemon-reload"], timeout=60)
    subprocess.run(["systemctl", "--user", "restart", "mainframe-app.service"], timeout=300)
    einde = time.time() + 120
    while not app_antwoordt():
        if time.time() > einde:
            raise RuntimeError("de app staat erop, maar antwoordt niet")
        time.sleep(2)


def openzetten(wizard: Path) -> None:
    """Een server staat altijd aan: je andere computers mogen zich aanmelden (netwerk-poort.ts) en de app openen. Lukt
    het niet, dan gaat de rest gewoon door; de volgende ronde probeert het weer."""
    try:
        import computer_soort  # uit de installer
        computer_soort.zet_deze("vast")
        r = subprocess.run([sys.executable, str(MAP / "overig/scripts/mainframe_app.py"), "altijd", "aan"], cwd=str(MAP),
                           capture_output=True, text=True, timeout=300, env={**os.environ, "MAINFRAME_ZONDER_ORCA": "1", "MAINFRAME_NIET_OPENEN": "1"})
        log("De app openzetten: " + (r.stdout + r.stderr).strip()[-300:])
    except Exception as fout:  # noqa: BLE001
        log(f"De app openzetten lukte nog niet ({type(fout).__name__}).")


def hoofd() -> int:
    STAAT.mkdir(parents=True, exist_ok=True)
    invoer = lees_invoer()
    # Een nieuwe ronde: een oude fout telt niet meer (de app start opnieuw na "Probeer opnieuw").
    meld("lid", "bezig", "Bezig")
    try:
        meld("installer", "bezig", "De Mainframe-installer ophalen")
        wizard = installer()
        sys.path.insert(0, str(wizard))
        import kern, ophalen, stappen  # noqa: E402  (de installer van Slim Werken, ongewijzigd)
        meld("installer", "klaar", "De Mainframe-installer staat klaar")

        if not gedaan("basis"):
            meld("basis", "bezig", "Git, Python, Bun en uv nalopen")
            stappen.doe_basis({}, log)
            zet_gedaan("basis")
        meld("basis", "klaar", "Basis staat")

        if not (MAP / ".git").exists():
            meld("github", "bezig", "Je back-up op GitHub zoeken")
            url = github(ophalen, stappen)
            meld("ophalen", "bezig", "Je Mainframe ophalen van GitHub")
            ophalen.kloon(url, MAP, log)
            kern.zet_staat(map=str(MAP), map_gekozen=True, ophalen=True, ophalen_url=url)
        meld("github", "klaar", "GitHub is gekoppeld")
        meld("ophalen", "klaar", "Je Mainframe is binnen")

        if not gedaan("mainframe"):
            if not (invoer.get("code") and invoer.get("email")):
                raise RuntimeError("licentiecode of e-mailadres ontbreekt")
            meld("mainframe", "bezig", "Je Mainframe klaarzetten")
            kern.zet_staat(code=invoer["code"], email=invoer["email"], map=str(MAP), map_gekozen=True)
            stappen.doe_mainframe({"code": invoer["code"], "email": invoer["email"], "map": str(MAP),
                                   "opgehaald": True}, log)
            ophalen.meld_aan(MAP, str(kern.lees_staat().get("ophalen_url") or ""), log)
            zet_gedaan("mainframe")
        meld("mainframe", "klaar", "Je Mainframe staat op de server")

        # Een eigen sleutelpaar; de server wacht op een ja op een computer die je al hebt.
        script = MAP / "overig/scripts/mainframe_sleutels.py"
        # Als server: geen eis van schijfversleuteling (een VPS heeft die niet), en sommige sleutels komen hier
        # nooit (de Hostinger-code). Een ouder sleutelscript kent --server niet: dan zoals voorheen.
        d = {}
        for extra in (["--server"], []):
            r = subprocess.run([sys.executable, str(script), "nieuwe-computer", str(MAP), *extra],
                               capture_output=True, text=True, timeout=300)
            try:
                d = json.loads(r.stdout or "{}")
            except ValueError:
                d = {}
            if d.get("ok"):
                break
        if d.get("ok"):
            meld("sleutels", "wacht" if d.get("stand") != "actief" else "klaar",
                 "Zeg ja tegen deze server op een computer die je al hebt.", id=d.get("id", ""), code=d.get("code", ""))
        else:
            # Een eigen sleutel per computer staat nog uit. Dan heeft de server de hoofdsleutel nodig, maar alleen als
            # er vergrendelde sleutels in de back-up zitten, en pas na een ja in de app.
            r = subprocess.run([sys.executable, str(script), "status", str(MAP)], capture_output=True, text=True, timeout=120)
            try:
                st = json.loads(r.stdout[r.stdout.index("{"):r.stdout.rindex("}") + 1])
            except ValueError:
                st = {}
            if st.get("hoofdsleutel") or (st and not st.get("heeft_versleuteld")):
                meld("sleutels", "klaar", "Je sleutels zijn in orde.")
            elif st.get("heeft_versleuteld"):
                meld("sleutels", "hoofdsleutel", "Je sleutels staan vergrendeld. De server heeft je hoofdsleutel nodig.")
            else:
                meld("sleutels", "fout", "Je sleutels op de server lezen lukte niet: " + str(d.get("fout") or "je "
                     "Mainframe-map kent dit nog niet (werk je eigen computer eerst bij)"))

        if not gedaan("app"):
            meld("app", "bezig", "De app installeren en als dienst starten (een paar minuten)")
            stappen.doe_app({"zonder_orca": True, "lokaal": True}, log)
            zet_dienst_op_server()
            app_als_dienst()
            zet_gedaan("app")
        elif not app_antwoordt():
            zet_dienst_op_server()
            app_als_dienst()
        meld("app", "klaar", "De app draait als dienst")
        openzetten(wizard)

        zonder_welkom(stappen)
        if os.environ.get("MF_PROEF_ZONDER_INLOG"):
            meld("claude", "overgeslagen", "Proef: niet ingelogd")
            meld("codex", "overgeslagen", "Proef: niet ingelogd")
        else:
            claude_inloggen()
            codex_inloggen()
        (CONF / "invoer.json").unlink(missing_ok=True)
        meld("lid", "klaar", "Alles staat. Zeg nog ja tegen de server op je eigen computer.")
        return 0
    except Exception as fout:  # noqa: BLE001 - de app moet altijd een regel zien, nooit een traceback met waarden
        uitleg = getattr(fout, "uitleg", "") or str(fout)
        wat_nu = getattr(fout, "wat_nu", "")
        if "hoort niet bij je code" in uitleg:
            # De tekst van de installer gaat over knoppen die hier niet zijn.
            uitleg = uitleg.split(" Kocht je werkgever")[0]
            wat_nu = ("Begin opnieuw en vul het adres in waarmee de code is gekocht. Zoek in je mail op MF-: het adres waar "
                      "die mail binnenkwam is het goede.")
        meld("lid", "fout", f"{uitleg} {wat_nu}".strip())
        return 1


sys.exit(hoofd())
#@@LID-EINDE@@
LID_PYTHON
