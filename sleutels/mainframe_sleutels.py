#!/usr/bin/env python3
"""Je Mainframe-sleutels veilig: versleuteld, de hoofdsleutel apart, en jij kiest of de leesbare versie weg mag.

WAAROM (Bart, 25 oktober en 26 november 2026). Je sleutels zijn de codes waarmee je
Mainframe namens jou bij je mail, agenda en andere programma's mag. Staan die leesbaar
in een bestand in je Mainframe-map, dan gaan ze mee naar een back-up, een cloudmap of
GitHub. Dit script doet op elke computer hetzelfde, op Mac, Windows en Linux:

1. Een hoofdsleutel maken (eerste computer) of plakken (volgende computer). Die staat in
   `~/.config/mainframe/sleutel`, buiten je Mainframe-map.
2. Naast elk sleutelbestand een versleutelde versie zetten (`.env.versleuteld`). Zonder de
   hoofdsleutel is daar niets uit te halen, dus die mag mee in een back-up.
3. Bewijzen dat de versleutelde versie precies dezelfde namen en waarden teruggeeft.

Wat er met de leesbare versie gebeurt, kies jij (Bart, 26 november 2026 avond: "Zorg dat het
niet zomaar env-bestanden weghaalt als er een update wordt gedraaid"). De keuze staat in
`.mainframe/sleutels.json` als `alleen_versleuteld`:

- nog niet gekozen (het veld ontbreekt): alles blijft precies zoals het stond. Een leesbare .env in
  de map blijft staan, een verwijzing naar `~/.config/mainframe/leesbaar` blijft werken, en de
  versleutelde versie wordt bijgewerkt. Geen update, start van de app, wizard of installer haalt iets weg.
- nee (`kies nee`): hetzelfde, en er wordt niet opnieuw gevraagd.
- ja (`kies ja`): de .env van je Mainframe-map zelf staat alleen nog versleuteld. De leesbare versie
  gaat pas weg als de versleutelde precies dezelfde namen en waarden teruggeeft. Een .env in een
  klantmap of eigen project gaat alleen mee als je hem aanvinkt (`--ook`, of later `map-keuze`); hij
  krijgt dan zijn eigen `.env.versleuteld` in zijn eigen map. Zeg je voor zo'n bestand nee
  (`leesbaar_laten`), dan blijft het leesbaar en wordt er niet opnieuw gevraagd. De geheimen uit het
  instelbestand van Mainframe OS (`.mainframe/app/.env.local`) verhuizen naar dezelfde bewaarplek.
  Een sleutel wordt daarna pas ontsleuteld op het moment dat een programma hem nodig heeft.

Wie de hoofdsleutel en het versleutelde bestand allebei heeft, kan alles lezen.
Bij een verschil wordt er nooit iets weggehaald. Een verkeerde hoofdsleutel verandert niets.
De hoofdsleutel komt nooit in een gesprek met de AI: alleen in het venster van de
wizard of in het bestand `~/.config/mainframe/sleutel`.

    python3 mainframe_sleutels.py status [map]       # hoe staat het (JSON, zonder waarden)
    python3 mainframe_sleutels.py keuze [map]        # is er al gekozen, hoeveel codes staan er leesbaar (JSON)
    python3 mainframe_sleutels.py kies ja|nee [map] [--ook klanten/x/.env ...]
                                                     # de keuze vastleggen en uitvoeren (JSON, zonder waarden)
    python3 mainframe_sleutels.py map-keuze <pad> ja|nee [map]
                                                     # een .env in een klantmap of project versleutelen of leesbaar laten
    python3 mainframe_sleutels.py heeft NAAM [map]   # staat NAAM in je sleutels? (ja of nee, nooit de waarde)
    python3 mainframe_sleutels.py draai [map] -- <commando ...>
                                                     # draait het commando met je sleutels in zijn omgeving
    python3 mainframe_sleutels.py overzetten [map]   # voert de keuze ja nog eens uit; doet niets zonder die keuze (JSON)
    python3 mainframe_sleutels.py wizard [map]       # de wizard in je browser
    python3 mainframe_sleutels.py bijwerken [map]    # stil, voor de sessiestart: de versleutelde versie bijwerken
    python3 mainframe_sleutels.py bijwerken [map] --deze-computer-wint
                                                     # na een botsing: de .env van deze computer wint
    python3 mainframe_sleutels.py aan [map]          # automatisch vergrendelen aan: versleutelde versie blijft bij (JSON)
    python3 mainframe_sleutels.py uit [map]          # uit: alles weer leesbaar in de map, en de keuze wordt nee (JSON)
    python3 mainframe_sleutels.py terug [map]        # de leesbare versie een keer terug in de map
    python3 mainframe_sleutels.py invullen NAAM [map] [--dienst "Plug & Pay"]
                                                     # opent het invulvenster in Mainframe OS en wacht tot hij er staat
    python3 mainframe_sleutels.py maak [map]         # eerste computer: maak de hoofdsleutel (JSON, zonder waarde)
    python3 mainframe_sleutels.py toon [map] --ja    # de hoofdsleutel, voor het herstelblad in Mainframe OS (JSON)
    python3 mainframe_sleutels.py bewaard [map]      # "ik heb hem bewaard", daarna versleutelen (JSON)
    python3 mainframe_sleutels.py plak [map]         # nieuwe computer: hoofdsleutel via stdin, daarna versleutelen (JSON)

Alleen voor Mainframe OS (de blokkade sleutels-niet-tonen weigert ze in een gesprek met de AI):

    python3 mainframe_sleutels.py lees-json [map]    # alle namen en waarden als JSON op stdout
    python3 mainframe_sleutels.py zet-json [map]     # stdin: {"zet": {...}, "weg": [...]}; antwoord {"ok": true} of {"fout": "..."}

lees, zet en draai werken in elke stand: is er een leesbare .env, dan is die de bron; anders de versleutelde.
draai: het bestand is de bron, een naam die al in je omgeving stond wint niet. Wil je een sleutel
in het commando zelf gebruiken, zet hem dan tussen enkele aanhalingstekens, dan vult draai hem in:
    python3 mainframe_sleutels.py draai -- curl -H 'Authorization: Bearer $NAAM' https://...
In een eigen Python-script: `import mainframe_env` (staat naast dit script).

Een koppeling die een sleutel op deze computer zet, kan pas als er een hoofdsleutel is (Bart, 25 nov 2026):
`invullen` stopt zonder hoofdsleutel met exitcode 5 en GEEN_HOOFDSLEUTEL=ja.

Zelfde opzet als overig/scripts/sleutels.py in Barts eigen Mainframe; dit is de
versie voor leden (alleen de standaardbibliotheek, Python 3.9+).
"""
from __future__ import annotations

import contextlib
import hashlib
import hmac
import io
import json
import os
import platform
import re
import secrets
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

THUIS = Path.home()
CONFIG = THUIS / ".config" / "mainframe"
SLEUTELBESTAND = CONFIG / "sleutel"
LEESBAAR = CONFIG / "leesbaar"
BIN = CONFIG / "bin"
STAAT = CONFIG / "sleutels-staat.json"
VORIGE = CONFIG / "vorige"          # kopie van een leesbare .env voor die is aangevuld
ACHTERVOEGSEL = ".versleuteld"

# De schakelaar "ENV-sleutels automatisch vergrendelen" (Bart, 21 nov 2026). Staat in de Mainframe-map,
# zodat de app, de hook en dit script hetzelfde lezen. Geen bestand = aan.
INSTELLING = Path(".mainframe") / "sleutels.json"
NAAM_PATROON = re.compile(r"^[A-Z][A-Z0-9_]{1,63}$")


def _lees_instelling(map_: Path) -> dict:
    try:
        d = json.loads((Path(map_) / INSTELLING).read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _zet_instelling(map_: Path, **velden) -> None:
    """Lezen, aanpassen, schrijven: wat er al stond (de keuze, de lijst `ook`) blijft staan."""
    pad = Path(map_) / INSTELLING
    d = _lees_instelling(map_)
    d.update(velden)
    d["gewijzigd"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    pad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pad.with_name(pad.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(d) + "\n", encoding="utf-8")
    os.replace(tmp, pad)


def vergrendelen_aan(map_: Path) -> bool:
    return _lees_instelling(map_).get("vergrendelen") is not False


def zet_vergrendelen(map_: Path, aan: bool) -> None:
    _zet_instelling(map_, vergrendelen=bool(aan))


def keuze_alleen_versleuteld(map_: Path):
    """De keuze van het lid (Bart, 26 nov 2026 avond): True = alleen versleuteld, False = ik hou een leesbare
    .env, None = nog niet gevraagd. Zonder True haalt niets in dit script een leesbare versie weg."""
    w = _lees_instelling(map_).get("alleen_versleuteld")
    return w if isinstance(w, bool) else None


def mainframe_wortel(map_: Path) -> Path:
    """De Mainframe-map waar deze map in ligt: de eerste map omhoog met .mainframe/sleutels.json. Daar staat
    de keuze van het lid, ook voor een klantmap of project eronder. Zonder dat bestand: de map zelf."""
    d = Path(os.path.abspath(map_))
    for kandidaat in [d, *d.parents][:10]:
        if (kandidaat / INSTELLING).is_file():
            return kandidaat
    return d


def _lijst_uit_instelling(map_: Path, veld: str) -> list[str]:
    w = _lees_instelling(map_).get(veld)
    return [str(x) for x in w if isinstance(x, str)] if isinstance(w, list) else []


def ook_paden(map_: Path) -> list[str]:
    """De andere .env-bestanden (in een klantmap of eigen project) die het lid zelf heeft aangevinkt."""
    w = _lees_instelling(map_).get("ook")
    return [str(x) for x in w if isinstance(x, str)] if isinstance(w, list) else []


# dotenvx, vaste versie met de controlegetallen van GitHub (release v2.33.0, 5 okt 2026).
DOTENVX_VERSIE = "2.33.0"
DOTENVX_PAKKET = {
    ("darwin", "arm64"): ("darwin-arm64.tar.gz", "83d60e39014f223fcabbf53f673b1747ed9cebabf69c0723aef3e565352f62bc"),
    ("darwin", "x86_64"): ("darwin-x86_64.tar.gz", "2f7851b91af587f3dda98d30f23dd49bb2d94b5b18788884b023443d72fb5744"),
    ("linux", "x86_64"): ("linux-x86_64.tar.gz", "3844f3e52459df1e16fb92c51b776425d0e8411b0f75149b6aa2593876db1bc3"),
    ("linux", "arm64"): ("linux-arm64.tar.gz", "e75dea840fe409fbd16c9958bfb9927cfb6176ed72bea98c2308fc018c384455"),
    ("windows", "x86_64"): ("windows-x86_64.zip", "e32ffd47b0ad41a9c67a2f380a83a089ade76abb4c1f6374f2b21c9fde8824e4"),
}
DOTENVX_VLAGGEN = ["--no-native", "--no-armor", "--no-1password", "--no-bitwarden"]
# Downloaden gaat zoals de installer het doet (wizard/kern.py download): eerst curl, met de certificaten
# van de computer zelf, daarna pas urllib. Bij Hilbert (Windows, radar 12 nov 2026) slaagde elke andere
# download van de installatie via curl, en viel alleen deze ene, kale urllib-download om (PermissionError).
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
CREATE_NO_WINDOW = 0x08000000  # Windows: geen zwart venster bij curl


def _geen_venster() -> dict:
    """Extra argument voor subprocess op Windows: geen eigen consolevenster voor een programma waarvan we de
    uitvoer zelf lezen. Elders leeg. Kijkt naar het echte platform, niet naar is_windows(): tests doen op de Mac
    alsof het Windows is, en subprocess weigert creationflags buiten Windows."""
    return {"creationflags": CREATE_NO_WINDOW} if sys.platform == "win32" else {}

OVERSLAAN_MAPPEN = {".git", "node_modules", ".venv", "venv", "__pycache__", ".next", "dist", "build",
                    ".cache", ".turbo", "site-packages", ".mainframe-installer"}
NIET_MEE = (ACHTERVOEGSEL, ".example", ".sample", ".template", ".tmp", "-tmp", ".nieuw", ".keys")
REGEL = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$")
SLEUTELVORM = re.compile(r"^[0-9a-f]{64}$")


class SleutelFout(Exception):
    """Iets ging niet zoals verwacht; er is dan niets veranderd aan je bestanden.
    `namen`: de sleutelnamen waar het om gaat (nooit een waarde)."""

    def __init__(self, tekst: str = "", namen=None):
        super().__init__(tekst)
        self.namen = list(namen or [])


def is_windows() -> bool:
    return sys.platform.startswith("win")


# ---------- dotenvx ----------

def _systeem() -> tuple[str, str]:
    s = "windows" if is_windows() else ("darwin" if sys.platform == "darwin" else "linux")
    m = platform.machine().lower()
    m = "arm64" if m in ("arm64", "aarch64") else "x86_64" if m in ("x86_64", "amd64") else m
    return s, m


def _pakketsleutel() -> tuple[str, str]:
    """Welk dotenvx-pakket bij deze computer hoort.

    Windows op een ARM-processor (Copilot+ laptops, Surface met ARM-chip) meldt arm64, maar
    dotenvx heeft geen ARM-build voor Windows (release v2.38.2, nagekeken 5 nov 2026). Windows 11
    draait x64-programma's via emulatie, dus daar hoort het x86_64-pakket (melding John Andrew,
    radar 5 nov 2026: de wizard stopte met 'dotenvx is er niet voor deze computer (windows arm64)')."""
    sleutel = _systeem()
    if sleutel == ("windows", "arm64"):
        sleutel = ("windows", "x86_64")
    if sleutel not in DOTENVX_PAKKET:
        raise SleutelFout(f"dotenvx is er niet voor deze computer ({sleutel[0]} {sleutel[1]})")
    return sleutel


def _haal_op(url: str) -> bytes:
    """Een bestand van internet halen: eerst curl (zit op Mac, Linux en Windows 10+ standaard en
    gebruikt de certificaten van de computer), daarna urllib met een browser-User-Agent.
    Mislukken allebei, dan noemt de fout beide redenen, zodat je ziet wat er op die computer misgaat."""
    redenen: list[str] = []
    curl = shutil.which("curl")
    if curl:
        vlaggen = {"creationflags": CREATE_NO_WINDOW} if is_windows() else {}
        with tempfile.TemporaryDirectory() as td:
            doel = Path(td) / "download"
            try:
                r = subprocess.run([curl, "-fL", "--retry", "3", "--connect-timeout", "30", "--silent",
                                    "--show-error", "-A", USER_AGENT, "-o", str(doel), url],
                                   capture_output=True, text=True, timeout=600, **vlaggen)
                if r.returncode == 0 and doel.exists() and doel.stat().st_size > 0:
                    return doel.read_bytes()
                redenen.append(f"curl {r.returncode}: {r.stderr.strip()[:120]}".rstrip(": "))
            except (OSError, subprocess.SubprocessError) as fout:
                redenen.append(f"curl {type(fout).__name__}")
    else:
        redenen.append("geen curl")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    except Exception as fout:
        redenen.append(f"urllib {type(fout).__name__}")
    raise SleutelFout(f"dotenvx downloaden lukte niet ({'; '.join(redenen)}); probeer het zo opnieuw") from None


def dotenvx() -> str:
    """Het pad naar dotenvx; zet de vaste versie neer als hij er nog niet is."""
    naam = "dotenvx.exe" if is_windows() else "dotenvx"
    eigen = BIN / naam
    if eigen.exists():
        return str(eigen)
    gevonden = shutil.which("dotenvx")
    if gevonden:
        return gevonden
    bestand, controle = DOTENVX_PAKKET[_pakketsleutel()]
    url = f"https://github.com/dotenvx/dotenvx/releases/download/v{DOTENVX_VERSIE}/dotenvx-{DOTENVX_VERSIE}-{bestand}"
    data = _haal_op(url)
    if hashlib.sha256(data).hexdigest() != controle:
        raise SleutelFout("de download van dotenvx klopt niet met het controlegetal; niets geinstalleerd")
    BIN.mkdir(parents=True, exist_ok=True)
    if bestand.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            lid = next(n for n in z.namelist() if n.rsplit("/", 1)[-1] == naam)
            eigen.write_bytes(z.read(lid))
    else:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as t:
            lid = next(m for m in t.getmembers() if m.isfile() and m.name.rsplit("/", 1)[-1] == naam)
            eigen.write_bytes(t.extractfile(lid).read())
    if not is_windows():
        os.chmod(eigen, 0o755)
    return str(eigen)


_OMGEVING_NODIG = {"PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "TEMP", "TMP", "TMPDIR",
                   "APPDATA", "LOCALAPPDATA", "PROGRAMDATA", "COMSPEC", "PATHEXT", "LANG", "LC_ALL"}


def _dotenvx(args: list[str], prive: str | None = None, vlaggen: bool = True) -> str:
    # Alleen wat dotenvx nodig heeft om te draaien. Staat een sleutelnaam ook als omgevingsvariabele op de
    # computer (bijvoorbeeld GEMINI_API_KEY in de terminal), dan geeft dotenvx die waarde terug in plaats van
    # die uit het bestand. Dan wees de controle elke sleutel af, en zou het terugzetten op een tweede computer
    # stil de verkeerde waarde in de .env zetten (gevonden 11 nov 2026 met de test van de installerstap).
    omg = {k: v for k, v in os.environ.items() if k.upper() in _OMGEVING_NODIG}
    if prive:
        omg["DOTENV_PRIVATE_KEY"] = prive
    try:
        # Op Windows zonder eigen venster: start de app (pythonw, geen console) dit script, dan opende
        # elke gelezen sleutel anders een zwart Terminal-venster (vier meldingen, 7 tot 10 dec 2026).
        r = subprocess.run([dotenvx(), *args, *(DOTENVX_VLAGGEN if vlaggen else [])],
                           capture_output=True, text=True, timeout=120, env=omg, **_geen_venster())
    except (OSError, subprocess.SubprocessError) as fout:
        raise SleutelFout(f"dotenvx start niet: {type(fout).__name__}") from None
    if r.returncode != 0:
        # dotenvx noemt in een fout alleen namen, nooit waarden.
        raise SleutelFout(f"dotenvx {args[0]} lukte niet: {r.stderr.strip()[:200]}")
    return r.stdout


# ---------- hoofdsleutel ----------

def _schrijf_veilig(doel: Path, inhoud: bytes) -> None:
    doel.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=doel.parent, prefix=f".{doel.name}.", suffix=".tmp")
    try:
        if not is_windows():
            os.chmod(tmp, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(inhoud)
        os.replace(tmp, doel)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _alleen_ik(p: Path) -> None:
    if not is_windows():
        try:
            os.chmod(p, 0o700 if p.is_dir() else 0o600)
        except OSError:
            pass


def hoofdsleutel() -> str | None:
    try:
        for regel in SLEUTELBESTAND.read_text(encoding="utf-8").splitlines():
            regel = regel.strip()
            if regel and not regel.startswith("#"):
                return regel.split("=", 1)[-1].strip().strip('"')
    except OSError:
        return None
    return None


def _lees_staat() -> dict:
    try:
        return json.loads(STAAT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _zet_staat(**velden) -> None:
    s = _lees_staat()
    s.update(velden)
    _schrijf_veilig(STAAT, json.dumps(s, indent=1).encode())


def maak_hoofdsleutel() -> str:
    """Eerste computer: een nieuwe hoofdsleutel. Bestaat er al een, dan blijft die (nooit overschrijven)."""
    bestaand = hoofdsleutel()
    if bestaand:
        return bestaand
    prive = secrets.token_hex(32)
    _dotenvx(["primitives", "derive", prive], vlaggen=False)   # controleert dat dotenvx hem accepteert
    CONFIG.mkdir(parents=True, exist_ok=True)
    _alleen_ik(CONFIG)
    _schrijf_veilig(SLEUTELBESTAND, (prive + "\n").encode())
    _zet_staat(bewaard=False, gemaakt=time.strftime("%Y-%m-%dT%H:%M:%S"))
    return prive


def bevestig_bewaard() -> None:
    _zet_staat(bewaard=True, bewaard_op=time.strftime("%Y-%m-%dT%H:%M:%S"))


def is_bewaard() -> bool:
    return bool(_lees_staat().get("bewaard"))


def zet_hoofdsleutel(sleutel: str, map_: Path) -> str:
    """Volgende computer: de geplakte hoofdsleutel. Een verkeerde sleutel verandert niets."""
    sleutel = sleutel.strip().strip('"').lower()
    if not SLEUTELVORM.match(sleutel):
        raise SleutelFout("dit lijkt geen hoofdsleutel: die bestaat uit 64 tekens, cijfers en de letters a tot f")
    bestaand = hoofdsleutel()
    if bestaand and bestaand != sleutel:
        raise SleutelFout("op deze computer staat al een andere hoofdsleutel; er is niets veranderd")
    # Staan er al versleutelde bestanden (ook zonder leesbare versie, uit GitHub), dan moet de sleutel ze openen.
    for v in versleutelde(map_):
        try:
            _ontsleutel(v, sleutel)
        except SleutelFout:
            raise SleutelFout("deze hoofdsleutel opent je versleutelde sleutels niet; er is niets veranderd. "
                              "Kijk of je hem helemaal hebt overgenomen (64 tekens).") from None
        break
    CONFIG.mkdir(parents=True, exist_ok=True)
    _alleen_ik(CONFIG)
    _schrijf_veilig(SLEUTELBESTAND, (sleutel + "\n").encode())
    _zet_staat(bewaard=True, geplakt=time.strftime("%Y-%m-%dT%H:%M:%S"))
    return "hoofdsleutel staat erop"


# ---------- bestanden ----------

# Hoe een waarde gelezen wordt (23 nov 2026). Leesregels verschillen per programma: dotenvx maakt van
# $NAAM en ${NAAM} tussen dubbele aanhalingstekens de waarde van een andere sleutel (en voert $(...) uit),
# en laat \\ en \" staan. De Mainframe zelf leest en schrijft de .env anders: Mainframe OS zet een waarde
# tussen dubbele aanhalingstekens met \\, \", \n en \r (envWaarde en leesEnv in sleutel-connection.ts),
# en leest $ altijd letterlijk. Die regel volgen we hier, want de app is wie de meeste sleutels schrijft:
# - tussen dubbele aanhalingstekens: \n wordt een nieuwe regel, \r een regelterugloop, \" een " en \\ een \;
#   elke andere \ blijft staan (ook \t en \$);
# - tussen enkele aanhalingstekens: alles letterlijk;
# - zonder aanhalingstekens: letterlijk, alleen " #" en wat erna komt is commentaar;
# - $ blijft overal een gewone $, er wordt niets ingevuld.
# Voor die tijd las parse() \n tussen dubbele aanhalingstekens als twee tekens, terwijl dotenv en de app er
# een nieuwe regel van maken; een sleutel als "regel1\nregel2" kwam zo op een volgende computer anders terug
# (gemeld door een lid).
_ONTSNAPPING = re.compile(r'\\(["\\nr])')
_ONTSNAPPING_WORDT = {"n": "\n", "r": "\r", '"': '"', "\\": "\\"}
_DUBBEL_OP_EEN_REGEL = re.compile(r'^"((?:[^"\\]|\\.)*)"\s*(?:#.*)?$')
_ENKEL_OP_EEN_REGEL = re.compile(r"^'([^']*)'\s*(?:#.*)?$")


def _lees_alles(tekst: str) -> list[tuple[str, str, str, str, int, int]]:
    """Elke toewijzing op volgorde: (naam, waarde, tekst tussen de aanhalingstekens zoals hij in het bestand
    staat, aanhalingsteken, eerste regel, regel na de laatste). Het aanhalingsteken is leeg bij een waarde
    zonder aanhalingstekens."""
    uit: list[tuple[str, str, str, str, int, int]] = []
    regels = tekst.splitlines()
    i = 0
    while i < len(regels):
        regel = regels[i]
        begin = i
        i += 1
        m = REGEL.match(regel)
        if not m or regel.lstrip().startswith("#"):
            continue
        naam, waarde = m.group(1), m.group(2).strip()
        q = waarde[:1] if waarde[:1] in ("\"", "'") else ""
        if q:
            # Eerst de gewone vorm op een regel, eventueel met commentaar erachter ("abc" # uitleg).
            een = (_DUBBEL_OP_EEN_REGEL if q == "\"" else _ENKEL_OP_EEN_REGEL).match(waarde)
            if een:
                waarde = een.group(1)
            elif len(waarde) >= 2 and waarde.endswith(q):
                waarde = waarde[1:-1]
            else:
                delen, gesloten = [waarde[1:]], False
                while i < len(regels):
                    vervolg = regels[i]
                    i += 1
                    kaal = vervolg.rstrip()
                    slot = kaal.rfind(q)
                    staart = kaal[slot + 1:].lstrip() if slot >= 0 else None
                    if slot >= 0 and (staart == "" or staart.startswith("#")):
                        delen.append(kaal[:slot])
                        gesloten = True
                        break
                    delen.append(vervolg)
                if not gesloten:
                    raise SleutelFout(f"{naam}: de waarde begint met {q} maar het sluitende {q} ontbreekt; "
                                      "er is niets veranderd")
                waarde = "\n".join(delen)
            ruw = waarde
            if q == "\"":
                waarde = _ONTSNAPPING.sub(lambda t: _ONTSNAPPING_WORDT[t.group(1)], ruw)
        else:
            if " #" in waarde:
                waarde = waarde.split(" #", 1)[0].rstrip()
            ruw = waarde
        uit.append((naam, waarde, ruw, q, begin, i))
    return uit


def _lees(tekst: str) -> dict[str, tuple[str, str, str]]:
    """Per naam: (waarde, ruwe tekst, aanhalingsteken). Staat een naam er vaker, dan telt de laatste."""
    return {naam: (waarde, ruw, q) for naam, waarde, ruw, q, _b, _e in _lees_alles(tekst)}


def parse(tekst: str) -> dict[str, str]:
    """Leest een .env volgens de leesregel van de Mainframe (zie hierboven). Een waarde tussen
    aanhalingstekens mag over meerdere regels lopen (een RSA-sleutel van DocuSign bijvoorbeeld);
    die regels horen bij dezelfde naam.

    Tot 4 november 2026 bleef van zo'n waarde alleen de eerste regel over (met het
    aanhalingsteken ervoor) en werd een vervolgregel die op = eindigde een losse naam.
    Gemeld door een lid onder de aankondiging; de controle miste het omdat die met
    dezelfde parser vergeleek."""
    return {naam: waarde for naam, (waarde, _ruw, _q) in _lees(tekst).items()}


def _bewust_anders_dan_dotenvx(tekst: str) -> set[str]:
    """Namen waarvan dotenvx de waarde volgens zijn eigen regel anders leest dan de Mainframe, met opzet:
    \\, \" of \t tussen dubbele aanhalingstekens, of een # in een waarde zonder aanhalingstekens (dotenvx
    knipt daar af, ook zonder spatie ervoor). Daar vergelijkt de controle alleen de naam; de versleutelde
    versie wordt wel altijd tegen de Mainframe-lezing gecontroleerd. Een $ hoort hier niet bij: die
    neutraliseert _waarden_volgens_dotenvx zelf."""
    uit = set()
    for naam, (waarde, ruw, q) in _lees(tekst).items():
        if (q == "\"" and re.search(r'\\[\\"t]', ruw)) or (not q and "#" in waarde):
            uit.add(naam)
    return uit


def _waarden_volgens_dotenvx(p: Path) -> dict[str, str] | None:
    """Naam en waarde in een leesbaar .env-bestand zoals dotenvx ze leest: een tweede lezer naast
    parse(), zodat de controle niet alleen met zichzelf vergelijkt. None als dotenvx het
    bestand niet kan lezen (dan telt alleen de gewone vergelijking).

    dotenvx leest een kopie waarin elke $ een los woord is. Zo vult hij geen andere sleutel in en voert
    hij geen $(...) uit (dat deed hij tot 23 nov 2026 echt, op het bestand van het lid), en geldt ook
    hier de Mainframe-regel: $ is letterlijk."""
    try:
        tekst = _leesbare_inhoud(p).decode("utf-8")
        teken = "MFDOLLAR" + secrets.token_hex(8).upper()
        while teken in tekst:
            teken = "MFDOLLAR" + secrets.token_hex(8).upper()
        with tempfile.TemporaryDirectory(prefix="mainframe-sleutels-") as werk:
            _alleen_ik(Path(werk))
            kopie = Path(werk) / ".env"
            # Als bytes: write_text zou op Windows van elke \r\n een \r\r\n maken, en dotenvx leest een losse
            # \r als nieuwe regel (een meerregelige sleutel kwam dan met dubbele regels terug).
            kopie.write_bytes(tekst.replace("$", teken).encode("utf-8"))
            _alleen_ik(kopie)
            uit = json.loads(_dotenvx(["get", "-f", str(kopie), "-fk", str(Path(werk) / ".env.keys"),
                                       "--format", "json"]))
    except (SleutelFout, ValueError, OSError):
        return None
    if not isinstance(uit, dict):
        return None
    uit.pop("DOTENV_PUBLIC_KEY", None)
    return {n: w.replace(teken, "$") if isinstance(w, str) else w for n, w in uit.items()}


def _namen_volgens_dotenvx(p: Path) -> set[str] | None:
    """Alleen de namen uit _waarden_volgens_dotenvx (None als dotenvx het bestand niet kan lezen)."""
    waarden = _waarden_volgens_dotenvx(p)
    return None if waarden is None else set(waarden)


def _vergelijk_met_dotenvx(p: Path, oud: dict[str, str], tekst: str) -> None:
    """Tweede lezer (4 november 2026, waarden erbij 23 november 2026): dotenvx leest het leesbare bestand
    zelf. Ziet hij andere namen of, buiten de bewuste verschillen, een andere waarde, dan heeft parse()
    iets gemist of verzonnen en is de vergelijking met de versleutelde versie niets waard. De fout noemt
    alleen namen, nooit een waarde."""
    volgens_dotenvx = _waarden_volgens_dotenvx(p)
    if volgens_dotenvx is None:
        return
    if set(volgens_dotenvx) != set(oud):
        verschil = sorted(set(volgens_dotenvx) ^ set(oud))
        raise SleutelFout(f"het leesbare bestand wordt door dotenvx anders gelezen dan door de wizard "
                          f"({', '.join(verschil)}); er is niets weggehaald", verschil)
    bewust = _bewust_anders_dan_dotenvx(tekst)
    anders = sorted(n for n in oud if n not in bewust and volgens_dotenvx.get(n) != oud[n])
    if anders:
        raise SleutelFout(f"dotenvx leest de waarde van {', '.join(anders)} anders dan de wizard; "
                          "er is niets weggehaald of veranderd. Zet die waarde tussen enkele aanhalingstekens "
                          "als hij letterlijk bedoeld is", anders)


def versleuteld_pad(p: Path) -> Path:
    return p.with_name(p.name + ACHTERVOEGSEL)


def leesbare_plek(p: Path) -> Path:
    try:
        rel = Path(os.path.abspath(p)).relative_to(THUIS)
    except ValueError:
        rel = Path("buiten-thuismap") / Path(os.path.abspath(p)).relative_to(Path(os.path.abspath(p)).anchor)
    return LEESBAAR / rel


def _onder_leesbaar(p: Path) -> bool:
    try:
        Path(os.path.abspath(p)).relative_to(LEESBAAR)
        return True
    except ValueError:
        return False


def _linkdoel(p: Path) -> Path:
    doel = Path(os.readlink(p))
    return doel if doel.is_absolute() else (p.parent / doel)


def is_env_naam(naam: str) -> bool:
    return (naam == ".env" or naam.startswith(".env.")) and not naam.endswith(NIET_MEE)


def _is_werkmap_kopie(map_: Path) -> bool:
    """Een git-worktree (een tweede werkmap van dezelfde repo, zoals .claude/worktrees/<agent> of een Orca-
    werkmap in de map): `.git` is daar een bestand dat naar `.../worktrees/...` wijst. De sleutels daarin zijn
    kopieen of verwijzingen; die horen bij de map waar de worktree van is, niet hier (1 dec 2026: bij Bart
    liep bijwerken zo 2,5 minuut over honderden kopieen). Een eigen git-repo in de map telt wel mee."""
    g = map_ / ".git"
    try:
        return g.is_file() and "/worktrees/" in g.read_text(encoding="utf-8", errors="replace").replace("\\", "/")
    except OSError:
        return False


def _door(wortel: str, mappen: list[str]) -> list[str]:
    return [m for m in mappen if m not in OVERSLAAN_MAPPEN and not _is_werkmap_kopie(Path(wortel) / m)]


def kandidaten(map_: Path) -> list[Path]:
    """Elke .env en .env.<iets> in de Mainframe-map, zonder voorbeelden, versleutelde versies, bouwmappen en
    worktrees."""
    uit = []
    for wortel, mappen, bestanden in os.walk(map_):
        mappen[:] = _door(wortel, mappen)
        for naam in bestanden:
            if is_env_naam(naam):
                p = Path(wortel) / naam
                if p.is_symlink() and not _onder_leesbaar(_linkdoel(p)):
                    continue   # een verwijzing naar elders: daar gaan wij niet over
                uit.append(p)
    return sorted(uit)


def versleutelde(map_: Path) -> list[Path]:
    """Elke versleutelde .env in de map, ook als de leesbare versie (nog) ontbreekt."""
    uit = []
    for wortel, mappen, bestanden in os.walk(map_):
        mappen[:] = _door(wortel, mappen)
        uit += [Path(wortel) / n for n in bestanden
                if n.endswith(ACHTERVOEGSEL) and is_env_naam(n[:-len(ACHTERVOEGSEL)])]
    return sorted(uit)


def _leesbare_inhoud(p: Path) -> bytes:
    return p.read_bytes()


# Staat bovenaan elke versleutelde versie die met de leesregel van 23 nov 2026 is gemaakt. Een oudere
# versie (zonder deze regel) kan een waarde met \n of \\ anders bevatten; bijwerken maakt die een keer opnieuw.
VORM_REGEL = "# mainframe-sleutels leesregel 2"


def _regel_voor_dotenvx(naam: str, waarde: str) -> str:
    """Een regel die dotenvx precies als `waarde` leest (nagemeten met dotenvx 2.33.0, encrypt en get).

    Tussen enkele aanhalingstekens leest dotenvx alles letterlijk, ook $, \\, ", # en meerdere regels.
    Dat kan niet bij een ' in de waarde, of bij een regelterugloop (die maakt dotenvx daar tot een
    nieuwe regel). Dan dubbele aanhalingstekens: \\$ voor een $, \\n en \\r voor een nieuwe regel en een
    regelterugloop. Daar zijn drie dingen niet te schrijven: $( (dotenvx voert dat ook met \\$ uit), een
    \\n, \\r of \\t die als tekst bedoeld is, en een " met daarna een # (dotenvx ziet daar het einde van de
    waarde en commentaar). Die waarden weigeren we met alleen de naam erbij."""
    if "'" not in waarde and "\r" not in waarde:
        return f"{naam}='{waarde}'"
    if "$(" in waarde or re.search(r"\\[nrt]", waarde) or re.search(r'"\s*#', waarde):
        raise SleutelFout(f"{naam}: deze waarde is niet letterlijk op te slaan (een ' samen met $(, met "
                          "\\n, \\r of \\t als tekst, of met \" en daarna #); er is niets veranderd", [naam])
    return f'{naam}="' + waarde.replace("$", "\\$").replace("\n", "\\n").replace("\r", "\\r") + '"'


def versleutel(p: Path, prive: str) -> Path:
    """Zet `<p>.versleuteld` neer uit de leesbare versie (via de verwijzing als die er is).

    Pas als dotenvx de nieuwe versie precies zo terugleest als de wizard de leesbare versie leest, komt
    hij op zijn plek; anders blijft de vorige versleutelde versie staan en verandert er niets."""
    tekst = _leesbare_inhoud(p).decode("utf-8")
    waarden = parse(tekst)
    waarden.pop("DOTENV_PUBLIC_KEY", None)
    _vergelijk_met_dotenvx(p, waarden, tekst)
    doel = versleuteld_pad(p)
    _schrijf_versleuteld(doel, waarden, prive)
    return doel


def _schrijf_versleuteld(doel: Path, waarden: dict[str, str], prive: str) -> None:
    """De kern: van namen en waarden in het geheugen naar een versleuteld bestand op `doel`.

    Het leesbare tussenbestand staat alleen in een eigen tijdelijke map (alleen voor jou leesbaar) en is
    weg voor deze functie terugkeert. De nieuwe versie komt pas op zijn plek als dotenvx hem precies zo
    terugleest; anders blijft de vorige staan en noemt de fout alleen de namen."""
    waarden = {n: w for n, w in waarden.items() if n != "DOTENV_PUBLIC_KEY"}
    publiek = _dotenvx(["primitives", "derive", prive], vlaggen=False).strip().strip('"')
    regels = [VORM_REGEL, f'DOTENV_PUBLIC_KEY="{publiek}"']
    regels += [_regel_voor_dotenvx(naam, waarde) for naam, waarde in waarden.items()]
    with tempfile.TemporaryDirectory(prefix="mainframe-sleutels-") as werk:
        _alleen_ik(Path(werk))
        tmp = Path(werk) / ".env"
        tmp.write_text("\n".join(regels) + "\n", encoding="utf-8")
        _alleen_ik(tmp)
        _dotenvx(["encrypt", "-f", str(tmp), "-fk", str(Path(werk) / ".env.keys")], prive)
        inhoud = tmp.read_text(encoding="utf-8")
        if waarden and "encrypted:" not in inhoud:
            raise SleutelFout("de versleutelde versie ziet er niet uit zoals verwacht")
        terug = _ontsleutel(tmp, prive)
    anders = sorted(n for n in set(terug) | set(waarden) if terug.get(n) != waarden.get(n))
    if anders:
        raise SleutelFout(f"de versleutelde versie zou afwijken voor {', '.join(anders)}; er is niets veranderd",
                          anders)
    _schrijf_veilig(doel, inhoud.encode("utf-8"))


def _ontsleutel(doel: Path, prive: str) -> dict[str, str]:
    # Een eigen lege map voor het sleutelbestand van dotenvx: /dev/null bestaat niet op Windows.
    with tempfile.TemporaryDirectory(prefix="mainframe-sleutels-") as werk:
        try:
            uit = json.loads(_dotenvx(["get", "-f", str(doel), "-fk", str(Path(werk) / ".env.keys"),
                                       "--format", "json"], prive))
        except ValueError:
            raise SleutelFout("de versleutelde versie is niet te lezen") from None
    uit.pop("DOTENV_PUBLIC_KEY", None)
    if any(isinstance(v, str) and v.startswith("encrypted:") for v in uit.values()):
        raise SleutelFout("deze hoofdsleutel opent je versleutelde sleutels niet; er is niets veranderd")
    return uit


def _controleer(p: Path, prive: str) -> None:
    """Geeft de versleutelde versie per naam precies dezelfde waarde terug als de leesbare versie? Zo niet,
    dan een SleutelFout met alleen de namen; de aanroeper verplaatst dan niets."""
    tekst = _leesbare_inhoud(p).decode("utf-8")
    oud = parse(tekst)
    oud.pop("DOTENV_PUBLIC_KEY", None)
    gelezen = _ontsleutel(versleuteld_pad(p), prive)
    anders = sorted(n for n in set(gelezen) | set(oud) if gelezen.get(n) != oud.get(n))
    if anders:
        raise SleutelFout(f"de versleutelde versie wijkt af voor {', '.join(anders)}; er is niets weggehaald",
                          anders)
    # Tweede lezer: dotenvx leest het leesbare bestand zelf, namen en waarden (bijvoorbeeld een
    # vervolgregel van een meerregelige sleutel die op = eindigt, of een \n die parse() als tekst las).
    _vergelijk_met_dotenvx(p, oud, tekst)


# ---------- alleen versleuteld (26 nov 2026) ----------

def _zelfde_pad(a: Path, b: Path) -> bool:
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def valt_onder_keuze(p: Path, map_: Path) -> bool:
    """Hoort dit bestand bij wat het lid koos om alleen versleuteld te bewaren? Alleen bij de keuze ja, en
    alleen de .env van de Mainframe-map zelf, of een pad dat het lid zelf heeft aangevinkt (`ook`).
    Een .env in een klantmap, een eigen project of een werkmap valt er dus niet onder."""
    if keuze_alleen_versleuteld(map_) is not True:
        return False
    if _zelfde_pad(p, Path(map_) / ".env"):
        return True
    rel = _rel(p, map_)
    if rel in _lijst_uit_instelling(map_, "leesbaar_laten"):      # het lid zei nee voor dit bestand
        return False
    return rel in ook_paden(map_)


def hoort_weg(p: Path, map_: Path) -> bool:
    """Het ene predicaat: van dit bestand mag de leesbare versie weg. Het lid koos ja, automatisch
    vergrendelen staat aan, er is een hoofdsleutel, en het bestand valt onder de keuze. Elke functie die
    iets weghaalt vraagt dit zelf nog een keer; zonder dit gebeurt er niets."""
    return valt_onder_keuze(p, map_) and vergrendelen_aan(map_) and bool(hoofdsleutel())


def app_lokaal(map_: Path) -> Path:
    """Het instelbestand van Mainframe OS. Bij de keuze ja gaan de geheimen daaruit naar de ene bewaarplek."""
    return Path(map_) / ".mainframe" / "app" / ".env.local"


def _echt(p: Path) -> Path:
    """Het bestand zelf: bij een verwijzing het doel."""
    return _linkdoel(p) if p.is_symlink() else p


def _ruim_leesbaar_op(doelen, map_: Path) -> None:
    """Haalt kopieen onder ~/.config/mainframe/leesbaar weg, met hun `.vorige-<datum>` en de mappen die
    daardoor leeg zijn. Alleen als het lid ja koos; raakt nooit iets buiten die map."""
    if keuze_alleen_versleuteld(map_) is not True:
        return
    wortel = Path(os.path.abspath(LEESBAAR))
    for d in doelen:
        d = Path(os.path.abspath(d))
        if not _onder_leesbaar(d) or d == wortel:
            continue
        _ruim_vorige_op(d.relative_to(wortel))
        try:
            for z in (list(d.parent.iterdir()) if d.parent.is_dir() else []):
                if z.name == d.name or z.name.startswith(d.name + ".vorige-"):
                    z.unlink()
        except OSError:
            continue
        q = d.parent
        while _onder_leesbaar(q):
            try:
                q.rmdir()          # alleen als hij leeg is
            except OSError:
                break
            if q == wortel:
                break
            q = q.parent


def _ruim_vorige_op(rel: Path) -> None:
    """Haalt de bewaarde vorige versies van dit ene bestand weg (~/.config/mainframe/vorige, zie
    _schrijf_leesbaar): dat zijn leesbare kopieen met sleutels erin. Wie koos voor alleen versleuteld, houdt
    ook daar niets leesbaars over. Raakt nooit iets buiten die map; lege mappen gaan mee weg."""
    wortel = Path(os.path.abspath(VORIGE))
    map_ = wortel / rel.parent
    try:
        for z in (list(map_.iterdir()) if map_.is_dir() else []):
            if z.is_file() and z.name.startswith(rel.name + "."):
                z.unlink()
    except OSError:
        return
    q = map_
    while q != wortel and wortel in q.parents:
        try:
            q.rmdir()              # alleen als hij leeg is
        except OSError:
            return
        q = q.parent
    try:
        wortel.rmdir()
    except OSError:
        pass


def _haal_leesbaar_weg(p: Path, ruw: bytes, map_: Path) -> bool:
    """Haalt de leesbare versie (bestand of verwijzing) en zijn kopie onder leesbaar/ weg. Alleen als het
    lid dat koos (hoort_weg) en de inhoud nog precies is wat net gecontroleerd is; anders blijft alles
    staan (False)."""
    if not hoort_weg(p, map_) or _leesbare_inhoud(p) != ruw:
        return False
    doelen = {leesbare_plek(p)}
    if p.is_symlink():
        doelen.add(_linkdoel(p))
    p.unlink()
    _ruim_leesbaar_op(doelen, map_)
    return True


def _zet_terug_in_map(p: Path) -> bool:
    """Een verwijzing naar leesbaar/ wordt weer een gewoon bestand op zijn plek (voor `terug` en `uit`).
    De kopie buiten de map blijft staan, zoals altijd. False als er niets te doen was."""
    if not p.is_symlink():
        return False
    doel = _linkdoel(p)
    if not doel.is_file():
        return False
    st = doel.stat()
    tmp = p.with_name(f".{p.name}.terug.tmp")
    tmp.write_bytes(doel.read_bytes())
    _alleen_ik(tmp)
    os.utime(tmp, (st.st_atime, st.st_mtime))
    os.replace(tmp, p)
    return True


# Een slot per map met sleutels: wie leest, aanpast en terugschrijft doet dat alleen. Zo raakt er geen
# waarde kwijt als Mainframe OS en een script tegelijk een sleutel zetten. De naam begint bewust niet
# met .env, anders zou het slot zelf als sleutelbestand tellen.
SLOTNAAM = ".mainframe-sleutels.slot"
SLOT_WACHT_S = 90
SLOT_VERLOOPT_S = 300


@contextlib.contextmanager
def _slot(p: Path):
    pad = p.parent / SLOTNAAM
    eind = time.time() + SLOT_WACHT_S
    while True:
        try:
            fd = os.open(pad, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            break
        except (FileExistsError, PermissionError):
            try:
                if time.time() - pad.stat().st_mtime > SLOT_VERLOOPT_S:   # achtergebleven na een crash
                    pad.unlink()
                    continue
            except OSError:
                pass
            if time.time() > eind:
                raise SleutelFout("een ander programma is je sleutels aan het bijwerken; probeer het zo "
                                  "opnieuw. Er is niets veranderd") from None
            time.sleep(0.05)
        except OSError as fout:
            raise SleutelFout(f"kan hier niet schrijven ({type(fout).__name__}); er is niets veranderd") from None
    try:
        try:
            os.write(fd, str(os.getpid()).encode())
        finally:
            os.close(fd)
        yield
    finally:
        try:
            pad.unlink()
        except OSError:
            pass


GITIGNORE_REGELS = ("# Mainframe: de versleutelde sleutels mogen mee naar GitHub (zonder hoofdsleutel onleesbaar)",
                    "!.env.versleuteld", "!.env*.versleuteld")


def gitignore_openzetten(map_: Path) -> bool:
    """Zet de versleutelde versies open voor git; de leesbare .env blijft genegeerd."""
    gi = map_ / ".gitignore"
    try:
        tekst = gi.read_text(encoding="utf-8") if gi.exists() else ""
    except OSError:
        return False
    if all(r in tekst.splitlines() for r in GITIGNORE_REGELS[1:]):
        return False
    regels = [r for r in GITIGNORE_REGELS if r not in tekst.splitlines()]
    _schrijf_veilig(gi, ((tekst.rstrip("\n") + "\n\n" if tekst.strip() else "") + "\n".join(regels) + "\n").encode())
    return True


# Zonder aanhalingstekens alleen wat elke lezer hetzelfde leest; zelfde tekens als envWaarde in de app.
_KAAL = re.compile(r"^[A-Za-z0-9_\-.:/@+=,~%]*$")


def _env_tekst(waarden: dict[str, str]) -> str:
    """Een leesbare .env die parse(), Mainframe OS en dotenv precies zo teruglezen (herstel controleert dat).

    Liefst tussen enkele aanhalingstekens: daar leest elke lezer alles letterlijk. Met een ' of een nieuwe
    regel in de waarde gaat hij tussen dubbele aanhalingstekens op een regel, zoals Mainframe OS hem zelf
    schrijft (\\\\, \\", \\n, \\r); ook lezers die per regel lezen krijgen dan de hele waarde."""
    regels = []
    for naam, waarde in waarden.items():
        if _KAAL.match(waarde):
            regels.append(f"{naam}={waarde}")
        elif not re.search(r"['\n\r]", waarde):
            regels.append(f"{naam}='{waarde}'")
        else:
            regels.append(f'{naam}="' + waarde.replace("\\", "\\\\").replace('"', '\\"')
                          .replace("\n", "\\n").replace("\r", "\\r") + '"')
    return "\n".join(regels) + "\n"


# ---------- meerdere computers: nooit stil overschrijven ----------
#
# Gemeld door een lid met drie computers (26 november 2026). `bijwerken` versleutelde de leesbare .env
# opnieuw zodra die nieuwer was dan .env.versleuteld en keek alleen naar de tijd. Kwam er via GitHub een
# versleutelde versie binnen met meer of andere sleutels, dan won de lokale versie, ook als die ouder of
# leeg was, zonder melding: zes inloggegevens van een klant werden zo vervangen door de lege .env van een
# andere computer.
#
# Nu onthoudt dit script per versleuteld bestand wat het zelf het laatst schreef of las (een vingerafdruk
# per sleutel met de hoofdsleutel erin, nooit een waarde). Veranderde de versleutelde versie daarna op een
# andere computer, dan voegt het eerst samen: een sleutel die alleen daar staat komt hier bij, een
# wijziging of verwijdering aan een kant gaat mee, en veranderden beide kanten dezelfde sleutel anders, dan
# verandert er niets en noemt het script die sleutel. Een lege .env overschrijft nooit een versleutelde
# versie met sleutels.

def _vinger(prive: str, naam: str, waarde: str) -> str:
    return hmac.new(prive.encode(), f"{naam}\0{waarde}".encode(), hashlib.sha256).hexdigest()[:32]


def _vingers(prive: str, waarden: dict[str, str]) -> dict[str, str]:
    return {n: _vinger(prive, n, w) for n, w in waarden.items()}


def _bestand_vinger(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _gelijk_basis(v: Path) -> dict | None:
    g = _lees_staat().get("gelijk")
    b = g.get(str(Path(os.path.abspath(v)))) if isinstance(g, dict) else None
    return b if isinstance(b, dict) and isinstance(b.get("sleutels"), dict) else None


def _onthoud(v: Path, waarden: dict[str, str], prive: str) -> None:
    """Na schrijven of lezen: zo ziet de versleutelde versie eruit en zo staan de sleutels hier."""
    s = _lees_staat()
    g = s.get("gelijk") if isinstance(s.get("gelijk"), dict) else {}
    g[str(Path(os.path.abspath(v)))] = {"versleuteld": _bestand_vinger(v), "sleutels": _vingers(prive, waarden)}
    _zet_staat(gelijk=g)


def _lokaal(p: Path) -> dict[str, str]:
    waarden = parse(_leesbare_inhoud(p).decode("utf-8"))
    waarden.pop("DOTENV_PUBLIC_KEY", None)
    return waarden


def _schrijf_leesbaar(p: Path, oud: dict[str, str], nieuw: dict[str, str]) -> None:
    """Zet de samengevoegde sleutels in de leesbare .env (via de verwijzing als die er is). Alleen iets
    erbij: achteraan toevoegen, zodat commentaar en volgorde blijven. De vorige versie gaat eerst naar
    ~/.config/mainframe/vorige (buiten de map, niet in git)."""
    doel = _linkdoel(p) if p.is_symlink() else p
    oud_bytes = doel.read_bytes()
    rel = leesbare_plek(p).relative_to(LEESBAAR)
    kopie = VORIGE / rel.parent / f"{rel.name}.{time.strftime('%Y%m%d-%H%M%S')}"
    _schrijf_veilig(kopie, oud_bytes)
    _alleen_ik(VORIGE)
    oud_tekst = oud_bytes.decode("utf-8")
    if all(nieuw.get(n) == w for n, w in oud.items()):
        extra = {n: w for n, w in nieuw.items() if n not in oud}
        tekst = (oud_tekst.rstrip("\n") + "\n" if oud_tekst.strip() else "") + _env_tekst(extra)
    else:
        tekst = _env_tekst(nieuw)
    gelezen = parse(tekst)
    gelezen.pop("DOTENV_PUBLIC_KEY", None)
    if gelezen != nieuw:
        raise SleutelFout("de aangevulde .env leest anders dan bedoeld; er is niets veranderd")
    _schrijf_veilig(doel, tekst.encode("utf-8"))


def samenvoegen(p: Path, prive: str) -> str | None:
    """Voor het opnieuw versleutelen: haal binnen wat een andere computer in de versleutelde versie zette.

    Geeft een korte uitleg als de leesbare .env veranderde, anders None. Gooit SleutelFout bij een botsing
    (dan is er niets veranderd)."""
    v = versleuteld_pad(p)
    if not v.exists() or not p.exists():
        return None
    basis = _gelijk_basis(v)
    if basis and basis.get("versleuteld") == _bestand_vinger(v):
        return None                    # sinds deze computer hem schreef of las niet veranderd
    if VORM_REGEL not in v.read_text(encoding="utf-8", errors="replace"):
        # Een versleutelde versie zonder de leesregel van 23 nov 2026: ouder, of geschreven door een ander programma.
        # Een waarde met \n kan daarin anders geschreven staan; dat is geen wijziging op een andere computer (elke
        # versie van dit script sinds 23 nov schrijft de leesregel). De leesbare versie is dan de waarheid; die wordt
        # hieronder opnieuw versleuteld (1 dec 2026: bij Bart werd zo een RSA-sleutel in 21 bestanden herschreven).
        return None
    lokaal = _lokaal(p)
    elders = _ontsleutel(v, prive)
    if elders == lokaal:
        _onthoud(v, lokaal, prive)
        return None
    was_alles = basis.get("sleutels") if basis else None
    hier_nieuwer = p.stat().st_mtime > v.stat().st_mtime
    nieuw = dict(lokaal)
    erbij, anders, weg, botsing = [], [], [], []
    for naam in list(lokaal) + [n for n in elders if n not in lokaal]:
        hier, daar = lokaal.get(naam), elders.get(naam)
        if hier == daar:
            continue
        if was_alles is None:
            # Geen gedeeld vertrekpunt (eerste keer na deze versie): aanvullen, nooit weghalen. Een andere
            # waarde: de kant die het laatst veranderde wint (de leesbare .env alleen als die na de
            # versleutelde versie is aangepast).
            if hier is None:
                nieuw[naam] = daar
                erbij.append(naam)
            elif daar is not None and not hier_nieuwer:
                nieuw[naam] = daar
                anders.append(naam)
            continue
        was = was_alles.get(naam)
        hier_anders = (None if hier is None else _vinger(prive, naam, hier)) != was
        daar_anders = (None if daar is None else _vinger(prive, naam, daar)) != was
        if daar_anders and not hier_anders:
            if daar is None:
                nieuw.pop(naam)
                weg.append(naam)
            else:
                (erbij if hier is None else anders).append(naam)
                nieuw[naam] = daar
        elif hier_anders and daar_anders:
            botsing.append(naam)
    if botsing:
        raise SleutelFout(
            f"{', '.join(botsing)} is op een andere computer anders dan hier; er is niets veranderd. "
            "Zet de goede waarde in de .env van de computer die gelijk heeft en draai daar "
            "`mainframe_sleutels.py bijwerken --deze-computer-wint`")
    if nieuw == lokaal:
        return None
    _schrijf_leesbaar(p, lokaal, nieuw)
    delen = []
    if erbij:
        delen.append("erbij van een andere computer: " + ", ".join(erbij))
    if anders:
        delen.append("bijgewerkt van een andere computer: " + ", ".join(anders))
    if weg:
        delen.append("op een andere computer weggehaald: " + ", ".join(weg))
    return "; ".join(delen)


def _leeg_over_vol(p: Path, prive: str) -> bool:
    """Zou een lege leesbare .env een versleutelde versie met sleutels overschrijven?"""
    v = versleuteld_pad(p)
    return v.exists() and not _lokaal(p) and bool(_ontsleutel(v, prive))


LEEG_OVER_VOL = ("de .env hier is leeg terwijl de versleutelde versie sleutels heeft; er is niets veranderd. "
                 "Wil je ze echt allemaal weghalen, draai dan `mainframe_sleutels.py bijwerken --deze-computer-wint`")


def _voeg_samen(bestaand: dict[str, str], leesbaar: dict[str, str]) -> dict[str, str]:
    """De versleutelde waarden met de leesbare eroverheen. De leesbare wint per naam; wat alleen versleuteld
    staat blijft. Een lege leesbare waarde wint niet van een gevulde (een nieuwe .env uit het voorbeeld
    heeft `NAAM=` voor elke sleutel, en mag de echte sleutels niet leegmaken)."""
    uit = dict(bestaand)
    for naam, waarde in leesbaar.items():
        if waarde != "" or naam not in uit:
            uit[naam] = waarde
    return uit


def _werk_versleuteld_bij(p: Path, prive: str, vervang: bool = False) -> bytes:
    """Voor een bestand dat alleen versleuteld hoort te staan: brengt `<p>.versleuteld` op de stand van de
    leesbare versie en bewijst dat. Geeft de gelezen bytes van de leesbare versie terug, zodat de aanroeper
    alleen precies die inhoud weghaalt.

    Staat er al een versleutelde versie, dan wordt er samengevoegd (zie _voeg_samen): een programma dat
    later een nieuwe .env met een naam neerzet, gooit zo de andere sleutels niet weg. Met vervang=True (de
    eerste keer, op het moment dat het lid ja kiest) is de leesbare versie de hele waarheid, en worden de
    namen in beide richtingen vergeleken.
    Bij elk verschil een SleutelFout met de namen; de leesbare versie is dan niet aangeraakt."""
    v = versleuteld_pad(p)
    if vervang and v.exists():
        # Meerdere computers: kwam er via GitHub een versleutelde versie binnen met meer sleutels dan de
        # leesbare .env hier, dan gaan die eerst de leesbare versie in. Anders gooit het moment van ja ze weg.
        # Met een vertrekpunt is dat precies (wat hier bewust is weggehaald blijft weg). Zonder vertrekpunt
        # alleen als de versleutelde versie nieuwer is dan de leesbare: een .env die het lid of een programma
        # daarna nog aanpaste, is de hele waarheid.
        try:
            st = p.stat()
            ouder = max(st.st_mtime, st.st_ctime) < v.stat().st_mtime
        except OSError:
            ouder = False
        if _gelijk_basis(v) is not None or ouder:
            samenvoegen(p, prive)
    ruw = _leesbare_inhoud(p)
    tekst = ruw.decode("utf-8")
    oud = parse(tekst)
    oud.pop("DOTENV_PUBLIC_KEY", None)
    _vergelijk_met_dotenvx(p, oud, tekst)
    bestaand = None if vervang or not v.exists() else _ontsleutel(v, prive)
    nieuw = dict(oud) if bestaand is None else _voeg_samen(bestaand, oud)
    if bestaand != nieuw or VORM_REGEL not in v.read_text(encoding="utf-8"):
        _schrijf_versleuteld(v, nieuw, prive)
    terug = _ontsleutel(v, prive)
    anders = {n for n in oud if terug.get(n) != nieuw.get(n)} | {n for n in nieuw if n not in terug}
    if bestaand is None:
        anders |= {n for n in set(terug) | set(oud) if terug.get(n) != oud.get(n)}
    if anders:
        raise SleutelFout(f"de versleutelde versie wijkt af voor {', '.join(sorted(anders))}; "
                          "er is niets weggehaald", sorted(anders))
    _onthoud(v, terug, prive)
    return ruw


def _is_bij(p: Path, prive: str) -> bool:
    """Geeft de versleutelde kopie nog precies de leesbare versie terug? Eerst op de tijden (goedkoop);
    bij twijfel ontsleutelen en vergelijken. Zo hoeft een bestand dat in de map blijft staan niet bij elke
    sessiestart opnieuw versleuteld te worden, en mist een bestand dat met een oude tijd is teruggezet niet."""
    v = versleuteld_pad(p)
    try:
        if not v.exists() or VORM_REGEL not in v.read_text(encoding="utf-8"):
            return False
        st, vt = p.stat(), v.stat()
        if not is_windows() and max(st.st_mtime, st.st_ctime) < vt.st_mtime:
            return True
        oud = parse(_leesbare_inhoud(p).decode("utf-8"))
        oud.pop("DOTENV_PUBLIC_KEY", None)
        if _ontsleutel(v, prive) == oud:
            try:
                os.utime(v, None)
            except OSError:
                pass
            return True
    except (OSError, SleutelFout, UnicodeDecodeError):
        pass
    return False


def _werk_kopie_bij(p: Path, prive: str, deze_wint: bool = False) -> tuple[bool, str | None]:
    """Voor een bestand waarvan de leesbare versie blijft staan (zoals het voor 26 nov 2026 was): de
    versleutelde kopie is een afdruk van de leesbare versie.

    Eerst samenvoegen met wat een andere computer in de versleutelde versie zette (zie samenvoegen), dan
    pas opnieuw versleutelen; een lege .env overschrijft nooit een versleutelde versie met sleutels.
    `deze_wint`: na een botsing geldt de leesbare .env van deze computer.
    Geeft (opnieuw gemaakt, uitleg van het samenvoegen of None)."""
    v = versleuteld_pad(p)
    samengevoegd = None if deze_wint else samenvoegen(p, prive)
    if not deze_wint and not samengevoegd and v.exists():
        basis = _gelijk_basis(v)
        if basis is None:
            # Geen vertrekpunt en niets binnen te halen: gelijk aan de leesbare versie is genoeg.
            if _is_bij(p, prive) and _ontsleutel(v, prive) == _lokaal(p):
                _onthoud(v, _lokaal(p), prive)
                return False, None
        elif (VORM_REGEL in v.read_text(encoding="utf-8") and basis.get("versleuteld") == _bestand_vinger(v)
                and basis.get("sleutels") == _vingers(prive, _lokaal(p))):
            return False, None
    if not deze_wint and _leeg_over_vol(p, prive):
        raise SleutelFout(LEEG_OVER_VOL)
    versleutel(p, prive)
    _controleer(p, prive)
    _onthoud(v, _lokaal(p), prive)
    return True, samengevoegd


def _rel(p: Path, map_: Path) -> str:
    try:
        return Path(os.path.abspath(p)).relative_to(Path(os.path.abspath(map_))).as_posix()
    except ValueError:
        return str(p)


def _basis(v: Path) -> Path:
    return v.with_name(v.name[:-len(ACHTERVOEGSEL)])


def _kort(fout: Exception) -> str:
    return str(fout) if isinstance(fout, SleutelFout) else type(fout).__name__


def _herstel_een(p: Path, v: Path, prive: str, map_: Path) -> None:
    """Een leesbare versie uit de versleutelde, als gewoon bestand op zijn plek. De aanroeper heeft het slot."""
    waarden = _ontsleutel(v, prive)
    inhoud = _env_tekst(waarden).encode("utf-8") if waarden else b""
    if parse(inhoud.decode("utf-8")) != waarden:
        raise SleutelFout("de herstelde versie leest anders dan de versleutelde")
    if p.is_symlink():                      # verwijzing zonder doel: het doel vullen, zoals altijd
        _schrijf_veilig(_linkdoel(p), inhoud)
    else:
        _schrijf_veilig(p, inhoud)
        _alleen_ik(p)
    _onthoud(v, waarden, prive)


def herstel(map_: Path, prive: str | None = None, alles: bool = False) -> dict[str, str]:
    """Zet een leesbare versie neer waar alleen de versleutelde staat (uit GitHub of een back-up).

    Niet voor een bestand dat het lid alleen versleuteld wil bewaren (de keuze ja, zie valt_onder_keuze),
    behalve met alles=True (`terug` en `uit`)."""
    prive = prive or hoofdsleutel()
    if not prive:
        return {}
    uit = {}
    for v in versleutelde(map_):
        p = _basis(v)
        if p.exists() or (valt_onder_keuze(p, map_) and not alles):
            continue
        try:
            with _slot(p):
                _herstel_een(p, v, prive, map_)
            uit[_rel(p, map_)] = "teruggezet uit de versleutelde versie"
        except (SleutelFout, OSError) as fout:
            uit[_rel(p, map_)] = f"niet gedaan: {_kort(fout)}"
    return uit


ALLEEN_VERSLEUTELD = "alleen versleuteld"
BLIJFT = "versleuteld; de leesbare versie blijft staan"
AL_BUITEN = "al buiten de map"


# ---- wat in .mainframe/app/.env.local een geheim is ----
# We beslissen op wat mag BLIJVEN; de rest verhuist. Liever een instelling te veel bij de sleutels dan een
# sleutel leesbaar laten staan.
_GEHEIME_NAAM = re.compile(r"KEY|TOKEN|SECRET|PASSWORD|PASSWD|WACHTWOORD|SLEUTEL|PRIVATE|CREDENTIAL|AUTH|"
                           r"COOKIE|SESSION|BEARER|SIGNATURE|PWD|DSN", re.I)
_OPENBAAR_VOORVOEGSEL = ("VITE_", "NEXT_PUBLIC_", "PUBLIC_", "EXPO_PUBLIC_")
_SCHAKELWOORD = {"true", "false", "ja", "nee", "aan", "uit", "yes", "no", "on", "off", "null", "none"}
_GETAL = re.compile(r"^-?\d+([.,]\d+)?$")
_PAD = re.compile(r"^(~|\.{0,2}[\\/]|[A-Za-z]:[\\/])")
_ADRES = re.compile(r"^[a-z][a-z0-9+.\-]*://", re.I)
_ADRES_MET_INLOG = re.compile(r"^[a-z][a-z0-9+.\-]*://[^/\s@]+@|[?&][^=&]*(key|token|secret|sig|password|auth)[^=&]*=", re.I)
_GEWONE_TEKST = re.compile(r"^[A-Za-z0-9_.:,\- ]{1,60}$")
# Hoe codes van bekende diensten beginnen (Slack, Stripe, OpenAI, GitHub, Google, Pinecone, een JWT ...).
_BEKEND_BEGIN = re.compile(r"^(xox[a-z]-|sk[-_]|pk[-_]live|rk[-_]|gh[pousr]_|github_pat_|glpat-|AIza|AQ\.|pcsk_|eyJ|"
                           r"ya29\.|SG\.|shpat_|whsec_|re_[A-Za-z0-9]{6}|AKIA|-----BEGIN)")


def is_geheim(naam: str, waarde: str) -> bool:
    """Is deze regel uit een instelbestand een geheim? Mag blijven: leeg, een getal, ja of nee, een pad,
    een adres zonder inlog erin, een naam die met VITE_ of NEXT_PUBLIC_ begint (die staat toch al in de
    pagina), en gewone woorden bij een naam die niet naar een geheim klinkt. Al het andere is een geheim."""
    w = (waarde or "").strip()
    if not w or naam.startswith(_OPENBAAR_VOORVOEGSEL):
        return False
    if _GETAL.match(w) or w.lower() in _SCHAKELWOORD or _PAD.match(w):
        return False
    if _ADRES.match(w):
        # Een adres is alleen een geheim als er een inlog in staat, of als de naam zegt dat het er een is
        # (een webhook van Slack is zelf de sleutel).
        return bool(_ADRES_MET_INLOG.search(w) or _GEHEIME_NAAM.search(naam) or "HOOK" in naam.upper())
    if _GEHEIME_NAAM.search(naam) or _BEKEND_BEGIN.match(w):
        return True
    if _GEWONE_TEKST.match(w):
        # Een lang stuk letters en cijfers door elkaar (ook met streepjes ertussen) ziet eruit als een code.
        # Gewone woorden met een getal erachter (dev:blije-otter-123) niet: daar zit geen stuk van 12 of meer
        # tekens in met letters en cijfers door elkaar.
        for stuk in re.split(r"[_.:,\- ]+", w):
            if len(stuk) >= 12 and re.search(r"[A-Za-z]", stuk) and re.search(r"\d", stuk):
                return True
        cijfers = sum(c.isdigit() for c in w)
        return len(w) >= 24 and cijfers >= 6 and bool(re.search(r"[A-Za-z]", w))
    return True


def _geheimen_in(p: Path) -> dict[str, str]:
    try:
        if not p.is_file():
            return {}
        return {n: w for n, w in parse(p.read_text(encoding="utf-8")).items() if is_geheim(n, w)}
    except (OSError, UnicodeDecodeError, SleutelFout):
        return {}


def _verhuis_app_lokaal(map_: Path, p: Path, prive: str) -> tuple[str, list[str], list[str]]:
    """De geheimen uit het instelbestand van de app naar de ene bewaarplek; wat geen geheim is blijft.

    Wat op de bewaarplek al een waarde heeft, wordt niet overschreven. Is die waarde anders dan hier, dan
    blijft de regel hier staan en staat de naam in het resultaat: zo raakt er geen waarde kwijt. Een naam
    verdwijnt pas uit dit bestand als de bewaarplek hem precies zo teruggeeft.
    Geeft (tekst, verhuisde namen, namen die anders waren). De aanroeper heeft het slot van dit bestand."""
    if keuze_alleen_versleuteld(map_) is not True:
        return "", [], []
    doel = _echt(p)
    tekst = doel.read_text(encoding="utf-8")
    geheim = {n: w for n, w in parse(tekst).items() if is_geheim(n, w)}
    if not geheim:
        return "", [], []
    nu = lees(map_)
    erbij = {n: w for n, w in geheim.items() if not nu.get(n)}
    if erbij:
        zet(map_, erbij)
    nu = lees(map_)
    verhuisd = sorted(n for n, w in geheim.items() if nu.get(n) == w)
    anders = sorted(n for n in geheim if n not in verhuisd)
    if verhuisd:
        na = _pas_tekst_aan(tekst, {}, verhuisd).encode("utf-8")
        if p.is_symlink():
            tmp = p.with_name(f".{p.name}.terug.tmp")
            tmp.write_bytes(na)
            _alleen_ik(tmp)
            os.replace(tmp, p)
            _ruim_leesbaar_op({doel}, map_)
        else:
            _schrijf_veilig(p, na)
            _alleen_ik(p)
        versleutel(p, prive)                  # de kopie van dit bestand bevat de geheimen nu ook niet meer
    wat = f"{len(verhuisd)} sleutels naar je versleutelde sleutels; de rest blijft hier staan"
    if anders:
        wat += f". Niet verhuisd, want op de bewaarplek staat een andere waarde: {', '.join(anders)}"
    return wat, verhuisd, anders


def _loop(map_: Path, prive: str, alleen_keuze: bool = False, vervang=False, jong_s: int = 0,
          alles_melden: bool = False, deze_wint: bool = False) -> tuple[dict, dict, list]:
    """Loopt elk leesbaar sleutelbestand langs en doet per bestand wat bij de keuze van het lid hoort.

    - Valt het onder de keuze ja (hoort_weg): de versleutelde versie bijwerken, bewijzen, de leesbare weg.
    - Het instelbestand van de app, bij de keuze ja: de geheimen verhuizen.
    - Elk ander bestand, en alles zolang er niet ja gekozen is: de leesbare versie blijft precies zoals hij
      staat (bestand of verwijzing) en alleen de versleutelde kopie wordt bijgewerkt. Met alleen_keuze=True
      blijven die bestanden helemaal buiten beeld."""
    bestanden: dict[str, str] = {}
    verschil: dict[str, list[str]] = {}
    verhuisd: list[str] = []
    lokaal = app_lokaal(map_)
    ja = keuze_alleen_versleuteld(map_) is True and vergrendelen_aan(map_)
    for p in kandidaten(map_):
        naam = _rel(p, map_)
        try:
            with _slot(p):
                if hoort_weg(p, map_):
                    if not p.exists():
                        if p.is_symlink() and versleuteld_pad(p).exists():
                            _ruim_leesbaar_op({_linkdoel(p)}, map_)     # verwijzing zonder doel
                            p.unlink()
                            bestanden[naam] = ALLEEN_VERSLEUTELD
                        else:
                            bestanden[naam] = "leesbare versie ontbreekt"
                        continue
                    jong = jong_s > 0 and not p.is_symlink() and time.time() - p.stat().st_mtime <= jong_s
                    eerst = vervang is True or (isinstance(vervang, (set, frozenset, list, tuple)) and naam in vervang)
                    ruw = _werk_versleuteld_bij(p, prive, eerst)
                    if jong:
                        bestanden[naam] = "bijgewerkt"
                    elif _haal_leesbaar_weg(p, ruw, map_):
                        bestanden[naam] = ALLEEN_VERSLEUTELD
                    else:
                        bestanden[naam] = "intussen veranderd, volgende keer"
                    continue
                if ja and _zelfde_pad(p, lokaal) and p.is_file():
                    wat, namen, anders = _verhuis_app_lokaal(map_, p, prive)
                    if wat:
                        bestanden[naam] = wat
                        verhuisd += namen
                        if anders:
                            verschil[naam] = anders
                        continue
                if alleen_keuze:
                    continue
                if not p.exists():
                    if alles_melden:
                        bestanden[naam] = "leesbare versie ontbreekt"
                    continue
                opnieuw, samengevoegd = _werk_kopie_bij(p, prive, deze_wint)
                erbij = f" ({samengevoegd})" if samengevoegd else ""
                if alles_melden:
                    bestanden[naam] = (AL_BUITEN if p.is_symlink() else BLIJFT) + erbij
                elif opnieuw:
                    bestanden[naam] = "bijgewerkt" + erbij
        except SleutelFout as fout:
            bestanden[naam] = f"niet gedaan: {fout}"
            if fout.namen:
                verschil[naam] = fout.namen
        except (OSError, UnicodeDecodeError) as fout:
            bestanden[naam] = f"niet gedaan: {type(fout).__name__}"
    _TUSSENSTAND.clear()
    return bestanden, verschil, verhuisd


def overzetten(map_: Path, vervang=False, jong_s: int = 0) -> dict:
    """Voert de keuze ja uit: de leesbare .env van de Mainframe-map (en de paden die het lid zelf aanvinkte)
    gaat de versleutelde versie in, en pas bij bewezen gelijkheid van namen en waarden gaat de leesbare
    versie weg, met zijn kopie onder ~/.config/mainframe/leesbaar. Bij een verschil gebeurt er niets met de
    leesbare versie en staan de namen in het resultaat (nooit een waarde). Zelfde op Mac, Windows en Linux.

    Doet NIETS zolang het lid niet ja koos (`kies ja`): een update, de start van de app, de wizard en de
    installer halen dus nooit iets weg. Een .env dieper in de map blijft altijd staan, tenzij aangevinkt."""
    map_ = Path(map_)
    leeg = {"bestanden": {}, "verschil": {}, "verhuisd": []}
    keuze_ = keuze_alleen_versleuteld(map_)
    if keuze_ is not True or not vergrendelen_aan(map_):
        reden = ("er is nog niet gekozen" if keuze_ is None else "er is gekozen voor een leesbare .env"
                 if keuze_ is False else "automatisch vergrendelen staat uit")
        return {"ok": True, "gedaan": False, "keuze": keuze_, "reden": reden + "; er is niets weggehaald", **leeg}
    prive = hoofdsleutel()
    if not prive:
        return {"ok": False, "gedaan": False, "keuze": keuze_,
                "fout": "er staat nog geen hoofdsleutel op deze computer; er is niets weggehaald", **leeg}
    bestanden, verschil, verhuisd = _loop(map_, prive, alleen_keuze=True, vervang=vervang, jong_s=jong_s)
    # Een kopie onder leesbaar/ waar in de map geen bestand of verwijzing meer bij hoort.
    for v in versleutelde(map_):
        p = _basis(v)
        wees = leesbare_plek(p)
        if p.exists() or p.is_symlink() or not hoort_weg(p, map_) or not wees.is_file():
            continue
        naam = _rel(p, map_)
        try:
            with _slot(p):
                los = parse(wees.read_text(encoding="utf-8"))
                los.pop("DOTENV_PUBLIC_KEY", None)
                binnen = _ontsleutel(v, prive)
                mist = sorted(n for n, w in los.items() if binnen.get(n) != w and not (w == "" and n in binnen))
                if mist:
                    bestanden[naam] = (f"niet gedaan: de kopie buiten de map wijkt af voor {', '.join(mist)}; "
                                       "er is niets weggehaald")
                    verschil[naam] = mist
                else:
                    _ruim_leesbaar_op({wees}, map_)
                    bestanden[naam] = ALLEEN_VERSLEUTELD
        except (SleutelFout, OSError, UnicodeDecodeError) as fout:
            bestanden[naam] = f"niet gedaan: {_kort(fout)}"
    _TUSSENSTAND.clear()
    return {"ok": not any(w.startswith("niet gedaan") for w in bestanden.values()), "gedaan": True, "keuze": True,
            "vergrendelen": True, "bestanden": bestanden, "verschil": verschil, "verhuisd": verhuisd}


def beveilig(map_: Path) -> dict[str, str]:
    """Alles in een keer: elk sleutelbestand krijgt een versleutelde versie die bewezen klopt.

    De leesbare versie blijft staan zoals hij staat. Alleen wat het lid zelf koos om alleen versleuteld te
    bewaren (`kies ja`) gaat daarna weg. Staat er alleen een versleutelde versie (uit GitHub of een
    back-up), dan komt de leesbare terug, behalve voor wat onder die keuze valt."""
    prive = hoofdsleutel()
    if not prive:
        raise SleutelFout("er staat nog geen hoofdsleutel op deze computer")
    uit = herstel(map_, prive)
    uit.update(_loop(map_, prive, alles_melden=True)[0])
    for v in versleutelde(map_):
        p = _basis(v)
        if valt_onder_keuze(p, map_) and not p.exists() and not p.is_symlink():
            uit.setdefault(_rel(p, map_), ALLEEN_VERSLEUTELD)
    if any(w.startswith((ALLEEN_VERSLEUTELD, "versleuteld", AL_BUITEN)) for w in uit.values()):
        gitignore_openzetten(map_)
    _zet_staat(laatst_beveiligd=time.strftime("%Y-%m-%dT%H:%M:%S"))
    return uit


BIJWERKEN_JONG_S = 120


def bijwerken(map_: Path, deze_wint: bool = False) -> dict[str, str]:
    """Stil en snel (voor de sessiestart): de versleutelde versie bijwerken waar de leesbare veranderde.

    Haalt alleen iets weg voor wie ja koos, en dan alleen een .env die een programma later weer neerzette
    (een bestand dat net is aangepast blijft nog twee minuten staan). Zonder hoofdsleutel of met
    automatisch vergrendelen uit doet dit niets.

    Voor het opnieuw versleutelen wordt eerst samengevoegd met wat een andere computer in de versleutelde
    versie zette (zie samenvoegen). `deze_wint`: na een botsing geldt de leesbare .env van deze computer."""
    if not vergrendelen_aan(map_):
        return {}
    prive = hoofdsleutel()
    if not prive:
        return {}
    return _loop(map_, prive, jong_s=BIJWERKEN_JONG_S, deze_wint=deze_wint)[0]


def terug(map_: Path) -> dict[str, str]:
    """De leesbare versie weer als gewoon bestand op zijn plek. De hoofdsleutel en de versleutelde versie
    blijven. Koos je eerder ja, dan haalt de volgende `bijwerken` hem weer weg; wil je dat niet, gebruik
    dan `uit` of `kies nee`."""
    uit = dict(herstel(map_, alles=True))
    for p in kandidaten(map_):
        if not p.is_symlink():
            continue
        naam = _rel(p, map_)
        try:
            with _slot(p):
                uit[naam] = "terug in de map" if _zet_terug_in_map(p) else "leesbare versie ontbreekt"
        except (SleutelFout, OSError) as fout:
            uit[naam] = f"niet gedaan: {_kort(fout)}"
    _TUSSENSTAND.clear()
    return uit


def zet_aan(map_: Path) -> dict:
    """Automatisch vergrendelen aan: elk sleutelbestand krijgt een versleutelde versie die bijblijft.
    Zonder hoofdsleutel eerst de wizard. Dit haalt geen leesbare versie weg; dat doet alleen `kies ja`."""
    zet_vergrendelen(map_, True)
    if not hoofdsleutel():
        return {"vergrendelen": True, "wizard": True, "bestanden": {}}
    return {"vergrendelen": True, "wizard": False, "bestanden": beveilig(map_)}


def zet_uit(map_: Path) -> dict:
    """Automatisch vergrendelen uit: elke sleutel weer als gewoon, leesbaar bestand in de map, en de
    keuze ja (als die er was) wordt nee.

    Staat er alleen een versleutelde versie, dan komt de leesbare daaruit terug. De versleutelde versie en
    de hoofdsleutel blijven staan; er wordt niets weggegooid. Lukt het terugzetten niet, dan verandert er
    niets aan de instelling: anders zou er niets meer zijn om je sleutels uit te lezen."""
    prive = hoofdsleutel()
    was_ja = keuze_alleen_versleuteld(map_) is True
    uit: dict[str, str] = {}
    if prive and was_ja and vergrendelen_aan(map_):
        # Staan leesbaar en versleuteld naast elkaar, dan krijgt de leesbare wat alleen versleuteld stond.
        for p in kandidaten(map_):
            v = versleuteld_pad(p)
            if not (valt_onder_keuze(p, map_) and p.is_file() and v.exists()):
                continue
            try:
                with _slot(p):
                    doel = _echt(p)
                    tekst = doel.read_text(encoding="utf-8")
                    nu = parse(tekst)
                    mist = {n: w for n, w in _ontsleutel(v, prive).items() if n not in nu}
                    if mist:
                        _schrijf_veilig(doel, _pas_tekst_aan(tekst, mist, []).encode("utf-8"))
                        _alleen_ik(doel)
            except (SleutelFout, OSError, UnicodeDecodeError) as fout:
                uit[_rel(p, map_)] = f"niet gedaan: {_kort(fout)}"
    uit.update(terug(map_))
    if any(w.startswith("niet gedaan") for w in uit.values()):
        return {"vergrendelen": vergrendelen_aan(map_), "bestanden": uit,
                "fout": "niet alles kon leesbaar worden teruggezet; er is niets uitgezet"}
    if was_ja:
        _zet_instelling(map_, vergrendelen=False, alleen_versleuteld=False)
    else:
        zet_vergrendelen(map_, False)
    _TUSSENSTAND.clear()
    return {"vergrendelen": False, "bestanden": uit}


# ---------- de keuze van het lid (Bart, 26 nov 2026 avond) ----------

def begin_als_nieuw(map_: Path, niet_meetellen=()) -> bool:
    """Een nieuwe Mainframe-map begint op alleen versleuteld: er is niets om weg te halen. Alleen als er
    een hoofdsleutel is, er nog niet gekozen is, en er nergens codes staan: geen ingevulde waarde bij de
    sleutels (leesbaar of versleuteld), en geen geheim in het instelbestand van de app.
    `niet_meetellen`: namen die de installer zelf net heeft neergezet (de stem die Slim Werken regelt)."""
    map_ = Path(map_)
    p = map_ / ".env"
    if keuze_alleen_versleuteld(map_) is not None or not vergrendelen_aan(map_) or not hoofdsleutel():
        return False
    if p.is_symlink() or p.is_dir():          # een verwijzing naar leesbaar/ is van een bestaand lid
        return False
    try:                                       # de leesbare .env als die er is, anders de versleutelde versie
        gevuld = {n for n, w in lees(map_).items() if str(w).strip()}
    except (OSError, UnicodeDecodeError, SleutelFout):
        return False
    if gevuld - set(niet_meetellen):
        return False
    if set(_geheimen_in(app_lokaal(map_))) - set(niet_meetellen):
        return False
    _zet_instelling(map_, alleen_versleuteld=True)
    return True


SCRIPT_SOORTEN = (".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".sh", ".bash", ".zsh", ".ps1", ".bat", ".cmd",
                  ".rb", ".php", ".go")
SCRIPT_MAPPEN = ("overig/scripts", "projecten", "klanten")
# Een script dat zelf een bestand met .env in de naam opent. Bewust een eenvoudige tekstzoektocht.
_OPENT_ENV = re.compile(
    r"load_dotenv|dotenv_values|find_dotenv|dotenv\.config|require\(\s*['\"]dotenv|from\s+['\"]dotenv|import\s+dotenv|"
    r"import\s+['\"]dotenv|godotenv|--env-file|['\"/\\][^'\"\n]{0,80}\.env(\.[A-Za-z0-9_-]+)?['\"]|"
    r"^\s*(source|\.)\s+\S*\.env\b|Get-Content\s+\S*\.env\b|\bcat\s+\S*\.env\b|export\s+\$\(.*\.env",
    re.M)
# Instelbestanden van een automatisering die de .env van hun map laten inlezen, ook als het woord .env er
# niet in staat (docker compose en bun lezen de .env naast zich vanzelf).
_COMPOSE = re.compile(r"^(docker-)?compose(\.[A-Za-z0-9_-]+)?\.ya?ml$", re.I)
_PAKKET_LEEST_ENV = re.compile(r'"dotenv[a-z-]*"|dotenv\s+-|--env-file|"(next|vite|nuxt|astro|react-scripts|expo|'
                               r'@remix-run/[a-z-]+|@nestjs/config)"\s*:|"\s*bun\s+|\bbun run\b')
_BOUWBESTAND_LEEST_ENV = re.compile(r"^\s*-?include\s+\S*\.env\b|--env-file|env_file|\.env\b", re.M)
SCRIPTS_MAX_BESTANDEN = 4000
SCRIPTS_MAX_GROOTTE = 300_000
SCRIPTS_MAX_GEVONDEN = 40
SCRIPTS_MAX_SECONDEN = 4.0
_PAKKET_SCRIPTS = {"mainframe_sleutels.py", "mainframe_env.py", "mainframe_app.py", "mainframe_check.py",
                   "mainframe_update.py", "mainframe_backup.py", "mainframe_groot.py", "koppeling.py"}


def _leest_env(pad: Path) -> bool:
    """Opent dit bestand zelf een .env, of laat het er een inlezen? Een tekstzoektocht, geen bewijs."""
    naam = pad.name
    laag = naam.lower()
    try:
        if pad.stat().st_size > SCRIPTS_MAX_GROOTTE:
            return False
        tekst = pad.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False
    if "mainframe_env" in tekst or "mainframe_sleutels.py draai" in tekst:
        return False                      # krijgt zijn sleutels al via je Mainframe
    if _COMPOSE.match(naam):
        # env_file noemt hem; zonder dat leest docker compose de .env naast zich voor ${NAAM} in het bestand.
        naast = (pad.parent / ".env").is_file() or (pad.parent / ".env.versleuteld").is_file()
        return "env_file" in tekst or (naast and "${" in tekst)
    if laag == "package.json":
        return bool(_PAKKET_LEEST_ENV.search(tekst))
    if laag in ("makefile", "justfile", "procfile", "dockerfile", ".envrc") or laag.endswith((".service", ".plist")):
        return laag == ".envrc" and "dotenv" in tekst or bool(_BOUWBESTAND_LEEST_ENV.search(tekst))
    return bool(_OPENT_ENV.search(tekst))


def _is_kandidaat_script(naam: str) -> bool:
    laag = naam.lower()
    return laag.endswith(SCRIPT_SOORTEN) or laag in ("package.json", "makefile", "justfile", "procfile", "dockerfile",
                                                     ".envrc") or bool(_COMPOSE.match(naam)) \
        or laag.endswith((".service", ".plist"))


def _zoek_scripts(map_: Path, wortels, overslaan=(), teller=None) -> list[str]:
    """Bestanden onder `wortels` die zelf een .env lezen, als pad vanaf de Mainframe-map. `overslaan`: mappen
    die hun eigen sleutelbestand hebben en dus apart geteld worden. Met een grens op aantal, grootte en tijd."""
    map_ = Path(map_)
    try:
        pakket = json.loads((map_ / ".mainframe" / "pakket-hashes.json").read_text(encoding="utf-8"))
        pakket = set(pakket) if isinstance(pakket, dict) else set()
    except (OSError, ValueError):
        pakket = set()
    teller = teller if teller is not None else {"bekeken": 0, "eind": time.time() + SCRIPTS_MAX_SECONDEN}
    weg = {os.path.normcase(os.path.abspath(o)) for o in overslaan}
    gevonden: list[str] = []
    for start in wortels:
        for wortel, mappen, bestanden in os.walk(start):
            mappen[:] = sorted(m for m in mappen if m not in OVERSLAAN_MAPPEN and not m.startswith(".")
                               and os.path.normcase(os.path.abspath(os.path.join(wortel, m))) not in weg)
            for naam in sorted(bestanden):
                if not _is_kandidaat_script(naam):
                    continue
                teller["bekeken"] += 1
                if teller["bekeken"] > SCRIPTS_MAX_BESTANDEN or time.time() > teller["eind"] \
                        or len(gevonden) >= SCRIPTS_MAX_GEVONDEN:
                    return gevonden
                pad = Path(wortel) / naam
                rel = _rel(pad, map_)
                if rel in pakket or (rel.startswith("overig/scripts/") and naam in _PAKKET_SCRIPTS):
                    continue
                if _leest_env(pad):
                    gevonden.append(rel)
    return gevonden


def eigen_scripts_met_env(map_: Path, overslaan=()) -> list[str]:
    """Eigen scripts en automatiseringen in de map (overig/scripts, projecten, klanten) die zelf een .env
    lezen: Python, JavaScript en TypeScript, shell, PowerShell, Ruby, PHP en Go, plus package.json met
    dotenv, docker compose met env_file, een Makefile en een .envrc. Niet de scripts van het pakket
    (.mainframe/pakket-hashes.json), niet node_modules en dergelijke."""
    map_ = Path(map_)
    return _zoek_scripts(map_, [map_ / sub for sub in SCRIPT_MAPPEN], overslaan)


def leesbaar_laten(map_: Path) -> list[str]:
    """Paden waarvoor het lid nee zei: die blijven leesbaar, en er wordt niet opnieuw naar gevraagd."""
    w = _lees_instelling(map_).get("leesbaar_laten")
    return [str(x) for x in w if isinstance(x, str)] if isinstance(w, list) else []


def _andere_bestanden(map_: Path) -> list[Path]:
    """Elk ander sleutelbestand dan de .env van de Mainframe-map zelf: in een klantmap of eigen project.
    Ook als er alleen nog de versleutelde versie staat. Niet wat onder .mainframe hoort."""
    map_ = Path(map_)
    alle = set(kandidaten(map_)) | {_basis(v) for v in versleutelde(map_)}
    return sorted(q for q in alle if not _zelfde_pad(q, map_ / ".env") and not _rel(q, map_).startswith(".mainframe/")
                  and (q.exists() or versleuteld_pad(q).is_file()))


def _aantal_codes(q: Path) -> int:
    """Hoeveel codes er staan, zonder iets te ontsleutelen: ingevulde regels in de leesbare versie, of anders
    de namen in de versleutelde (daar is een lege waarde niet van een gevulde te onderscheiden)."""
    try:
        if q.is_file():
            return sum(1 for w in parse(q.read_text(encoding="utf-8")).values() if w.strip())
        tekst = versleuteld_pad(q).read_text(encoding="utf-8")
        return sum(1 for n in parse(tekst) if n != "DOTENV_PUBLIC_KEY")
    except (OSError, UnicodeDecodeError, SleutelFout):
        return 0


def keuze(map_: Path) -> dict:
    """Waar het lid voor staat, zonder waarden: is er al gekozen, hoeveel codes staan er, en wat zou er
    meegaan. Mainframe OS en /update stellen met deze uitkomst een keer de vraag "Je codes vergrendelen?".

    `andere`: per ander sleutelbestand (klantmap, eigen project) het pad, het aantal codes, de stand
    (versleuteld = het lid zei ja, leesbaar = het lid zei nee, open = nog niet gevraagd) en de eigen scripts
    en automatiseringen in die map en eronder die zelf een .env lezen."""
    map_ = Path(map_)
    p = map_ / ".env"
    gekozen = keuze_alleen_versleuteld(map_)
    try:
        codes = sum(1 for w in lees(map_).values() if str(w).strip())
    except (SleutelFout, OSError, UnicodeDecodeError):
        codes = 0
    leesbaar = "geen" if not p.is_file() else "verwijzing" if p.is_symlink() else "bestand"
    ja, nee = set(ook_paden(map_)), set(leesbaar_laten(map_))
    bestanden = _andere_bestanden(map_)
    teller = {"bekeken": 0, "eind": time.time() + SCRIPTS_MAX_SECONDEN}
    mappen_met_eigen = [q.parent for q in bestanden]
    andere = []
    for q in bestanden:
        rel = _rel(q, map_)
        dieper = [m for m in mappen_met_eigen if m != q.parent and str(m).startswith(str(q.parent) + os.sep)]
        andere.append({"pad": rel, "codes": _aantal_codes(q),
                       "stand": "versleuteld" if rel in ja else "leesbaar" if rel in nee else "open",
                       "scripts": sorted(_zoek_scripts(map_, [q.parent], dieper, teller))})
    return {"gevraagd": gekozen is not None, "keuze": gekozen, "hoofdsleutel": bool(hoofdsleutel()),
            "vergrendelen": vergrendelen_aan(map_), "codes": codes, "leesbaar": leesbaar,
            "vragen": gekozen is None and leesbaar != "geen" and codes > 0,
            "andere": andere, "ook": sorted(ja), "leesbaar_laten": sorted(nee),
            "app_lokaal": len(_geheimen_in(app_lokaal(map_))),
            "scripts": sorted(_zoek_scripts(map_, [map_ / sub for sub in SCRIPT_MAPPEN],
                                            [m for m in mappen_met_eigen if not _zelfde_pad(m, map_)], teller))}


GEEN_HOOFDSLEUTEL = ("Maak eerst je hoofdsleutel: Mainframe OS, Instellingen, Sleutels, Hoofdsleutel maken. "
                     "Daarna kan je je codes vergrendelen. Er is niets veranderd.")


def _pad_in_de_map(map_: Path, ruw) -> str | None:
    """Het pad van een ander sleutelbestand, vanaf de Mainframe-map en met gewone schuine strepen (ook op
    Windows). None als het geen sleutelbestand in de map is: een pad buiten de map (.. of ergens anders),
    de .env van de map zelf, iets onder .mainframe, of een naam die geen .env is."""
    map_ = Path(map_)
    tekst = str(ruw).strip().replace("\\", "/")
    if not tekst or "\x00" in tekst:
        return None
    q = Path(tekst)
    if not q.is_absolute() and not re.match(r"^[A-Za-z]:/", tekst):
        if ".." in q.parts:
            return None
        q = map_ / q
    try:      # een volledig pad mag, als het in de map uitkomt (/var en /private/var op een Mac zijn dezelfde plek)
        rel = (Path(os.path.realpath(q.parent)) / q.name).relative_to(os.path.realpath(map_)).as_posix()
    except (ValueError, OSError):
        return None
    q = map_ / rel
    if ".." in Path(rel).parts or rel == ".env" or rel.startswith(".mainframe/") or not is_env_naam(q.name):
        return None
    if not (q.is_file() or q.is_symlink() or versleuteld_pad(q).is_file()):
        return None
    return rel


def kies(map_: Path, ja: bool, ook=None) -> dict:
    """Legt de keuze van het lid vast en voert hem uit. Geeft per bestand wat er gedaan is, zonder waarden.

    nee: er blijft een leesbare .env; koos het lid eerder ja, dan komt die terug uit de versleutelde versie.
         De versleutelde kopie blijft bijgewerkt, en er wordt niet opnieuw gevraagd.
    ja:  de .env van de Mainframe-map zelf gaat alleen versleuteld, plus de paden in `ook`: een .env in een
         klantmap of eigen project die het lid aanvinkte. Die krijgt zijn eigen .env.versleuteld in zijn
         eigen map. Zonder `ook` raakt dit alleen de .env van de Mainframe-map; dit script vinkt zelf niets
         aan. De geheimen uit het instelbestand van de app verhuizen. Zonder hoofdsleutel gebeurt er niets."""
    map_ = Path(map_)
    vorige, vorige_ook = keuze_alleen_versleuteld(map_), ook_paden(map_)
    leeg = {"bestanden": {}, "verschil": {}, "verhuisd": []}
    if not ja:
        _zet_instelling(map_, alleen_versleuteld=False, ook=[])
        bestanden = herstel(map_) if vorige is True else {}
        if any(w.startswith("niet gedaan") for w in bestanden.values()):
            _zet_instelling(map_, alleen_versleuteld=True, ook=vorige_ook)
            return {"ok": False, "keuze": True, "fout": "de leesbare versie kon niet worden teruggezet; "
                    "er is niets veranderd", **leeg, "bestanden": bestanden}
        _TUSSENSTAND.clear()
        return {"ok": True, "keuze": False, **leeg, "bestanden": bestanden}
    if not hoofdsleutel():
        return {"ok": False, "keuze": vorige, "geen_hoofdsleutel": True, "fout": GEEN_HOOFDSLEUTEL, **leeg}
    paden, onbekend = [], []
    for ruw in ook or []:
        rel = _pad_in_de_map(map_, ruw)
        (paden if rel else onbekend).append(rel or str(ruw))
    if onbekend:
        return {"ok": False, "keuze": vorige, "fout": "dit ken ik niet als sleutelbestand in je Mainframe-map: "
                + ", ".join(onbekend) + ". Er is niets veranderd.", **leeg}
    # Wat het lid eerder zelf per map aanvinkte (map-keuze ja) blijft gelden; dit script vinkt zelf niets aan.
    samen = sorted(set(vorige_ook) | set(paden))
    nieuw_onder_keuze = True if vorige is not True else {r for r in samen if r not in vorige_ook}
    _zet_instelling(map_, alleen_versleuteld=True, vergrendelen=True, ook=samen,
                    leesbaar_laten=sorted(set(leesbaar_laten(map_)) - set(paden)))
    uit = overzetten(map_, vervang=nieuw_onder_keuze)
    if uit.get("gedaan"):
        gitignore_openzetten(map_)
    return uit


def map_keuze(map_: Path, pad, ja: bool) -> dict:
    """De keuze voor een ander sleutelbestand (klantmap, eigen project), los van de hoofdkeuze.

    ja:  het pad komt in `ook`. Is de hoofdkeuze ja en is er een hoofdsleutel, dan gaat het bestand meteen
         alleen versleuteld, in zijn eigen map (ook als het een verwijzing naar leesbaar/ was: verwijzing
         en kopie verdwijnen). Anders ligt alleen de voorkeur vast.
    nee: het pad komt in `leesbaar_laten`; bijwerken en overzetten halen het dan nooit weg. Stond het al
         alleen versleuteld, dan komt de leesbare .env van die map terug; was het een verwijzing naar
         leesbaar/, dan wordt het een gewoon bestand in de map met dezelfde inhoud.
    Antwoord zoals `kies`, zonder waarden."""
    map_ = Path(map_)
    hoofd = keuze_alleen_versleuteld(map_)
    leeg = {"bestanden": {}, "verschil": {}, "verhuisd": []}
    rel = _pad_in_de_map(map_, pad)
    if not rel:
        return {"ok": False, "keuze": hoofd, "fout": "dit ken ik niet als sleutelbestand in je Mainframe-map: "
                + str(pad) + ". Er is niets veranderd.", **leeg}
    q = map_ / rel
    voor_ook, voor_nee = ook_paden(map_), leesbaar_laten(map_)
    kan = hoofd is True and vergrendelen_aan(map_) and bool(hoofdsleutel())
    if ja:
        _zet_instelling(map_, ook=sorted(set(voor_ook) | {rel}), leesbaar_laten=sorted(set(voor_nee) - {rel}))
        if not kan:
            return {"ok": True, "keuze": hoofd, "pad": rel, "stand": "versleuteld", "uitgevoerd": False,
                    "reden": "de voorkeur ligt vast; hij wordt uitgevoerd zodra je je codes vergrendelt", **leeg}
        uit = overzetten(map_, vervang={rel} if rel not in voor_ook else False)
        uit.update(pad=rel, stand="versleuteld", uitgevoerd=True)
        return uit
    _zet_instelling(map_, ook=sorted(set(voor_ook) - {rel}), leesbaar_laten=sorted(set(voor_nee) | {rel}))
    bestanden: dict[str, str] = {}
    try:
        with _slot(q):
            if q.is_symlink() and q.is_file():
                doel = _linkdoel(q)
                _zet_terug_in_map(q)                      # een gewoon bestand in de map, zelfde inhoud
                _ruim_leesbaar_op({doel}, map_)           # de kopie buiten de map (alleen als de hoofdkeuze ja is)
                bestanden[rel] = "gewoon bestand in de map"
            elif not q.is_file() and versleuteld_pad(q).is_file():
                prive = hoofdsleutel()
                if not prive:
                    raise SleutelFout("de hoofdsleutel staat niet op deze computer")
                if q.is_symlink():                        # verwijzing zonder doel
                    q.unlink()
                _herstel_een(q, versleuteld_pad(q), prive, map_)
                bestanden[rel] = "teruggezet uit de versleutelde versie"
            else:
                bestanden[rel] = "blijft leesbaar"
    except (SleutelFout, OSError) as fout:
        _zet_instelling(map_, ook=voor_ook, leesbaar_laten=voor_nee)
        return {"ok": False, "keuze": hoofd, "pad": rel, "fout": f"de leesbare versie kon niet worden teruggezet "
                f"({_kort(fout)}); er is niets veranderd", **leeg}
    _TUSSENSTAND.clear()
    return {"ok": True, "keuze": hoofd, "pad": rel, "stand": "leesbaar", "uitgevoerd": True, **leeg,
            "bestanden": bestanden}


# ---------- lezen, zetten en draaien ----------

_TUSSENSTAND: dict[str, tuple] = {}
_ENV_NAAM = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _stempel(p: Path):
    try:
        st = p.stat()
        return st.st_mtime_ns, st.st_size
    except OSError:
        return None


def lees(map_: Path) -> dict[str, str]:
    """Alle namen en waarden van de sleutels in deze map, in het geheugen.

    Zolang er een leesbare .env is (bestand of verwijzing naar een bestand), is die de bron. Is die er
    niet, dan de versleutelde versie, ontsleuteld met de hoofdsleutel. Anders leeg. Print nooit iets."""
    p = Path(map_) / ".env"
    if p.is_file():
        waarden = parse(p.read_text(encoding="utf-8"))
        waarden.pop("DOTENV_PUBLIC_KEY", None)
        return waarden
    v = versleuteld_pad(p)
    stempel = _stempel(v)
    if stempel is None:
        return {}
    prive = hoofdsleutel()
    if not prive:
        return {}
    merk = (stempel, hashlib.sha256(prive.encode()).hexdigest())
    vorige = _TUSSENSTAND.get(str(v))
    if vorige and vorige[0] == merk:
        return dict(vorige[1])
    waarden = {n: w for n, w in _ontsleutel(v, prive).items() if isinstance(w, str)}
    _TUSSENSTAND[str(v)] = (merk, dict(waarden))
    return waarden


def _pas_tekst_aan(tekst: str, zet_: dict[str, str], weg: list[str]) -> str:
    """De tekst van een leesbare .env met deze namen gezet en weggehaald. Commentaar en de andere regels
    blijven staan. Een naam die er vaker stond, staat er daarna een keer."""
    regels = tekst.splitlines()
    laatste: dict[str, tuple[int, int]] = {}
    vervalt: set[int] = set()
    for naam, _w, _r, _q, begin, eind in _lees_alles(tekst):
        if naam in zet_ or naam in weg:
            if naam in laatste:
                vervalt.update(range(*laatste[naam]))
            laatste[naam] = (begin, eind)
    begint = {b: (n, e) for n, (b, e) in laatste.items()}
    uit: list[str] = []
    i = 0
    while i < len(regels):
        if i in begint:
            naam, eind = begint[i]
            if naam in zet_:
                uit.append(_env_tekst({naam: zet_[naam]}).rstrip("\n"))
            i = eind
            continue
        if i not in vervalt:
            uit.append(regels[i])
        i += 1
    uit += [_env_tekst({n: w}).rstrip("\n") for n, w in zet_.items() if n not in laatste]
    return "\n".join(uit) + "\n" if uit else ""


def zet(map_: Path, zet: dict[str, str] | None = None, weg: list[str] | None = None) -> None:
    """Sleutels zetten en weghalen: lezen, aanpassen en terugschrijven onder een slot, zodat twee
    schrijvers tegelijk elkaars waarde niet kwijtmaken.

    - Staat er een leesbare .env (bestand of verwijzing), dan is die de bron: de wijziging komt daarin, en
      met een hoofdsleutel en automatisch vergrendelen aan ook in de versleutelde versie. Zolang het lid
      niet ja koos, houdt een kopie die niet lukt het opslaan niet tegen.
    - Staat er alleen een versleutelde versie en koos het lid ja, dan wordt die aangepast. De nieuwe versie
      komt pas op zijn plek als hij precies zo terugleest; een leesbaar tussenbestand staat alleen in een
      eigen tijdelijke map (alleen voor jou leesbaar) en is weg voor deze functie terugkeert.
    - Staat er alleen een versleutelde versie en koos het lid niet ja, dan komt eerst de leesbare versie
      terug (zoals het altijd ging) en gaat de wijziging daarin.
    - Staat er niets: een nieuwe map met hoofdsleutel begint op alleen versleuteld; anders een gewone .env.
    Bij een fout een SleutelFout met alleen namen, en is er niets veranderd."""
    nieuw = dict(zet or {})
    weg = [n for n in (weg or []) if n not in nieuw]
    for naam, waarde in nieuw.items():
        if not isinstance(naam, str) or not _ENV_NAAM.match(naam) or naam == "DOTENV_PUBLIC_KEY":
            raise SleutelFout("die naam kan niet: gebruik letters, cijfers en _; er is niets veranderd")
        if not isinstance(waarde, str):
            raise SleutelFout(f"{naam}: de waarde moet tekst zijn; er is niets veranderd", [naam])
        if "\x00" in waarde:
            raise SleutelFout(f"{naam}: deze waarde is niet op te slaan; er is niets veranderd", [naam])
    map_ = Path(map_)
    p = map_ / ".env"
    v = versleuteld_pad(p)
    prive = hoofdsleutel()
    geen_sleutel = SleutelFout("je sleutels staan versleuteld en de hoofdsleutel staat niet op deze computer; "
                               "er is niets veranderd")
    try:
        map_.mkdir(parents=True, exist_ok=True)
        with _slot(p):
            # De keuze staat bij de Mainframe-map, ook als dit een klantmap of project daaronder is.
            hoofd = mainframe_wortel(map_)
            if _zelfde_pad(hoofd, map_) and not p.is_file() and not v.exists() and not p.is_symlink():
                begin_als_nieuw(map_)
            alleen = valt_onder_keuze(p, hoofd) and vergrendelen_aan(hoofd)
            if not p.is_file() and v.exists() and not alleen:
                if not prive:
                    raise geen_sleutel
                _herstel_een(p, v, prive, map_)
            versleutelen = bool(prive) and vergrendelen_aan(hoofd)
            if p.is_file() or not alleen:
                doel = _echt(p) if p.is_file() else p
                tekst = doel.read_text(encoding="utf-8") if p.is_file() else ""
                na_tekst = _pas_tekst_aan(tekst, nieuw, weg)
                na = parse(na_tekst)
                anders = sorted([n for n in nieuw if na.get(n) != nieuw[n]] + [n for n in weg if n in na])
                if anders:
                    raise SleutelFout(f"{', '.join(anders)}: niet op te slaan zoals bedoeld; er is niets veranderd",
                                      anders)
                if versleutelen:
                    na.pop("DOTENV_PUBLIC_KEY", None)
                    samen = na                    # de kopie is een afdruk van de leesbare versie
                    if alleen:                    # ja gekozen: wat alleen versleuteld stond, blijft
                        try:
                            bestaand = _ontsleutel(v, prive) if v.exists() else {}
                        except SleutelFout:
                            bestaand = None       # past niet bij deze hoofdsleutel: de leesbare versie blijft de bron
                        samen = None
                        if bestaand is not None:
                            samen = _voeg_samen(bestaand, na)
                            samen.update(nieuw)   # wat nu gezet wordt telt altijd, ook een bewust lege waarde
                            for n in weg:
                                samen.pop(n, None)
                    if samen is not None and alleen:
                        _schrijf_versleuteld(v, samen, prive)     # ja gekozen: eerst bewijzen, dan schrijven
                _schrijf_veilig(doel, na_tekst.encode("utf-8"))
                _alleen_ik(doel)
                if versleutelen and not alleen:
                    # De leesbare versie blijft de bron; de kopie loopt mee als dat kan. Lukt dat niet (een
                    # waarde die niet te versleutelen is, dotenvx start niet), dan is de sleutel toch
                    # opgeslagen, zoals het altijd ging; `bijwerken` en `status` melden het daarna.
                    try:
                        _schrijf_versleuteld(v, samen, prive)
                    except SleutelFout:
                        pass
            else:
                if not prive:
                    raise geen_sleutel
                waarden = _ontsleutel(v, prive) if v.exists() else {}
                waarden.update(nieuw)
                for n in weg:
                    waarden.pop(n, None)
                _schrijf_versleuteld(v, waarden, prive)
                gitignore_openzetten(map_)
    except (OSError, UnicodeDecodeError) as fout:
        raise SleutelFout(f"schrijven lukte niet ({type(fout).__name__}); er is niets veranderd") from None
    finally:
        _TUSSENSTAND.clear()


_SCHILLEN = {"sh", "bash", "zsh", "dash", "fish", "ksh", "cmd", "powershell", "pwsh"}
_DOLLAR_NAAM = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)")


def draai(map_: Path, commando: list[str]) -> int:
    """Draait het commando met de sleutels in zijn omgeving. Het bestand is de bron: een naam die al in de
    omgeving stond, wint niet. Geeft de exitcode van het commando terug en print zelf nooit een waarde.

    Staat in een argument letterlijk $NAAM of ${NAAM} van een sleutel uit het bestand (tussen enkele
    aanhalingstekens getypt, anders heeft je eigen terminal hem al leeg ingevuld), dan vult dit hem in.
    Niet als het commando zelf een shell is: die leest de naam uit zijn omgeving."""
    if not commando:
        print("Gebruik: mainframe_sleutels.py draai [map] -- <commando ...>", file=sys.stderr)
        return 2
    waarden = lees(map_)
    omg = dict(os.environ)
    omg.update(waarden)
    prog = shutil.which(commando[0], path=omg.get("PATH")) or commando[0]
    kaal = Path(commando[0]).name.lower()
    kaal = kaal[:-4] if kaal.endswith(".exe") else kaal
    args = list(commando[1:])
    if kaal not in _SCHILLEN:
        args = [_DOLLAR_NAAM.sub(lambda m: waarden.get(m.group(1) or m.group(2), m.group(0)), a) for a in args]
    try:
        return subprocess.call([prog, *args], env=omg)
    except KeyboardInterrupt:
        return 130
    except OSError:
        print(f"Kan {commando[0]} niet starten.", file=sys.stderr)
        return 127


def _vingerafdruk(map_: Path, naam: str) -> str | None:
    """Een hash van de waarde, om te zien of hij veranderde. Nooit de waarde zelf."""
    try:
        waarde = lees(map_).get(naam)
    except (SleutelFout, OSError, UnicodeDecodeError):
        return None
    return hashlib.sha256(waarde.encode("utf-8")).hexdigest() if waarde else None


def heeft(map_: Path, naam: str) -> bool:
    return _vingerafdruk(map_, naam) is not None


def _app_adres(map_: Path) -> tuple[str | None, str]:
    """Het adres van Mainframe OS: start hem zo nodig (zelfde als /app, zonder browser)."""
    script = Path(__file__).with_name("mainframe_app.py")
    if not script.exists():
        return None, ""
    try:
        r = subprocess.run([sys.executable, str(script), "start", "--geen-browser", "--map", str(map_)],
                           capture_output=True, text=True, timeout=600, **_geen_venster())
    except (OSError, subprocess.TimeoutExpired):
        return None, ""
    regels = (r.stdout or "").splitlines()
    url = next((x.split("=", 1)[1].strip() for x in reversed(regels) if x.startswith("MAINFRAME_URL=")), None)
    plek = next((x.split("=", 1)[1].strip() for x in regels if x.startswith("MAINFRAME_PLEK=")), "hier")
    return url, plek


def invullen(map_: Path, naam: str, dienst: str = "", wacht_s: int = 900) -> int:
    """Opent het invulvenster in Mainframe OS en wacht tot de sleutel er staat. Print nooit de waarde."""
    if not NAAM_PATROON.match(naam):
        print("Die naam kan niet. Gebruik hoofdletters, cijfers en _, bijvoorbeeld PLUGANDPAY_TOKEN.")
        return 2
    # Eerst de hoofdsleutel (Bart, 25 nov 2026: "ik wil pas dat zo'n verbinding gemaakt kan worden als de
    # hoofdsleutel aanwezig is en niet anders").
    if not hoofdsleutel():
        print("GEEN_HOOFDSLEUTEL=ja")
        print("Maak eerst je hoofdsleutel: Mainframe OS, Instellingen, Sleutels, Hoofdsleutel maken. "
              "Op een nieuwe computer: Instellingen, Sleutels, Installeer op een nieuwe computer. Daarna kan dit.")
        return 5
    url, plek = _app_adres(map_)
    if not url:
        print("MAINFRAME_OS=niet_gestart")
        print("Mainframe OS start niet. Typ /app en probeer het daarna opnieuw.")
        return 1
    from urllib.parse import quote
    adres = f"{url.rstrip('/')}/verbindingen?sleutel={quote(naam)}" + (f"&dienst={quote(dienst)}" if dienst else "")
    print(f"INVULLEN_URL={adres}")
    if plek == "elders":
        print("MAINFRAME_PLEK=elders")
        print("Je Mainframe draait op een andere computer. Open de link daar en vul de sleutel in.")
        return 3
    voor = _vingerafdruk(map_, naam)
    try:
        import webbrowser
        webbrowser.open(adres)
    except Exception:  # noqa: BLE001 - geen browser: de link staat hierboven
        pass
    print("Het invulvenster staat open in Mainframe OS. Ik wacht tot je op Opslaan klikt.", flush=True)
    eind = time.time() + wacht_s
    while time.time() < eind:
        time.sleep(2)
        na = _vingerafdruk(map_, naam)
        if na and na != voor:
            time.sleep(3)  # zolang er nog een leesbare versie is, werkt de app de versleutelde daarna bij
            v = versleuteld_pad(map_ / ".env")
            gelukt = vergrendelen_aan(map_) and v.exists() and v.stat().st_mtime >= time.time() - 60
            print(f"OPGESLAGEN={naam}")
            print("VERGRENDELD=" + ("ja" if gelukt else "nee" if vergrendelen_aan(map_) else "uit"))
            return 0
    print("NIET_OPGESLAGEN")
    print("Er is geen sleutel opgeslagen. Typ /sleutel opnieuw als je verder wilt.")
    return 4


def status(map_: Path) -> dict:
    """Hoe het ervoor staat, zonder waarden.

    klaar: er is een bewaarde hoofdsleutel, die opent elke versleutelde versie, en elk sleutelbestand heeft
    een versleutelde versie. Koos het lid ja, dan hoort daar ook bij dat er van wat onder die keuze valt geen
    leesbare versie meer staat. Koos het lid niet (of nee), dan blijft de leesbare versie gewoon staan en
    telt dat niet tegen klaar."""
    leesbaar = kandidaten(map_)
    versl = versleutelde(map_)
    prive = hoofdsleutel()
    aan = vergrendelen_aan(map_)
    gekozen = keuze_alleen_versleuteld(map_)
    bases = sorted(set(leesbaar) | {_basis(v) for v in versl})
    met_versleuteld = [b for b in bases if versleuteld_pad(b).exists()]
    alleen = [b for b in bases if b not in set(leesbaar)]
    buiten = [p for p in leesbaar if p.is_symlink()]
    nog_leesbaar = [p for p in leesbaar if valt_onder_keuze(p, map_)] if aan else []
    klopt = None
    if prive and versl:
        try:
            for v in versl:
                _ontsleutel(v, prive)
            klopt = True
        except (SleutelFout, OSError):
            klopt = False
    klaar = bool(prive) and is_bewaard() and bases != [] and len(met_versleuteld) == len(bases) \
        and klopt is not False and not nog_leesbaar
    return {"vergrendelen": aan, "keuze": gekozen, "hoofdsleutel": bool(prive), "bewaard": is_bewaard(),
            "bestanden": len(bases),
            "heeft_versleuteld": bool(versl),
            "versleuteld": len(met_versleuteld), "alleen_versleuteld": len(alleen),
            "leesbaar": len(nog_leesbaar), "buiten_de_map": len(buiten), "klopt": klopt,
            "windows": is_windows(), "klaar": klaar or (bool(prive) and is_bewaard() and not bases)}


def mainframe_map(arg: str | None) -> Path:
    if arg:
        return Path(arg).expanduser().resolve()
    # Het script staat zelf in <map>/overig/scripts: dat is de map waar het lid in werkt (1 dec 2026: op een
    # computer met ook een testinstallatie wees staat.json naar die test, en zei /sleutel "nee" bij een
    # sleutel die er net in stond).
    hier = Path(__file__).resolve()
    if hier.parent.name == "scripts" and hier.parent.parent.name == "overig":
        return hier.parents[2]
    try:
        staat = json.loads((THUIS / ".mainframe-installer" / "staat.json").read_text(encoding="utf-8"))
        if staat.get("map"):
            return Path(staat["map"]).expanduser()
    except (OSError, ValueError):
        pass
    for kandidaat in (THUIS / "Mainframe", THUIS / "Mainframe-2", Path.cwd()):
        if (kandidaat / ".env").exists() or (kandidaat / (".env" + ACHTERVOEGSEL)).exists() \
                or (kandidaat / "CLAUDE.md").exists():
            return kandidaat
    return Path.cwd()


# ---------- de wizard in de browser ----------

WIZARD_HTML = r"""<!doctype html>
<html lang="nl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sleutels veilig</title>
<style>
:root{--bg:#0a0e17;--vlak:#121826;--rand:rgba(255,255,255,.1);--tekst:#f3f5f9;--zacht:#9aa4b6;--stil:#687286;--oranje:#ff5a2e;--groen:#3ecf8e;
--sans:ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif}
*{box-sizing:border-box}body{margin:0;min-height:100vh;color:var(--tekst);font:400 16px/1.55 var(--sans);
background:radial-gradient(900px 520px at 50% -140px,rgba(255,90,46,.10),transparent 70%),var(--bg)}
main{max-width:560px;margin:0 auto;padding:7vh 20px 60px}h1{margin:0 0 10px;font-size:32px;line-height:1.15;font-weight:600;letter-spacing:-.02em}
p{margin:0 0 14px;color:var(--zacht)}b{color:var(--tekst)}.kaart{padding:18px;border-radius:14px;background:var(--vlak);border:1px solid var(--rand);margin:18px 0}
.knop{display:inline-flex;align-items:center;justify-content:center;min-height:46px;padding:0 22px;border:0;border-radius:12px;
background:linear-gradient(180deg,#ff5a2e,#e0431f);color:#fff;font:600 15.5px var(--sans);cursor:pointer;margin:6px 8px 0 0}
.knop.licht{background:var(--vlak);border:1px solid var(--rand);color:var(--tekst);font-weight:500}.knop:disabled{opacity:.4;cursor:default}
.sleutel{font:15px/1.5 ui-monospace,Menlo,Consolas,monospace;word-break:break-all;padding:14px;border-radius:10px;background:#0d1320;border:1px solid var(--rand);color:var(--tekst);user-select:all}
label.vink{display:flex;gap:10px;align-items:flex-start;margin:16px 0 4px;color:var(--tekst);cursor:pointer}label.vink input{width:20px;height:20px;margin-top:2px}
input[type=password],input[type=text]{width:100%;height:46px;padding:0 14px;border-radius:10px;border:1px solid var(--rand);background:#0d1320;color:var(--tekst);font:15px ui-monospace,Menlo,Consolas,monospace}
ul{margin:8px 0 0;padding-left:20px;color:var(--zacht)}li{margin:4px 0}.fout{color:#ff8a70;margin-top:12px}.goed{color:var(--groen)}[hidden]{display:none!important}
</style></head><body><main>
<section id="s-start"><h1>Je sleutels veilig</h1>
<p>In je Mainframe staan sleutels: de codes waarmee je Mainframe namens jou bij je mail, agenda en andere programma's mag. Deze wizard maakt ze onleesbaar voor iedereen die je hoofdsleutel niet heeft.</p>
<div class="kaart"><p style="margin:0"><b>Is dit de eerste computer waarop je dit doet?</b></p>
<button class="knop" id="eerste">Ja, maak mijn hoofdsleutel</button>
<button class="knop licht" id="volgende">Nee, ik heb al een hoofdsleutel</button></div></section>

<section id="s-sleutel" hidden><h1>Dit is je hoofdsleutel</h1>
<p>Je ziet hem <b>maar een keer</b>. Bewaar hem nu, dan kan je er altijd bij.</p>
<div class="sleutel" id="sleutel"></div>
<button class="knop" id="kopieer">Kopieer</button>
<div class="kaart"><p style="margin:0"><b>Waar bewaar je hem?</b></p>
<ul><li>In je wachtwoordmanager, zoals NordPass, 1Password of Bitwarden. Maak een nieuw item met de naam <b>Mainframe-hoofdsleutel</b> en plak hem erin.</li>
<li>Of schrijf hem op papier en leg dat op een veilige plek, bijvoorbeeld in een kluis.</li></ul>
<p style="margin:12px 0 0">Zet hem niet in een gesprek met je AI, niet in een mail en niet in een notitie-app zonder wachtwoord.</p></div>
<label class="vink"><input type="checkbox" id="bewaard"> <span>Ik heb mijn hoofdsleutel bewaard</span></label>
<button class="knop" id="verder" disabled>Verder</button></section>

<section id="s-plak" hidden><h1>Plak je hoofdsleutel</h1>
<p>Dezelfde hoofdsleutel als op je eerste computer. Je vindt hem in je wachtwoordmanager onder <b>Mainframe-hoofdsleutel</b>.</p>
<input type="password" id="plak" autocomplete="off" placeholder="64 tekens">
<button class="knop" id="plakverder">Verder</button><div class="fout" id="plakfout"></div></section>

<section id="s-bezig" hidden><h1>Bezig...</h1><p>Je sleutels worden versleuteld en gecontroleerd. Dit duurt meestal minder dan een minuut.</p></section>

<section id="s-klaar" hidden><h1 class="goed">Klaar</h1><p id="klaartekst"></p>
<div class="kaart"><ul id="lijst"></ul></div><p>Je kunt dit venster sluiten. Je Mainframe werkt gewoon zoals altijd.</p></section>

<section id="s-fout" hidden><h1>Dat lukte niet</h1><p class="fout" id="fouttekst"></p><p>Er is niets veranderd aan je bestanden. Probeer het opnieuw, of vraag het in de community.</p>
<button class="knop licht" onclick="location.reload()">Opnieuw</button></section>
</main><script>
const T=location.pathname.split("/")[1];const api=(p,b)=>fetch("/"+T+"/api/"+p,{method:b?"POST":"GET",headers:{"Content-Type":"application/json"},body:b?JSON.stringify(b):undefined}).then(r=>r.json());
const toon=id=>document.querySelectorAll("section").forEach(s=>s.hidden=s.id!==id);
const fout=t=>{document.getElementById("fouttekst").textContent=t;toon("s-fout")};
async function beveilig(){toon("s-bezig");const r=await api("beveilig",{});if(r.fout)return fout(r.fout);
const l=document.getElementById("lijst");l.innerHTML="";for(const [k,v] of Object.entries(r.bestanden)){const li=document.createElement("li");li.textContent=k+": "+v;l.appendChild(li)}
document.getElementById("klaartekst").textContent=r.keuze===true?"Je sleutels staan nu alleen nog versleuteld in je Mainframe-map.":"Je sleutels hebben nu een versleutelde versie. Je leesbare bestand met sleutels staat er nog, precies zoals het stond. Wil je dat ook weg, kies dan in Mainframe OS bij Instellingen, Sleutels voor Vergrendel mijn codes.";toon("s-klaar")}
async function sleutelScherm(){const r=await api("sleutel");if(r.fout)return fout(r.fout);document.getElementById("sleutel").textContent=r.sleutel;toon("s-sleutel")}
document.getElementById("eerste").onclick=async()=>{const r=await api("maak",{});if(r.fout)return fout(r.fout);sleutelScherm()};
document.getElementById("volgende").onclick=()=>toon("s-plak");
document.getElementById("kopieer").onclick=async e=>{try{await navigator.clipboard.writeText(document.getElementById("sleutel").textContent)}catch(_){}e.target.textContent="Gekopieerd";setTimeout(()=>e.target.textContent="Kopieer",1800)};
document.getElementById("bewaard").onchange=e=>document.getElementById("verder").disabled=!e.target.checked;
document.getElementById("verder").onclick=async()=>{await api("bewaard",{});document.getElementById("sleutel").textContent="";beveilig()};
document.getElementById("plakverder").onclick=async()=>{const v=document.getElementById("plak").value;const r=await api("plak",{sleutel:v});
if(r.fout){document.getElementById("plakfout").textContent=r.fout;return}document.getElementById("plak").value="";beveilig()};
api("status").then(s=>{if(s.hoofdsleutel&&s.bewaard)beveilig();else if(s.hoofdsleutel)sleutelScherm();else if(s.heeft_versleuteld)toon("s-plak");});
</script></body></html>"""


def wizard(map_: Path, open_browser: bool = True, poort: int = 0) -> int:
    """Een kleine pagina op deze computer (127.0.0.1) die de stappen met je doorloopt."""
    import http.server
    import threading
    import webbrowser

    token = secrets.token_urlsafe(16)
    klaar = threading.Event()

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _stuur(self, code: int, body: bytes, soort: str = "application/json") -> None:
            self.send_response(code)
            self.send_header("Content-Type", soort)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _json(self, data: dict) -> None:
            self._stuur(200, json.dumps(data).encode())

        def _pad(self) -> str | None:
            delen = self.path.split("?")[0].strip("/").split("/")
            if not delen or delen[0] != token:
                return None
            return "/".join(delen[1:])

        def do_GET(self):
            pad = self._pad()
            if pad is None:
                return self._stuur(404, b"niet gevonden", "text/plain")
            if pad == "":
                return self._stuur(200, WIZARD_HTML.encode(), "text/html; charset=utf-8")
            if pad == "api/status":
                return self._json(status(map_))
            if pad == "api/sleutel":
                # Alleen zolang hij nog niet als bewaard is aangevinkt.
                if is_bewaard():
                    return self._json({"fout": "je hoofdsleutel is al bewaard en wordt niet nog eens getoond"})
                return self._json({"sleutel": hoofdsleutel() or ""})
            self._stuur(404, b"niet gevonden", "text/plain")

        def do_POST(self):
            pad = self._pad()
            if pad is None or self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                return self._stuur(404, b"niet gevonden", "text/plain")
            lengte = min(int(self.headers.get("Content-Length") or 0), 10000)
            try:
                invoer = json.loads(self.rfile.read(lengte) or b"{}")
            except ValueError:
                invoer = {}
            try:
                if pad == "api/maak":
                    maak_hoofdsleutel()
                    return self._json({"ok": True})
                if pad == "api/bewaard":
                    bevestig_bewaard()
                    return self._json({"ok": True})
                if pad == "api/plak":
                    return self._json({"ok": zet_hoofdsleutel(str(invoer.get("sleutel", "")), map_)})
                if pad == "api/beveilig":
                    bestanden = beveilig(map_)
                    klaar.set()
                    return self._json({"bestanden": bestanden, "windows": is_windows(),
                                       "vergrendelen": vergrendelen_aan(map_),
                                       "keuze": keuze_alleen_versleuteld(map_)})
            except SleutelFout as fout:
                return self._json({"fout": str(fout)})
            self._stuur(404, b"niet gevonden", "text/plain")

    server = http.server.ThreadingHTTPServer(("127.0.0.1", poort), Handler)
    url = f"http://127.0.0.1:{server.server_address[1]}/{token}/"
    print(f"De wizard staat open in je browser. Lukt dat niet, open dan: {url}", flush=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    if open_browser:
        webbrowser.open(url)
    # Na afloop nog even blijven, zodat de pagina het resultaat kan tonen; anders na een half uur stoppen.
    klaar.wait(timeout=1800)
    time.sleep(5)
    server.shutdown()
    st = status(map_)
    print("Klaar: je sleutels zijn veilig." if st["klaar"] else "De wizard is gestopt; nog niet alles is klaar.")
    return 0 if st["klaar"] else 1


def main(argv: list[str]) -> int:
    actie = argv[1] if len(argv) > 1 else "status"
    if actie == "draai":
        # Alles na -- is het commando van de gebruiker; daar blijven we af.
        if "--" not in argv:
            print("Gebruik: mainframe_sleutels.py draai [map] -- <commando ...>", file=sys.stderr)
            return 2
        streep = argv.index("--")
        voor = argv[2:streep]
        try:
            return draai(mainframe_map(voor[0] if voor else None), argv[streep + 1:])
        except (SleutelFout, OSError, UnicodeDecodeError) as fout:
            print(f"Je sleutels zijn niet te lezen: {_kort(fout)}", file=sys.stderr)
            return 1
    if actie == "map-keuze":
        # map-keuze <pad> ja|nee [map]: een ander sleutelbestand versleutelen of leesbaar laten (JSON).
        rest = argv[2:]
        if len(rest) < 2 or rest[1] not in ("ja", "nee"):
            print(json.dumps({"ok": False, "fout": "gebruik: map-keuze <pad> ja|nee [map]"}))
            return 2
        try:
            uit = map_keuze(mainframe_map(rest[2] if len(rest) > 2 else None), rest[0], rest[1] == "ja")
        except Exception as fout:  # noqa: BLE001 - altijd JSON, nooit een waarde
            uit = {"ok": False, "fout": f"dat lukte niet ({_kort(fout)})"}
        print(json.dumps(uit, indent=1))
        return 0 if uit.get("ok") else 1
    if actie == "kies":
        # kies ja|nee [map] [--ook pad ...]: de keuze van het lid vastleggen en uitvoeren (JSON, zonder waarden).
        rest = argv[2:]
        ook = []
        if "--ook" in rest:
            i = rest.index("--ook")
            rest, ook = rest[:i], [a for a in rest[i + 1:] if a != "--ook"]
        if not rest or rest[0] not in ("ja", "nee"):
            print(json.dumps({"ok": False, "fout": "gebruik: kies ja|nee [map] [--ook pad ...]"}))
            return 2
        try:
            uit = kies(mainframe_map(rest[1] if len(rest) > 1 else None), rest[0] == "ja", ook)
        except Exception as fout:  # noqa: BLE001 - altijd JSON, nooit een waarde
            uit = {"ok": False, "fout": f"dat lukte niet ({_kort(fout)})"}
        print(json.dumps(uit, indent=1))
        return 0 if uit.get("ok") else 1
    dienst = ""
    if "--dienst" in argv:
        i = argv.index("--dienst")
        dienst = argv[i + 1] if i + 1 < len(argv) else ""
        argv = argv[:i] + argv[i + 2:]
    if actie in ("heeft", "invullen"):
        naam = argv[2] if len(argv) > 2 else ""
        map_ = mainframe_map(argv[3] if len(argv) > 3 else None)
        if actie == "heeft":
            print("ja" if NAAM_PATROON.match(naam) and heeft(map_, naam) else "nee")
            return 0
        return invullen(map_, naam, dienst)
    rest = [a for a in argv[2:] if not a.startswith("--")]
    map_ = mainframe_map(rest[0] if rest else None)
    try:
        # Voor Mainframe OS (Instellingen, Sleutels), 25 nov 2026. Alles als JSON; een sleutel gaat nooit via de
        # opdrachtregel (plak leest hem van stdin), zodat hij niet in een proceslijst of logboek komt.
        if actie == "maak":
            maak_hoofdsleutel()
            print(json.dumps({"ok": True, "bewaard": is_bewaard()}))
            return 0
        if actie == "toon":
            if "--ja" not in argv:
                print(json.dumps({"fout": "alleen met --ja"}))
                return 2
            print(json.dumps({"sleutel": hoofdsleutel() or ""}))
            return 0
        if actie == "bewaard":
            bevestig_bewaard()
            print(json.dumps({"ok": True, "bestanden": beveilig(map_)}))
            return 0
        if actie == "plak":
            sleutel = sys.stdin.readline()
            zet_hoofdsleutel(sleutel, map_)
            print(json.dumps({"ok": True, "bestanden": beveilig(map_)}))
            return 0
        if actie == "aan":
            print(json.dumps(zet_aan(map_)))
            return 0
        if actie == "uit":
            uit = zet_uit(map_)
            print(json.dumps(uit))
            return 1 if uit.get("fout") else 0
        if actie == "lees-json":
            # Alleen voor Mainframe OS. Alle waarden als JSON; de blokkade weigert dit in een gesprek.
            try:
                waarden = lees(map_)
            except SleutelFout:
                raise
            except Exception as fout:  # noqa: BLE001 - Mainframe OS krijgt altijd JSON, nooit een traceback
                print(json.dumps({"fout": f"je sleutels zijn niet te lezen ({type(fout).__name__})"}))
                return 1
            sys.stdout.write(json.dumps(waarden) + "\n")
            return 0
        if actie == "zet-json":
            try:
                invoer = json.loads(sys.stdin.buffer.read().decode("utf-8-sig") or "{}")
                nieuw, weg = invoer.get("zet") or {}, invoer.get("weg") or []
                if not isinstance(nieuw, dict) or not isinstance(weg, list):
                    raise ValueError
            except (ValueError, AttributeError, UnicodeDecodeError):
                print(json.dumps({"fout": 'verwacht {"zet": {...}, "weg": [...]} op de invoer; er is niets veranderd'}))
                return 1
            try:
                zet(map_, nieuw, [str(n) for n in weg])
            except SleutelFout:
                raise
            except Exception as fout:  # noqa: BLE001 - Mainframe OS krijgt altijd JSON, nooit een traceback
                print(json.dumps({"fout": f"opslaan lukte niet ({type(fout).__name__})"}))
                return 1
            print(json.dumps({"ok": True}))
            return 0
        if actie == "keuze":
            print(json.dumps(keuze(map_), indent=1))
            return 0
        if actie == "overzetten":
            uit = overzetten(map_)
            print(json.dumps(uit, indent=1))
            return 0 if uit.get("ok") else 1
        if actie == "status":
            print(json.dumps(status(map_), indent=1))
        elif actie == "bijwerken":
            uit = bijwerken(map_, deze_wint="--deze-computer-wint" in argv)
            if any(v.startswith("niet gedaan") for v in uit.values()):
                print("Sleutels: niet alles kon worden bijgewerkt: " + ", ".join(f"{k} ({v})" for k, v in uit.items()))
            elif any("andere computer" in v for v in uit.values()):
                print("Sleutels: " + ", ".join(f"{k} ({v})" for k, v in uit.items() if "andere computer" in v))
        elif actie == "terug":
            for k, v in terug(map_).items():
                print(f"{v}: {k}")
        elif actie == "wizard":
            return wizard(map_, open_browser="--geen-browser" not in argv)
        else:
            print(__doc__)
            return 2
    except SleutelFout as fout:
        if actie in ("maak", "toon", "bewaard", "plak", "aan", "uit", "lees-json", "zet-json", "overzetten", "keuze"):
            print(json.dumps({"fout": str(fout)}))
        else:
            print(f"Niets veranderd: {fout}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
