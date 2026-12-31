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

Eigen sleutel per computer (10 dec 2026; ontwerp: projecten/mainframe-os/docs/eigen-sleutel-per-computer/).
Elke computer krijgt een eigen sleutelpaar (`~/.config/mainframe/computer-sleutel`); de sleutelbestanden staan per
computer versleuteld in `.mainframe/kluis/<id>/`, plus een keer voor de herstelcode. Een nieuwe computer krijgt
pas iets na een ja op een computer die al werkt, of met de herstelcode. De gedeelde `.env.versleuteld` blijft
gewoon bijgewerkt zolang er een hoofdsleutel is, zodat een computer op de vorige versie blijft werken; de
hoofdsleutel gaat pas weg met `afronden --ja`. Alles JSON, nooit een sleutelwaarde:

    python3 mainframe_sleutels.py computers [map]    # deze computer, de vertrouwde computers, wie wacht, de overstap
    python3 mainframe_sleutels.py ronde [map]        # wat van andere computers binnenkwam verwerken (ook in bijwerken)
    python3 mainframe_sleutels.py nieuwe-computer [map]
                                                     # deze computer meldt zich aan; geeft de code om te vergelijken
    python3 mainframe_sleutels.py goedkeuren <id> <code> [map]
                                                     # ja op een nieuwe computer, met de code die die computer toont
    python3 mainframe_sleutels.py intrekken <id> [map] --ja
                                                     # computer kwijt: nieuwe kring, nieuwe herstelcode (alleen voor de app)
    python3 mainframe_sleutels.py reset [map] --ja   # deze computer een nieuw sleutelpaar
    python3 mainframe_sleutels.py herstelcode-nieuw [map] --ja
                                                     # een nieuwe herstelcode (alleen voor de app)
    python3 mainframe_sleutels.py herstelcode-bewaard [map]
    python3 mainframe_sleutels.py herstelcode [map]  # stdin: de herstelcode; deze computer doet dan mee
    python3 mainframe_sleutels.py afronden [map] --ja
                                                     # de overstap af: de hoofdsleutel weg, na bewijs en een terugrol-proef
    python3 mainframe_sleutels.py schijf             # staat de schijfversleuteling aan (aan, uit of onbekend)

Een koppeling die een sleutel op deze computer zet, kan pas als er een hoofdsleutel is (Bart, 25 nov 2026):
`invullen` stopt zonder hoofdsleutel met exitcode 5 en GEEN_HOOFDSLEUTEL=ja.

Start dotenvx niet (Smart App Control op Windows 11 blokkeerde hem op 14 dec 2026 bij een lid, WinError 4551), dan
leest dit script je sleutels zelf uit de versleutelde versie, in gewoon Python. Alleen lezen; opslaan blijft via
dotenvx. Zie het blok "lezen zonder dotenvx".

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
# Eigen sleutel per computer (10 dec 2026): staat dit, dan werken de functies hieronder op het bestand van deze
# computer in .mainframe/kluis met de sleutel van deze computer. {"wortel": Path, "id": str, "prive": str}
_KANAAL: dict | None = None

# Twee schakelaars (14 dec 2026, b118): de proef met twee computers liet zien dat deze functies nog niet klaar
# zijn (twee eigen kringen tegelijk, afronden te vroeg, drie bestanden bij een botsing). Uit = precies zoals b117:
# de gedeelde hoofdsleutel en het gewone gelijkhouden van de app. Er is geen code weg; weer aan = True zetten,
# samen met de schakelaars in de app (src/lib/sleutel-functies.ts) en de installer (wizard/stappen.py).
#
# - EIGEN_SLEUTEL_PER_COMPUTER: elke computer zijn eigen sleutel, herstelcode, ja op een andere computer,
#   intrekken, resetten, afronden. Uit: geen eigen sleutel, geen kring, geen vertrouwd.json. Een computer die al
#   alleen met zijn eigen sleutel werkt (geen hoofdsleutel meer), blijft zijn sleutels gewoon lezen.
# - METEEN_NAAR_ALLE_COMPUTERS: na Opslaan meteen online, bevestigen wat binnenkwam, en per computer of hij er
#   staat. Werkt alleen met een eigen sleutel per computer, dus ook uit.
EIGEN_SLEUTEL_PER_COMPUTER = False
METEEN_NAAR_ALLE_COMPUTERS = False
KOMT_LATER = ("Dit komt later. Je sleutels werken zoals altijd met je hoofdsleutel, en je computers blijven "
              "gelijk zoals je gewend bent. Er is niets veranderd")


def _eis_eigen_sleutel_aan() -> None:
    """Weigert (SleutelFout) als eigen sleutel per computer uit staat. Leest de schakelaar bij elke aanroep, zodat
    een test hem aan kan zetten."""
    if not EIGEN_SLEUTEL_PER_COMPUTER:
        raise SleutelFout(KOMT_LATER)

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
        programma = dotenvx()
    except DotenvxStartNiet:
        raise
    except (SleutelFout, OSError, StopIteration, KeyError, tarfile.TarError, zipfile.BadZipFile) as fout:
        # Niet te downloaden, geen versie voor deze computer, of niet neer te zetten: dotenvx is er niet.
        raise DotenvxStartNiet(str(fout) if isinstance(fout, SleutelFout)
                               else f"dotenvx start niet: {type(fout).__name__}") from None
    try:
        # Op Windows zonder eigen venster: start de app (pythonw, geen console) dit script, dan opende
        # elke gelezen sleutel anders een zwart Terminal-venster (vier meldingen, 7 tot 10 dec 2026).
        # dotenvx schrijft altijd UTF-8. Zonder encoding las Windows dat als cp1252: een waarde met een e met
        # accent of een euroteken kwam anders terug, en opslaan werd geweigerd (gemeten 10 dec 2026, Windows-VM).
        r = subprocess.run([programma, *args, *(DOTENVX_VLAGGEN if vlaggen else [])],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
                           env=omg, **_geen_venster())
    except (OSError, subprocess.SubprocessError) as fout:
        raise DotenvxStartNiet(f"dotenvx start niet: {type(fout).__name__}{_windows_reden(fout)}") from None
    if r.returncode != 0:
        # dotenvx noemt in een fout alleen namen, nooit waarden.
        raise SleutelFout(f"dotenvx {args[0]} lukte niet: {r.stderr.strip()[:200]}")
    return r.stdout


# ---------- lezen zonder dotenvx (15 dec 2026) ----------
#
# WAAROM. Sinds 14 december 2026 blokkeert Smart App Control op Windows 11 bij een lid dotenvx.exe (WinError
# 4551: "Een toepassingsbeheerbeleid heeft dit bestand geblokkeerd"). Elke script vond daarna zijn sleutels niet
# meer: mainframe_env gaf "dotenvx start niet" en "Geen sleutels gevonden". Eerder blokkeerde Smart App Control
# al Git Bash bij een ander lid (3 dec 2026). Een programma dat Windows weigert, krijgen we niet aan de praat;
# de sleutels lezen kan ook zonder.
#
# WAT. Start dotenvx niet (niet te vinden, niet te downloaden, of geblokkeerd), dan ontsleutelt dit script de
# versleutelde versie zelf, precies zoals dotenvx dat doet. Alleen LEZEN valt terug: lees() en wat daarop leunt
# (lees-json voor de app, heeft, draai, mainframe_env). Alles wat iets schrijft, terugzet of vergelijkt (zet,
# terug, uit, herstel, bijwerken, versleutelen, afronden) roept _ontsleutel zonder terugval aan en stopt dan zoals
# voorheen met "dotenvx start niet", zonder iets te veranderen. Schrijven blijft dus via dotenvx, want daar is dotenvx de tweede lezer die controleert dat een nieuwe versleutelde
# versie precies teruggeeft wat erin ging; zonder die controle schrijven we liever niets dan iets dat op een
# andere computer anders terugkomt.
#
# HET FORMAAT (dotenvx 2.33.0 met @dotenvx/primitives en eciesjs, nagemeten met echte dotenvx-bestanden):
#   NAAM=encrypted:<base64>, en base64 is: tijdelijke openbare sleutel (65 bytes, 04||X||Y op secp256k1),
#   nonce (16 bytes), GCM-tag (16 bytes), versleutelde tekst. Sleutel voor AES-256-GCM =
#   HKDF-SHA256(tijdelijke openbare sleutel || gedeeld punt (65 bytes, ongecomprimeerd), zonder salt en info).
#   Na het ontsleutelen doet `dotenvx get` nog een ding: tussen dubbele aanhalingstekens of zonder
#   aanhalingstekens wordt \$ een $ (en zou een losse $NAAM worden ingevuld); tussen enkele blijft alles letterlijk.
#   Dit script schrijft elke $ buiten enkele aanhalingstekens als \$ (_regel_voor_dotenvx), en de versie van voor
#   23 nov 2026 zette een $ altijd tussen enkele. Een losse $NAAM, ${...} of $(...) buiten enkele aanhalingstekens
#   komt dus niet uit dit script; zo'n naam laten we hier weg (nooit iets uitvoeren of raden) en melden we.
#
# Alleen de standaardbibliotheek: secp256k1 en HKDF in gewoon Python, AES-GCM met het pakket cryptography als
# dat er is (sneller en breed nagekeken) en anders in gewoon Python. Zo werkt het ook bij een lid zonder extra
# pakketten, en een pakket met een eigen .pyd kan Smart App Control net zo goed blokkeren.


class DotenvxStartNiet(SleutelFout):
    """dotenvx is er niet of start niet (geblokkeerd door Windows, niet te downloaden). Lezen kan dan zonder."""


# Een keer per proces: start dotenvx niet, dan niet bij elke sleutel opnieuw proberen (een download die niet
# lukt, kan minuten duren). Schrijven probeert het wel elke keer, dat heeft dotenvx echt nodig.
_ZONDER_DOTENVX: list[str] = []
# Namen die zonder dotenvx niet precies te lezen waren (een losse $NAAM buiten enkele aanhalingstekens). Nooit
# een waarde; mainframe_env meldt ze.
OVERGESLAGEN_ZONDER_DOTENVX: set[str] = set()


def _windows_reden(fout: BaseException) -> str:
    """Een uitleg bij een Windows-foutnummer, zonder iets uit de foutmelding zelf (daar staat het pad in)."""
    nummer = getattr(fout, "winerror", None)
    if nummer == 4551:
        return " (WinError 4551: Windows blokkeert dotenvx, Smart App Control)"
    return f" (WinError {nummer})" if isinstance(nummer, int) else ""


_SECP_P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
_SECP_N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
_SECP_G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
           0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)


def _jac_dubbel(p):
    x, y, z = p
    if not y:
        return 0, 1, 0
    p_ = _SECP_P
    yy = y * y % p_
    s = 4 * x * yy % p_
    m = 3 * x * x % p_                       # a = 0 op secp256k1
    x3 = (m * m - 2 * s) % p_
    return x3, (m * (s - x3) - 8 * yy * yy) % p_, 2 * y * z % p_


def _jac_plus(p, q):
    if not p[2]:
        return q
    if not q[2]:
        return p
    p_ = _SECP_P
    x1, y1, z1 = p
    x2, y2, z2 = q
    z1z1, z2z2 = z1 * z1 % p_, z2 * z2 % p_
    u1, u2 = x1 * z2z2 % p_, x2 * z1z1 % p_
    s1, s2 = y1 * z2 * z2z2 % p_, y2 * z1 * z1z1 % p_
    if u1 == u2:
        return _jac_dubbel(p) if s1 == s2 else (0, 1, 0)
    h, r = (u2 - u1) % p_, (s2 - s1) % p_
    hh = h * h % p_
    hhh = h * hh % p_
    v = u1 * hh % p_
    x3 = (r * r - hhh - 2 * v) % p_
    return x3, (r * (v - x3) - s1 * hhh) % p_, h * z1 * z2 % p_


def _maal(k: int, punt: tuple[int, int]) -> tuple[int, int]:
    """k keer een punt op secp256k1. Alleen voor je eigen sleutel op je eigen computer; geen geheimen van anderen."""
    uit, extra = (0, 1, 0), (punt[0], punt[1], 1)
    while k:
        if k & 1:
            uit = _jac_plus(uit, extra)
        extra = _jac_dubbel(extra)
        k >>= 1
    x, y, z = uit
    if not z:
        raise SleutelFout("de versleutelde versie is niet te lezen")
    zi = pow(z, -1, _SECP_P)
    return x * zi * zi % _SECP_P, y * zi * zi * zi % _SECP_P


def _geheim_getal(prive: str) -> int:
    if not SLEUTELVORM.match((prive or "").strip().lower()):
        raise SleutelFout("de hoofdsleutel heeft niet de vorm van een sleutel (64 tekens 0-9 en a-f)")
    d = int(prive.strip(), 16)
    if not 0 < d < _SECP_N:
        raise SleutelFout("de hoofdsleutel heeft niet de vorm van een sleutel (64 tekens 0-9 en a-f)")
    return d


def publiek_zelf(prive: str) -> str:
    """De openbare sleutel bij een privesleutel, zoals `dotenvx primitives derive` hem geeft (02/03 en X in hex)."""
    x, y = _maal(_geheim_getal(prive), _SECP_G)
    return ("03" if y & 1 else "02") + x.to_bytes(32, "big").hex()


def _hkdf_sha256(sleutelstof: bytes, lengte: int = 32) -> bytes:
    """HKDF (RFC 5869) met SHA-256, zonder salt (dan 32 nullen) en zonder info, zoals eciesjs."""
    prk = hmac.new(b"\x00" * 32, sleutelstof, hashlib.sha256).digest()
    uit, blok, i = b"", b"", 1
    while len(uit) < lengte:
        blok = hmac.new(prk, blok + bytes([i]), hashlib.sha256).digest()
        uit += blok
        i += 1
    return uit[:lengte]


# ---- AES-256-GCM in gewoon Python (alleen als het pakket cryptography er niet is) ----

def _aes_tabellen():
    sbox = [0] * 256
    p = q = 1
    while True:                                  # S-box uit de definitie (FIPS 197), niet overgetikt
        p = p ^ ((p << 1) & 0xFF) ^ (0x1B if p & 0x80 else 0)
        q ^= q << 1
        q ^= q << 2
        q ^= q << 4
        q &= 0xFF
        if q & 0x80:
            q ^= 0x09
        r = q ^ ((q << 1 | q >> 7) & 0xFF) ^ ((q << 2 | q >> 6) & 0xFF) ^ ((q << 3 | q >> 5) & 0xFF) \
            ^ ((q << 4 | q >> 4) & 0xFF)
        sbox[p] = r ^ 0x63
        if p == 1:
            break
    sbox[0] = 0x63
    return sbox


_AES_SBOX: list[int] = []


def _xtime(a: int) -> int:
    a <<= 1
    return (a ^ 0x11B) if a & 0x100 else a


def _aes256_sleutels(sleutel: bytes) -> list[list[int]]:
    if not _AES_SBOX:
        _AES_SBOX.extend(_aes_tabellen())
    s = _AES_SBOX
    w = [list(sleutel[i:i + 4]) for i in range(0, 32, 4)]
    rcon = 1
    for i in range(8, 60):
        t = list(w[i - 1])
        if i % 8 == 0:
            t = [s[t[1]] ^ rcon, s[t[2]], s[t[3]], s[t[0]]]
            rcon = _xtime(rcon)
        elif i % 8 == 4:
            t = [s[b] for b in t]
        w.append([w[i - 8][j] ^ t[j] for j in range(4)])
    return [sum(w[r * 4:r * 4 + 4], []) for r in range(15)]


def _aes_blok(ronde: list[list[int]], blok: bytes) -> bytes:
    s = _AES_SBOX
    st = [b ^ k for b, k in zip(blok, ronde[0])]
    for r in range(1, 15):
        st = [s[b] for b in st]
        st = [st[(i + 4 * (i % 4)) % 16] for i in range(16)]           # ShiftRows (kolom voor kolom)
        if r != 14:
            nieuw = []
            for c in range(4):
                a = st[4 * c:4 * c + 4]
                alles = a[0] ^ a[1] ^ a[2] ^ a[3]
                nieuw += [a[i] ^ alles ^ _xtime(a[i] ^ a[(i + 1) % 4]) for i in range(4)]
            st = nieuw
        st = [b ^ k for b, k in zip(st, ronde[r])]
    return bytes(st)


def _gf_maal(x: int, y: int) -> int:
    r = 0xE1 << 120
    z = 0
    for i in range(127, -1, -1):
        if (y >> i) & 1:
            z ^= x
        x = (x >> 1) ^ r if x & 1 else x >> 1
    return z


def _ghash(h: int, data: bytes) -> int:
    y = 0
    for i in range(0, len(data), 16):
        y = _gf_maal(y ^ int.from_bytes(data[i:i + 16].ljust(16, b"\x00"), "big"), h)
    return y


def _aes_gcm_open_zelf(sleutel: bytes, nonce: bytes, tekst: bytes, tag: bytes) -> bytes | None:
    """AES-256-GCM ontsleutelen (NIST SP 800-38D) met een nonce van elke lengte. None als de tag niet klopt."""
    ronde = _aes256_sleutels(sleutel)
    h = int.from_bytes(_aes_blok(ronde, b"\x00" * 16), "big")
    if len(nonce) == 12:
        j0 = nonce + b"\x00\x00\x00\x01"
    else:
        blok = nonce + b"\x00" * (-len(nonce) % 16) + b"\x00" * 8 + (len(nonce) * 8).to_bytes(8, "big")
        j0 = _ghash(h, blok).to_bytes(16, "big")
    lengtes = (0).to_bytes(8, "big") + (len(tekst) * 8).to_bytes(8, "big")
    s = _ghash(h, tekst + b"\x00" * (-len(tekst) % 16) + lengtes)
    verwacht = bytes(a ^ b for a, b in zip(_aes_blok(ronde, j0), s.to_bytes(16, "big")))
    if not hmac.compare_digest(verwacht, tag):
        return None
    teller = int.from_bytes(j0[12:], "big")
    uit = bytearray()
    for i in range(0, len(tekst), 16):
        teller = (teller + 1) & 0xFFFFFFFF
        stroom = _aes_blok(ronde, j0[:12] + teller.to_bytes(4, "big"))
        uit += bytes(a ^ b for a, b in zip(tekst[i:i + 16], stroom))
    return bytes(uit)


def _aes_gcm_open(sleutel: bytes, nonce: bytes, tekst: bytes, tag: bytes) -> bytes | None:
    try:
        from cryptography.exceptions import InvalidTag
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except Exception:  # noqa: BLE001 - niet geinstalleerd, of zelf geblokkeerd: dan in gewoon Python
        return _aes_gcm_open_zelf(sleutel, nonce, tekst, tag)
    try:
        return AESGCM(sleutel).decrypt(nonce, tekst + tag, None)
    except InvalidTag:
        return None
    except Exception:  # noqa: BLE001 - een oude versie zonder nonce van 16 bytes
        return _aes_gcm_open_zelf(sleutel, nonce, tekst, tag)


def ontsleutel_waarde(waarde: str, prive: str) -> str:
    """Een `encrypted:`-waarde van dotenvx ontsleutelen, zonder dotenvx. SleutelFout zonder waarde erin als het
    niet lukt (verkeerde hoofdsleutel of een kapotte waarde)."""
    import base64
    import binascii
    try:
        data = base64.b64decode(waarde[len("encrypted:"):].strip(), validate=True)
    except (binascii.Error, ValueError):
        raise SleutelFout("de versleutelde versie is niet te lezen") from None
    if len(data) < 65 + 16 + 16 or data[0] != 4:
        raise SleutelFout("de versleutelde versie is niet te lezen")
    x, y = int.from_bytes(data[1:33], "big"), int.from_bytes(data[33:65], "big")
    if not (x < _SECP_P and y < _SECP_P and (y * y - x * x * x - 7) % _SECP_P == 0):
        raise SleutelFout("de versleutelde versie is niet te lezen")
    gx, gy = _maal(_geheim_getal(prive), (x, y))
    gedeeld = b"\x04" + gx.to_bytes(32, "big") + gy.to_bytes(32, "big")
    sleutel = _hkdf_sha256(data[:65] + gedeeld)
    tekst = _aes_gcm_open(sleutel, data[65:81], data[97:], data[81:97])
    if tekst is None:
        raise SleutelFout("deze hoofdsleutel opent je versleutelde sleutels niet; er is niets veranderd")
    try:
        return tekst.decode("utf-8")
    except UnicodeDecodeError:
        raise SleutelFout("de versleutelde versie is niet te lezen") from None


def _ontsleutel_zonder_dotenvx(doel: Path, prive: str) -> dict[str, str]:
    """Wat `dotenvx get -f doel --format json` teruggeeft, zonder dotenvx (zie het blok hierboven)."""
    try:
        tekst = Path(doel).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        raise SleutelFout("de versleutelde versie is niet te lezen") from None
    uit: dict[str, str] = {}
    for naam, (waarde, ruw, q) in _lees(tekst).items():
        if not ruw.startswith("encrypted:"):
            uit[naam] = waarde                  # alleen DOTENV_PUBLIC_KEY staat onversleuteld in deze bestanden
            continue
        open_ = ontsleutel_waarde(ruw, prive)
        if q != "'":
            # dotenvx vult hier nog in; \$ wordt $. Een losse $ (zoals $NAAM, ${...} of $(...)) schrijft dit script
            # nooit zo weg (zie boven): niet raden en zeker niets uitvoeren, die naam laten we weg.
            if "$" in open_.replace("\\$", ""):
                OVERGESLAGEN_ZONDER_DOTENVX.add(naam)
                continue
            open_ = open_.replace("\\$", "$")
        uit[naam] = open_
    return uit


# ---------- hoofdsleutel ----------

def _schrijf_veilig(doel: Path, inhoud: bytes) -> None:
    doel.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=doel.parent, prefix=f".{doel.name}.", suffix=".tmp")
    try:
        if not is_windows():
            os.chmod(tmp, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(inhoud)
            # Eerst echt op de schijf, dan pas de naam wisselen: anders zijn je sleutels na een vastloper of
            # stroomuitval alleen nog nullen (melding 488). Kan een netwerkschijf dit niet, dan toch bewaren.
            f.flush()
            with contextlib.suppress(OSError):
                os.fsync(f.fileno())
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
    """De sleutel waarmee de versleutelde versies hier open gaan. In het eigen kanaal (eigen sleutel per
    computer, 10 dec 2026) is dat de sleutel van deze computer; anders de gedeelde hoofdsleutel."""
    if _KANAAL is not None:
        return _KANAAL["prive"]
    return _hoofdsleutel_bestand()


def _hoofdsleutel_bestand() -> str | None:
    """De gedeelde hoofdsleutel uit ~/.config/mainframe/sleutel, los van het kanaal."""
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
    # Schijf niet versleuteld: toch de gedeelde hoofdsleutel, zoals voor 10 dec 2026 (besluit 10 dec, avond). De
    # sleutels staan dan versleuteld in git; de app meldt rustig dat de schijf aan moet. Staat hij aan, dan doet
    # ronde() de overstap naar een eigen sleutel vanzelf. Alleen de eigen sleutel wacht op de schijf.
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
    if _KANAAL is not None:
        # Eigen sleutel per computer: de sleutel van deze computer hoeft niemand te bewaren (reset kan altijd);
        # wat bewaard moet worden is de herstelcode, en die heeft zijn eigen vinkje (herstel_bewaard).
        return True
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
    """De versleutelde versie van `p`. In het eigen kanaal het bestand van deze computer in .mainframe/kluis,
    anders `.env.versleuteld` ernaast (de gedeelde hoofdsleutel)."""
    if _KANAAL is not None:
        return kluis_pad(_KANAAL["wortel"], _KANAAL["id"], p)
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
    if is_bedrijfsmap(Path(wortel)):     # Enterprise: jouw hoofdsleutel hoort alleen bij wat van jou is
        mappen = [m for m in mappen if m in ("ik", "mijn-projecten")]
    return [m for m in mappen if m not in OVERSLAAN_MAPPEN and not _is_werkmap_kopie(Path(wortel) / m)
            and not (Path(wortel) / m / TEAMSLEUTEL).is_dir()]


# Een gedeelde map in een Enterprise-Mainframe (team, directie, bedrijf) heeft een eigen teamsleutel (23 dec 2026).
# Alles daarover staat in mainframe_teamsleutels.py; hier alleen de deur ernaartoe. De hoofdsleutel van dit lid
# hoort daar niet bij, dus de gewone ronde (bijwerken, versleutelen, terugzetten) slaat zo'n map over (_door).
TEAMSLEUTEL = ".teamsleutel"
TEAMS_BEKEND = "teamsleutels.json"


def is_teammap(map_: Path) -> bool:
    """Heeft deze map een eigen teamsleutel? Te zien aan de map zelf, of deze computer kent hem al."""
    if (Path(map_) / TEAMSLEUTEL).is_dir():
        return True
    try:
        mappen = json.loads((CONFIG / TEAMS_BEKEND).read_text(encoding="utf-8")).get("mappen")
    except (OSError, ValueError, AttributeError):
        return False
    return isinstance(mappen, list) and os.path.realpath(map_) in mappen


_GEDEELD = re.compile(r"^(bedrijf|bedrijfsprojecten|directie|(team|afdeling)(-.+)?)$")


def is_gedeelde_map(map_: Path) -> bool:
    """Een map die collega's ook zien, in een Enterprise-Mainframe."""
    p = Path(os.path.abspath(map_))
    return bool(_GEDEELD.match(p.name)) and is_bedrijfsmap(p.parent)


def _team(map_: Path):
    """mainframe_teamsleutels als dit een gedeelde map met eigen teamsleutel is, anders None."""
    if not is_teammap(map_):
        return None
    hier = str(Path(__file__).resolve().parent)
    if hier not in sys.path:
        sys.path.insert(0, hier)
    # Draait dit als los programma, dan heet het __main__: zonder deze regel laadt Python het twee keer.
    sys.modules.setdefault("mainframe_sleutels", sys.modules[__name__])
    try:
        import mainframe_teamsleutels
    except ImportError:
        raise SleutelFout("het script mainframe_teamsleutels.py ontbreekt (typ /update); er is niets veranderd") from None
    return mainframe_teamsleutels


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
    """Elke versleutelde .env in de map, ook als de leesbare versie (nog) ontbreekt. In het eigen kanaal de
    bestanden van deze computer in .mainframe/kluis die onder deze map vallen."""
    if _KANAAL is not None:
        return [v for v in kluis_bestanden(_KANAAL["wortel"], _KANAAL["id"])
                if _onder(_basis(v), Path(map_))]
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
    eigen = _KANAAL is not None and _is_eigen_kluis(doel)
    alles = dict(waarden)
    laag: dict[str, str] | None = None
    if eigen:
        # De sleutels die niet op elke computer staan (bijvoorbeeld de Hostinger-code) staan in een eigen laag.
        d = vertrouwd(_KANAAL["wortel"])
        apart = beperkte_namen(d)
        laag = {n: w for n, w in waarden.items() if n in apart}
        waarden = {n: w for n, w in waarden.items() if n not in apart}
        if _ik_beperkt(_KANAAL["wortel"], d):
            laag = None                           # die laag schrijven alleen computers zonder uitsluitingen
    inhoud_regel = _inhoud_regel(doel, waarden, publiek) if eigen else None
    if eigen and _al_zo(doel, inhoud_regel):
        # Het bestand van deze computer heeft al precies deze namen en waarden: niet opnieuw versleutelen.
        _schrijf_laag(doel, laag, publiek)
        _verspreid(_basis(doel), alles)
        return
    regels = [VORM_REGEL] + ([inhoud_regel] if inhoud_regel else []) + [f'DOTENV_PUBLIC_KEY="{publiek}"']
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
    # Eigen kanaal: het bestand van deze computer is bijgewerkt, dus ook de andere computers, de herstelcode en
    # (zolang de hoofdsleutel hier staat) de gedeelde .env.versleuteld voor computers op de oude versie.
    if eigen:
        _schrijf_laag(doel, laag, publiek)
        _verspreid(_basis(doel), alles)


def _ontsleutel(doel: Path, prive: str, terugval: bool = False) -> dict[str, str]:
    """Namen en waarden uit een versleuteld bestand. Een kluisbestand (s-...kluis) leest samen met zijn laag
    (b-...kluis, de sleutels die niet op elke computer staan, zie _schrijf_voor); de laag wint.

    terugval=True (alleen lees(), 15 dec 2026): start dotenvx niet, dan zelf ontsleutelen. Alles wat daarna
    iets schrijft, terugzet of vergelijkt, roept dit zonder terugval aan en stopt dan zoals voorheen."""
    uit = _ontsleutel_een(doel, prive, terugval)
    laag = _laag_van(Path(doel))
    if laag is not None and laag.is_file():
        uit.update(_ontsleutel_een(laag, prive, terugval))
    return uit


def _ontsleutel_een(doel: Path, prive: str, terugval: bool = False) -> dict[str, str]:
    uit: dict[str, str] | None = None
    if not (terugval and _ZONDER_DOTENVX):
        # Een eigen lege map voor het sleutelbestand van dotenvx: /dev/null bestaat niet op Windows.
        with tempfile.TemporaryDirectory(prefix="mainframe-sleutels-") as werk:
            try:
                uit = json.loads(_dotenvx(["get", "-f", str(doel), "-fk", str(Path(werk) / ".env.keys"),
                                           "--format", "json"], prive))
            except DotenvxStartNiet as fout:
                if not terugval:
                    raise
                _ZONDER_DOTENVX.append(str(fout))      # lezen kan zonder (15 dec 2026), zie hierboven
            except ValueError:
                raise SleutelFout("de versleutelde versie is niet te lezen") from None
    if uit is None:
        uit = _ontsleutel_zonder_dotenvx(doel, prive)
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


# Bij Enterprise is de Mainframe-map zelf de gedeelde map van het bedrijf (23 dec 2026). Wat de app daar over een
# persoon neerzet, hoort niet bij de collega's: je eigen sleutels, je gesprekken en wat het Mainframe over je weet.
PRIVE_IN_BEDRIJFSMAP = ("/.env*", "/.mainframe/", "/.operator-data/", "/logboek/", "/docs/logs/", "/kennis/over-mij.md",
                        "/kennis/notities.md", "/kennis/notities/", "/kennis/bronnen/", "/kennis/gesprekken/",
                        "/kennis/uit-chatgpt-en-claude.md", "/kennis/grote-bestanden.md",
                        "/kennis/integraties/welke-koppeling.md", "/ik/", "/mijn-projecten/")


def is_bedrijfsmap(map_: Path) -> bool:
    """Is dit de gedeelde hoofdmap van een Enterprise-Mainframe? De aansluiting op het bedrijf staat er dan in."""
    try:
        d = json.loads((Path(map_) / ".mainframe" / "aansluiting.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return False
    return isinstance(d, dict) and bool(d.get("github_org"))


def bedrijfsmap_dicht(map_: Path) -> bool:
    """Houdt in een bedrijfsmap alles wat van een persoon is uit git. In .git/info/exclude, dus alleen op deze
    computer: de gedeelde .gitignore blijft van het bedrijf. True als er iets bijkwam."""
    if not is_bedrijfsmap(map_):
        return False
    exclude = Path(map_) / ".git" / "info" / "exclude"

    def regels() -> list[str]:
        try:
            return exclude.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
    voor = regels()
    for regel in PRIVE_IN_BEDRIJFSMAP:
        _git_exclude(Path(map_), regel)
    # Een oudere app zette hier de versleutelde sleutels open voor git, en dat wint van exclude.
    gi = Path(map_) / ".gitignore"
    try:
        tekst = gi.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        tekst = ""
    schoon = [r for r in tekst.splitlines() if r.strip() not in GITIGNORE_REGELS]
    if len(schoon) != len(tekst.splitlines()):
        _schrijf_veilig(gi, ("\n".join(schoon).rstrip("\n") + "\n").encode())
        return True
    return regels() != voor


def bedrijfsmap_lekt(map_: Path) -> list[str]:
    """Persoonlijke bestanden die in een bedrijfsmap toch met git meegaan, bijvoorbeeld omdat ze er al in stonden.
    /einde kijkt hiernaar voor hij iets deelt."""
    if not is_bedrijfsmap(map_):
        return []
    bedrijfsmap_dicht(map_)
    code, uit, _ = _git(Path(map_), "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--",
                        *(":(top)" + r.strip("/") for r in PRIVE_IN_BEDRIJFSMAP), timeout=60)
    if code != 0:
        raise SleutelFout("kon niet nakijken of er iets persoonlijks in de gedeelde map staat")
    return sorted(p for p in uit.split("\0") if p and not p.endswith((".gitkeep", ".example", ".voorbeeld")))


def gitignore_openzetten(map_: Path) -> bool:
    """Zet de versleutelde versies open voor git; de leesbare .env blijft genegeerd."""
    if is_bedrijfsmap(map_):          # daar zijn dit de sleutels van een persoon in de map van het hele bedrijf
        bedrijfsmap_dicht(map_)
        return False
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
    """Een afdruk van het bestand; bij een kluisbestand met zijn laag erbij (verandert alleen de laag, dan is
    het toch iets nieuws van een andere computer)."""
    h = hashlib.sha256(p.read_bytes())
    laag = _laag_van(Path(p))
    if laag is not None and laag.is_file():
        h.update(b"\0laag\0" + laag.read_bytes())
    return h.hexdigest()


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
    eigen = _basis_van_kluis(v)
    if eigen is not None:
        return eigen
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
    nu = lees(map_, terugval=False)
    erbij = {n: w for n, w in geheim.items() if not nu.get(n)}
    if erbij:
        zet(map_, erbij)
    nu = lees(map_, terugval=False)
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
          alles_melden: bool = False, deze_wint: bool = False, overslaan=frozenset()) -> tuple[dict, dict, list]:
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
        if naam in overslaan:
            continue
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
    uit: dict[str, str] = {}
    prive = hoofdsleutel()
    if prive:
        # De gedeelde .env.versleuteld, precies zoals voor 10 dec 2026: computers op de oude versie blijven werken.
        uit.update(_loop(map_, prive, jong_s=BIJWERKEN_JONG_S, deze_wint=deze_wint)[0])
    # Lukte de gedeelde versie niet (een botsing, een lege .env over een volle versie), dan blijft het eigen
    # bestand van dat sleutelbestand deze ronde staan: anders gaat een halve stand naar de andere computers.
    mis = frozenset(n for n, w in uit.items() if w.startswith("niet gedaan"))
    # Eigen sleutel per computer: de overstap, de kring, en daarna het bestand van deze computer.
    try:
        r = ronde(map_)
    except Exception as fout:  # noqa: BLE001 - de eigen-sleutelronde mag het gewone bijwerken nooit laten vallen
        r = {"stand": "fout"}
        uit["eigen sleutel"] = f"niet gedaan: {_kort(fout)}"
    # Uit het eigen kanaal alleen wat het lid moet weten (een fout of iets van een andere computer); het eigen
    # bestand bijhouden is binnenwerk, net als voor 10 dec 2026 het opnieuw versleutelen zonder melding.
    def meld(naam: str, wat: str) -> None:
        if wat.startswith("niet gedaan") or "andere computer" in wat:
            uit[naam] = wat
    for naam, wat in (r.get("bestanden") or {}).items():
        meld(naam, wat)
    try:
        _bijwerken_eigen(map_, r, uit, mis, deze_wint, meld)
    except Exception as fout:  # noqa: BLE001 - het eigen kanaal mag het gewone bijwerken nooit laten vallen
        uit["eigen sleutel"] = f"niet gedaan: {_kort(fout)}"
    return uit


def _bijwerken_eigen(map_: Path, r: dict, uit: dict[str, str], mis: frozenset, deze_wint: bool, meld) -> None:
    """Het eigen kanaal van bijwerken (eigen sleutel per computer); los zodat een fout hier niets anders raakt."""
    wortel = computer_wortel(map_)
    a = actief(wortel) if r.get("stand") == "actief" else None
    if a:
        with _in_kanaal(wortel, a[0], a[1]):
            for naam, wat in _loop(map_, a[1], jong_s=BIJWERKEN_JONG_S, deze_wint=deze_wint,
                                   overslaan=mis)[0].items():
                meld(naam, wat)
            _splits_eigen(wortel, a[0], a[1])
        # Lukte het verspreiden een keer niet (dotenvx even weg), dan nu alsnog. Wat al precies zo staat, wordt
        # niet opnieuw geschreven (zie _schrijf_voor), dus geen nieuwe versies in git.
        try:
            d = vertrouwd(wortel)
            if d is not None:
                ontvangers = _ontvangers(d, a[0])
                for p, waarden in _alle_basissen(wortel, a[0], a[1]).items():
                    for id_, pub in ontvangers.items():
                        _schrijf_voor(kluis_pad(wortel, id_, p), waarden, pub)
        except (SleutelFout, OSError, UnicodeDecodeError) as fout:
            uit["andere computers"] = f"niet gedaan: {_kort(fout)}"


def _splits_eigen(wortel: Path, id_: str, prive: str) -> None:
    """Een eigen bestand van voor de laag (ronde 3) met een naam erin die niet overal hoort: een keer opnieuw
    schrijven, dan staat die naam in de laag. Alleen op een computer zonder uitsluitingen."""
    d = vertrouwd(wortel)
    if _ik_beperkt(wortel, d):
        return
    apart = beperkte_namen(d)
    for v in kluis_bestanden(wortel, id_):
        with _zonder_kanaal():
            hoofd = _ontsleutel_een(v, prive)
        if apart & set(hoofd):
            with _zonder_kanaal():
                alles = _ontsleutel(v, prive)
            _schrijf_versleuteld(v, alles, prive)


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
_PAKKET_SCRIPTS = {"mainframe_sleutels.py", "mainframe_teamsleutels.py", "mainframe_env.py", "mainframe_app.py", "mainframe_check.py",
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
    except OSError:
        return None
    laag = _laag_van(Path(p))
    if laag is not None:
        with contextlib.suppress(OSError):
            lst = laag.stat()
            return st.st_mtime_ns, st.st_size, lst.st_mtime_ns, lst.st_size
    return st.st_mtime_ns, st.st_size


def lees(map_: Path, terugval: bool = True) -> dict[str, str]:
    """Alle namen en waarden van de sleutels in deze map, in het geheugen.

    Zolang er een leesbare .env is (bestand of verwijzing naar een bestand), is die de bron. Is die er
    niet, dan de versleutelde versie, ontsleuteld met de hoofdsleutel. Anders leeg. Print nooit iets.
    Start dotenvx niet, dan ontsleutelt dit zelf (15 dec 2026); terugval=False voor wie daarna iets
    schrijft of vergelijkt (die stopt dan zoals voorheen met "dotenvx start niet")."""
    team = _team(map_)
    if team is not None:
        return team.lees(Path(map_))
    p = Path(map_) / ".env"
    if p.is_file():
        waarden = parse(p.read_text(encoding="utf-8"))
        waarden.pop("DOTENV_PUBLIC_KEY", None)
        return waarden
    if _KANAAL is None:
        kanaal = _eigen_kanaal(map_, p)
        if kanaal is not None:
            with kanaal:
                return lees(map_, terugval)
    v = versleuteld_pad(p)
    stempel = _stempel(v)
    if stempel is None:
        return {}
    prive = hoofdsleutel()
    if not prive:
        return {}
    merk = (stempel, hashlib.sha256(prive.encode()).hexdigest(), terugval)
    vorige = _TUSSENSTAND.get(str(v))
    if vorige and vorige[0] == merk:
        return dict(vorige[1])
    waarden = {n: w for n, w in _ontsleutel(v, prive, terugval).items() if isinstance(w, str)}
    _TUSSENSTAND[str(v)] = (merk, dict(waarden))
    return waarden


def _weiger_hier(map_: Path, namen: set[str]) -> None:
    """Op een computer met uitsluitingen (een server) geen sleutel zetten of weghalen die daar niet hoort: die
    hoort op je eigen computer, en hier zou hij nooit bij de rest komen."""
    wortel = computer_wortel(map_)
    if not (wortel / VERTROUWD).is_file():
        return
    d = vertrouwd(wortel)
    dc = deze_computer(wortel)
    if not dc:
        return
    mis = sorted(namen & niet_voor(d, dc["id"], wortel)) or \
        (sorted(namen & beperkte_namen(d)) if niet_voor(d, dc["id"], wortel) else [])
    if mis:
        raise SleutelFout(f"{', '.join(mis)} hoort niet op deze computer; zet hem op je eigen computer. "
                          "Er is niets veranderd", mis)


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
    team = _team(map_)
    if team is not None:
        return team.zet(map_, nieuw, weg)
    if is_gedeelde_map(map_):        # anders kwam hij leesbaar in de map, en met /einde op GitHub
        raise SleutelFout("deze gedeelde map heeft nog geen eigen sleutels. Laat je beheerder ze aanzetten in "
                          "Mainframe OS, bij Instellingen, Sleutels van je teams. Er is niets veranderd")
    p = map_ / ".env"
    _weiger_hier(map_, set(nieuw) | set(weg))
    if _KANAAL is None:
        kanaal = _eigen_kanaal(map_, p)
        if kanaal is not None:
            with kanaal:
                return _zet_functie(map_, nieuw, weg)   # de parameter `zet` verbergt de functie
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


_zet_functie = zet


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
            # De app zet hem na Opslaan meteen online (verspreid); hier het overzicht per computer.
            if METEEN_NAAR_ALLE_COMPUTERS:
                with contextlib.suppress(Exception):
                    druk_per_computer(wacht_per_computer(map_, naam, 30))
            return 0
    print("NIET_OPGESLAGEN")
    print("Er is geen sleutel opgeslagen. Typ /sleutel opnieuw als je verder wilt.")
    return 4


# ---------- meteen naar al je computers (10 dec 2026, ronde 3) ----------
# Na Opslaan gaan alleen de sleutelbestanden (versleuteld) meteen online, los van het gewone gelijkhouden dat
# open werk pas na twee minuten rust vastlegt. Elke computer die ze binnenkrijgt, zet een bevestiging in git
# (.mainframe/computers/<id>.ontvangen: per bestand een korte afdruk van de inhoudsregel, nooit een waarde). Zo
# ziet de computer die de sleutel zette per computer of hij er staat.
ONTVANGEN = ".ontvangen"
GIT_SLOT = "mainframe-gelijk.lock"           # zelfde slot als het gelijkhouden van de app (twee-computers.ts)


def _git(wortel: Path, *args: str, timeout: int = 120, rauw: bool = False) -> tuple[int, str, str]:
    """git in deze map. rauw: de uitvoer niet bijknippen (git status --porcelain begint met een spatie)."""
    # GCM_INTERACTIVE=never: op Windows wacht Git Credential Manager anders zonder opgeslagen login op een
    # inlogvenster dat in de achtergrond nooit komt (gemeten 11 dec 2026: hing tot de tijdslimiet). Met een
    # opgeslagen login verandert er niets.
    omg = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
    try:
        r = subprocess.run(["git", "-C", str(wortel), *args], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, env=omg, **_geen_venster())
    except (OSError, subprocess.TimeoutExpired) as fout:
        return 1, "", type(fout).__name__
    uit = r.stdout or ""
    return r.returncode, (uit if rauw else uit.strip()), (r.stderr or "").strip()


def _pid_leeft(pid: int) -> bool:
    """Draait dit proces nog op deze computer? Bij twijfel ja (dan geldt alleen de leeftijd van het slot)."""
    if pid <= 0:
        return False
    if os.name == "nt":
        # Niet os.kill(pid, 0): op Windows is signaal 0 een Ctrl+C.
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.restype = wintypes.HANDLE      # een handle is pointer-breed, niet een int
        k.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        k.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        k.CloseHandle.argtypes = (wintypes.HANDLE,)
        h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return ctypes.get_last_error() != 87  # 87: geen geldig proces; geen toegang (5) betekent: hij bestaat
        try:
            code = wintypes.DWORD()
            if not k.GetExitCodeProcess(h, ctypes.byref(code)):
                return True
            return code.value == 259  # STILL_ACTIVE
        finally:
            k.CloseHandle(h)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


def _slot_verlaten(pad: Path) -> bool:
    """Een slot is verlaten als het ouder is dan drie minuten, of als het proces dat hem zette er niet meer is
    (11 dec 2026: de app werd midden in een ronde gesloten en een sleutel uit de terminal bleef drie minuten
    hangen en ging toen niet online)."""
    if time.time() - pad.stat().st_mtime > 180:
        return True
    try:
        pid = int(pad.read_text(encoding="utf-8").split()[0])
    except (OSError, ValueError, IndexError):
        return False  # net aangemaakt en nog leeg: dat is een levend proces
    return pid != os.getpid() and not _pid_leeft(pid)


@contextlib.contextmanager
def _git_slot(wortel: Path, wacht_s: float = 90):
    """Een slot per git-map, gedeeld met het gelijkhouden van de app: nooit twee keer tegelijk vastleggen,
    samenvoegen of online zetten. Een slot van een proces dat er niet meer is, of ouder dan drie minuten, telt niet."""
    code, gitmap, _ = _git(wortel, "rev-parse", "--git-dir", timeout=20)
    if code != 0:
        raise SleutelFout("dit is geen git-map")
    pad = Path(gitmap) if Path(gitmap).is_absolute() else Path(wortel) / gitmap
    pad = pad / GIT_SLOT
    eind = time.time() + wacht_s
    while True:
        try:
            fd = os.open(str(pad), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.write(fd, f"{os.getpid()} {time.time():.0f}\n".encode())
            os.close(fd)
            break
        except FileExistsError:
            with contextlib.suppress(OSError):
                if _slot_verlaten(pad):
                    pad.unlink()
                    continue
            if time.time() > eind:
                raise SleutelFout("je Mainframe is net bezig met gelijkhouden; het gaat zo vanzelf") from None
            time.sleep(0.3)
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            pad.unlink()


def _wie(wortel: Path) -> list[str]:
    code, naam, _ = _git(wortel, "config", "user.name", timeout=10)
    return [] if code == 0 and naam else ["-c", "user.name=Mainframe", "-c", "user.email=mainframe@lokaal"]


def _bovenstroom(wortel: Path) -> tuple[str, str] | None:
    code, up, _ = _git(wortel, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}", timeout=10)
    if code == 0 and "/" in up:
        return up, up.split("/", 1)[1]
    code, tak, _ = _git(wortel, "rev-parse", "--abbrev-ref", "HEAD", timeout=10)
    if code != 0 or not tak or tak == "HEAD":
        return None
    if _git(wortel, "rev-parse", "--verify", "-q", f"refs/remotes/origin/{tak}", timeout=10)[0] != 0:
        return None
    return f"origin/{tak}", tak


def _andere_computers(wortel: Path) -> list[str]:
    d = vertrouwd(wortel)
    dc = deze_computer(wortel)
    if d is None or not dc:
        return []
    return [i for i in _ontvangers(d, dc["id"]) if i != HERSTEL]


def _sleutel_paden(wortel: Path) -> list[str]:
    """De veranderde of nieuwe sleutelbestanden (alleen versleuteld en openbaar), relatief en met /."""
    code, uit, _ = _git(wortel, "status", "--porcelain", "-z", "--untracked-files=all", "--",
                        KLUIS.as_posix(), COMPUTERS.as_posix(), ":(glob)**/.env.versleuteld", timeout=60, rauw=True)
    if code != 0:
        return []
    paden = []
    delen = uit.split("\0")
    i = 0
    while i < len(delen):
        regel = delen[i]
        i += 1
        if len(regel) < 4:
            continue
        if regel[0] in "RC":
            i += 1                                # het oude pad van een hernoeming volgt
        pad = regel[3:]
        naam = pad.rsplit("/", 1)[-1]
        if pad.startswith(KLUIS.as_posix() + "/") and naam.endswith(".kluis"):
            paden.append(pad)
        elif pad.startswith(COMPUTERS.as_posix() + "/") and (naam.endswith((".pub", ".ingetrokken", ".json"))
                                                             or naam.endswith(ONTVANGEN)):
            paden.append(pad)
        elif naam == ".env.versleuteld":
            paden.append(pad)
    return paden


def zet_online(wortel: Path, bericht: str) -> dict:
    """Leg alleen de sleutelbestanden vast en zet ze online. Ander werk in de map blijft precies staan: dat legt
    het gelijkhouden vast als je ermee stopt. Botst er iets, dan breken we af en doet de gewone ronde het."""
    wortel = Path(wortel)
    if (wortel / "projecten" / "mainframe-os" / "product").exists():
        return {"online": "ontwikkelmap"}         # de broncode van Mainframe OS zelf blijft met rust
    if not (wortel / ".git").exists():
        return {"online": "geen git"}
    with _git_slot(wortel):
        # Loopt er een samenvoeging, rebase of cherry-pick van het lid zelf, of staat HEAD los: niets aanraken.
        code, gitmap, _ = _git(wortel, "rev-parse", "--git-dir", timeout=20)
        gm = Path(gitmap) if Path(gitmap).is_absolute() else wortel / gitmap
        if code != 0 or any((gm / n).exists() for n in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD",
                                                          "rebase-merge", "rebase-apply")):
            return {"online": "later"}
        if _git(wortel, "symbolic-ref", "-q", "HEAD", timeout=10)[0] != 0:
            return {"online": "later"}
        # Met een computer: niets vastleggen (zoals het gelijkhouden van de app met een computer).
        if not _andere_computers(wortel):
            return {"online": "een computer"}
        if _git(wortel, "remote", "get-url", "origin", timeout=10)[0] != 0:
            return {"online": "geen online plek"}
        paden = _sleutel_paden(wortel)
        if paden:
            if _git(wortel, "add", "-A", "--", *paden, timeout=60)[0] != 0:
                return {"online": "niet gelukt", "fout": "vastleggen lukte niet"}
            code, _o, fout = _git(wortel, *_wie(wortel), "commit", "-q", "--no-verify", "-m", bericht, "--only",
                                  "--", *paden, timeout=120)
            if code != 0 and "nothing" not in (_o + fout).lower():
                return {"online": "niet gelukt", "fout": "vastleggen lukte niet"}
        for _poging in range(3):
            if _git(wortel, "fetch", "-q", "origin", timeout=60)[0] != 0:
                return {"online": "niet bereikbaar", "vastgelegd": len(paden)}
            bs = _bovenstroom(wortel)
            if bs is None:
                return {"online": "geen tak online", "vastgelegd": len(paden)}
            up, tak = bs
            achter = _git(wortel, "rev-list", "--count", f"HEAD..{up}", timeout=20)[1]
            if achter not in ("", "0"):
                code, _o, _f = _git(wortel, *_wie(wortel), "merge", "--no-edit", up, timeout=300)
                if code != 0:
                    _git(wortel, "merge", "--abort", timeout=60)   # niets half laten staan; niets te doen = ook goed
                    return {"online": "later", "vastgelegd": len(paden)}
            voor = _git(wortel, "rev-list", "--count", f"{up}..HEAD", timeout=20)[1]
            if voor in ("", "0"):
                return {"online": "klaar", "vastgelegd": len(paden)}
            if _git(wortel, "push", "-q", "origin", f"HEAD:{tak}", timeout=300)[0] == 0:
                _git(wortel, "fetch", "-q", "origin", timeout=60)
                return {"online": "klaar", "vastgelegd": len(paden)}
        return {"online": "later", "vastgelegd": len(paden)}


def _inhoud_afdruk(v: Path) -> str | None:
    try:
        for regel in v.read_text(encoding="utf-8").splitlines():
            if regel.startswith(_INHOUD):
                return hashlib.sha256(regel.encode()).hexdigest()[:16]
    except (OSError, UnicodeDecodeError):
        return None
    return None


def _afdrukken(wortel: Path, id_: str) -> dict[str, str]:
    uit = {}
    try:
        for v in sorted((Path(wortel) / KLUIS / id_).iterdir()):
            if v.name.endswith(".kluis") and v.name[:2] in ("s-", LAAG_BEGIN):
                a = _inhoud_afdruk(v)
                if a:
                    uit[v.name] = a
    except OSError:
        pass
    return uit


def verspreid(map_: Path) -> dict:
    """Na Opslaan: het eigen bestand en dat van elke andere computer bij (bijwerken), en meteen online."""
    if not METEEN_NAAR_ALLE_COMPUTERS:
        return {"ok": True, "online": "uit"}
    wortel = computer_wortel(map_)
    try:
        bijwerken(wortel)
    except Exception:  # noqa: BLE001 - dan gaat online wat er al staat; de gewone ronde doet de rest
        pass
    # Ook deze computer bevestigt zijn eigen nieuwe bestand, in dezelfde versie: anders staat hij op de andere
    # computers als "komt" tot hij zelf weer een ronde doet (gemeten 11 dec 2026).
    with contextlib.suppress(Exception):
        ontvangen(wortel, online=False)
    dc = deze_computer(wortel)
    uit = zet_online(wortel, f"Mainframe: sleutels bijgewerkt op {dc['naam'] if dc else 'deze computer'}")
    return {"ok": True, **uit}


def ontvangen(map_: Path, online: bool = True) -> dict:
    """Op de computer die de sleutels binnenkreeg: bevestigen wat hier staat en te openen is. Alleen als er iets
    veranderde (anders geen nieuwe versie in git)."""
    if not METEEN_NAAR_ALLE_COMPUTERS:
        return {"ok": True, "stand": "geen"}
    wortel = computer_wortel(map_)
    a = actief(wortel)
    if a is None:
        return {"ok": True, "stand": "geen"}
    id_, prive = a
    pad = Path(wortel) / COMPUTERS / f"{id_}{ONTVANGEN}"
    try:
        vorig = json.loads(pad.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        vorig = {}
    alle = _afdrukken(wortel, id_)
    if isinstance(vorig, dict) and vorig.get("alle") == alle:
        return {"ok": True, "stand": "al bevestigd"}      # niets nieuws: niet ontsleutelen
    # Houdt deze computer nog een leesbare versie (bijvoorbeeld een leesbare .env), dan is die de bron: eerst
    # samenvoegen met wat er binnenkwam. Anders heet hij binnen, maar leest de app hem pas bij de volgende
    # ronde, tot tien minuten later (gemeten 11 dec 2026).
    if any((b := _basis_van_kluis(v)) is not None and b.is_file() for v in kluis_bestanden(wortel, id_)):
        with contextlib.suppress(Exception):
            bijwerken(wortel)
        alle = _afdrukken(wortel, id_)
    afdruk = {}
    with _zonder_kanaal():
        for v in kluis_bestanden(wortel, id_):
            try:
                _ontsleutel(v, prive)             # alleen wat hier echt opengaat telt als binnen
            except SleutelFout:
                continue
            for w in (v, _laag_van(v)):
                if w is not None and w.is_file():
                    a_ = _inhoud_afdruk(w)
                    if a_:
                        afdruk[w.name] = a_
    if isinstance(vorig, dict) and vorig.get("bestanden") == afdruk:
        if vorig.get("alle") != alle:                  # alleen de vergelijking bijwerken, geen nieuwe versie online
            _schrijf_json(pad, {**vorig, "alle": alle})
        return {"ok": True, "stand": "al bevestigd"}
    _schrijf_json(pad, {"versie": 1, "id": id_, "bestanden": afdruk, "alle": alle,
                        "op": time.strftime("%Y-%m-%dT%H:%M:%S"), "t": round(time.time(), 3)})
    uit = zet_online(wortel, f"Mainframe: sleutels binnen op {deze_computer(wortel)['naam']}") if online else {}
    return {"ok": True, "stand": "bevestigd", **uit}


def _lees_bevestiging(wortel: Path, id_: str, up: str | None) -> dict | None:
    """De bevestiging van een computer: de nieuwste van wat hier staat en wat online staat."""
    kandidaten = []
    if up:                                        # eerst online: bij gelijke tijd wint die (nieuwer of gelijk)
        code, tekst, _ = _git(wortel, "show", f"{up}:{(COMPUTERS / (id_ + ONTVANGEN)).as_posix()}", timeout=20)
        if code == 0:
            with contextlib.suppress(ValueError):
                kandidaten.append(json.loads(tekst))
    with contextlib.suppress(OSError, ValueError):
        kandidaten.append(json.loads((Path(wortel) / COMPUTERS / f"{id_}{ONTVANGEN}").read_text(encoding="utf-8")))
    kandidaten = [k for k in kandidaten if isinstance(k, dict) and isinstance(k.get("bestanden"), dict)]

    def tijd(k: dict) -> float:
        try:
            return float(k.get("t") or 0)
        except (TypeError, ValueError):
            return 0.0
    return max(kandidaten, key=tijd) if kandidaten else None


def per_computer(map_: Path, naam: str | None = None, ververs: bool = False) -> dict:
    """Per computer: staat er (bevestigd), komt (nog niet bevestigd: staat hij uit, dan zodra hij aan staat),
    bewust-niet (deze naam hoort daar niet), of onbekend (die computer bevestigt nog niets: een oudere versie)."""
    if not METEEN_NAAR_ALLE_COMPUTERS:
        return {"ok": True, "computers": []}
    wortel = computer_wortel(map_)
    d = vertrouwd(wortel)
    dc = deze_computer(wortel)
    if d is None or not dc:
        return {"ok": True, "computers": []}
    if ververs and _git(wortel, "remote", "get-url", "origin", timeout=10)[0] == 0:
        _git(wortel, "fetch", "-q", "origin", timeout=30)
    bs = _bovenstroom(wortel) if (Path(wortel) / ".git").exists() else None
    up = bs[0] if bs else None
    lijst = []
    for id_, w in sorted((d.get("computers") or {}).items()):
        if not isinstance(w, dict) or _is_ingetrokken(d, id_, w.get("pub")):
            continue
        info = _lees_pub(wortel, id_) or {}
        rij = {"id": id_, "naam": str(info.get("naam") or w.get("naam") or id_)[:60], "deze": id_ == dc["id"],
               "server": is_server(d, id_, wortel), "gezien": info.get("gezien")}
        if id_ == dc["id"]:
            rij["stand"] = "deze"
        elif naam and naam in niet_voor(d, id_, wortel):
            rij["stand"] = "bewust-niet"
        else:
            verwacht = _afdrukken(wortel, id_)
            bev = _lees_bevestiging(wortel, id_, up)
            if bev is None:
                rij["stand"] = "onbekend"
            elif all(bev["bestanden"].get(n) == a for n, a in verwacht.items()):
                rij["stand"] = "staat-er"
            else:
                rij["stand"] = "komt"
        lijst.append(rij)
    return {"ok": True, "naam": naam, "computers": lijst}


PER_COMPUTER_TEKST = {"deze": "staat er (deze computer)", "staat-er": "staat er",
                      "komt": "komt zodra hij aan staat", "bewust-niet": "bewust niet (hoort daar niet)",
                      "onbekend": "zegt het nog niet (werk die computer bij)"}


def wacht_per_computer(map_: Path, naam: str | None, wacht_s: int = 30) -> dict:
    """Een paar keer kijken tot elke computer die aan staat hem heeft."""
    eind = time.time() + max(0, wacht_s)
    while True:
        uit = per_computer(map_, naam, ververs=True)
        open_ = [c for c in uit["computers"] if c["stand"] == "komt"]
        if not open_ or time.time() >= eind:
            return uit
        time.sleep(3)


def invoer(map_: Path, naam: str, wacht_s: int = 30) -> int:
    """Een sleutel invullen in je eigen terminal (Orca of VS Code), met verborgen invoer: wat je plakt komt nooit
    in beeld en nooit in een gesprek met je AI. Daarna meteen naar al je computers, met het overzicht per computer.
    Weigert als er geen echte terminal is: dan zou de invoer zichtbaar kunnen worden."""
    if not NAAM_PATROON.match(naam or ""):
        print("Die naam kan niet. Gebruik hoofdletters, cijfers en _, bijvoorbeeld PLUGANDPAY_TOKEN.")
        return 2
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("GEEN_TERMINAL=ja")
        print("Dit werkt alleen in je eigen terminal (in Orca of VS Code), niet in het gesprek met je AI. Er is "
              "niets veranderd.")
        return 3
    import getpass
    try:
        waarde = getpass.getpass(f"Plak je {naam} en druk op Enter (je ziet niets verschijnen): ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nGestopt. Er is niets veranderd.")
        return 4
    if not waarde:
        print("Er is niets ingevuld. Er is niets veranderd.")
        return 4
    try:
        zet(map_, {naam: waarde})
    except SleutelFout as fout:
        print(f"Dat lukte niet: {fout}")
        return 1
    finally:
        waarde = ""
    print(f"OPGESLAGEN={naam}")
    if not METEEN_NAAR_ALLE_COMPUTERS:
        # Uit (b118): je andere computers krijgen hem met het gewone gelijkhouden, zoals in b117.
        return 0
    print("Naar je andere computers...", flush=True)
    v = verspreid(map_)
    if v.get("online") not in ("klaar", "een computer"):
        print(f"ONLINE={v.get('online')}")
    druk_per_computer(wacht_per_computer(map_, naam, wacht_s))
    return 0


def druk_per_computer(uit: dict) -> None:
    for c in uit.get("computers") or []:
        print(f"COMPUTER={c['naam']}: {PER_COMPUTER_TEKST.get(c['stand'], c['stand'])}")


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


# ---------- eigen sleutel per computer (10 december 2026) ----------
#
# Ontwerp: projecten/mainframe-os/docs/eigen-sleutel-per-computer/ONTWERP.md. Kort:
#
# - Elke computer heeft een eigen sleutelpaar. De privesleutel staat in ~/.config/mainframe/computer-sleutel en
#   verlaat die computer nooit. De openbare sleutel staat in git: .mainframe/computers/<id>.pub (id uit
#   .mainframe/deze-computer.json, dezelfde die de app gebruikt).
# - Per sleutelbestand en per ontvanger een versleutelde versie: .mainframe/kluis/<id>/s-<pad>.kluis, en voor de
#   herstelcode .mainframe/kluis/herstel/... Bewust NIET .env.versleuteld.<id>: een computer op de oude versie
#   ziet alles wat met .env. begint als leesbare .env (is_env_naam) en zou het opnieuw versleutelen.
# - Wie ontvanger is, staat in .mainframe/computers/vertrouwd.json, beveiligd met een "kring": een geheim dat
#   alleen versleuteld rondgaat (kluis/<id>/kring.kluis). Een .pub die in git verschijnt krijgt dus niets: pas na
#   een ja op een computer die al vertrouwd is (goedkeuren), met de herstelcode, of tijdens de overstap met de
#   hoofdsleutel (die opent nu toch al alles). Bij intrekken komt er een nieuwe kring en een nieuwe herstelcode.
# - De overstap voegt alleen toe: .env.versleuteld blijft met de hoofdsleutel bijgewerkt zolang die hier staat,
#   zodat een computer op de oude versie gewoon blijft werken. De hoofdsleutel gaat pas weg met `afronden`, na
#   bewijs en een expliciete ja.
#
# Wat dit niet tegenhoudt (eerlijk, staat ook in het ontwerp): de versleuteling bewijst niet wie een bestand
# schreef. Wie in de GitHub-repo van het lid kan schrijven, kan een nieuwe computer bij zijn allereerste
# goedkeuring een valse kring geven, en kan sowieso de scripts in de repo aanpassen. Trek bij een kwijte computer
# dus ook de GitHub-toegang in.

KLUIS = Path(".mainframe") / "kluis"
COMPUTERS = Path(".mainframe") / "computers"
VERTROUWD = COMPUTERS / "vertrouwd.json"
DEZE_COMPUTER = Path(".mainframe") / "deze-computer.json"
HERSTEL = "herstel"
HOOFD = "hoofd"
_ID = re.compile(r"^[A-Za-z0-9_-]{4,64}$")
_PUB = re.compile(r"^0[23][0-9a-f]{64}$")


def _computer_sleutel_pad() -> Path:
    return CONFIG / "computer-sleutel"


def _kringen_pad() -> Path:
    return CONFIG / "kringen.json"


def _onder(p: Path, map_: Path) -> bool:
    try:
        Path(os.path.abspath(p)).relative_to(Path(os.path.abspath(map_)))
        return True
    except ValueError:
        return False


def kluis_pad(wortel: Path, ontvanger: str, p: Path) -> Path:
    """Waar de versie van `p` voor `ontvanger` staat. De naam begint met s- en eindigt op .kluis: geen enkel
    programma (ook de oude versie van dit script niet) ziet hem als .env."""
    from urllib.parse import quote
    wortel = Path(os.path.abspath(wortel))
    try:
        rel = Path(os.path.abspath(p)).relative_to(wortel).as_posix()
    except ValueError:
        raise SleutelFout("dit sleutelbestand ligt buiten je Mainframe-map") from None
    return wortel / KLUIS / ontvanger / ("s-" + quote(rel, safe="") + ".kluis")


def _basis_van_kluis(v: Path) -> Path | None:
    from urllib.parse import unquote
    v = Path(os.path.abspath(v))
    if not (v.name.startswith("s-") and v.name.endswith(".kluis")) or len(v.parents) < 4 \
            or v.parents[1].name != "kluis" or v.parents[2].name != ".mainframe":
        return None
    rel = unquote(v.name[2:-len(".kluis")])
    if not rel or ".." in Path(rel).parts or Path(rel).is_absolute():
        return None
    return v.parents[3] / rel


def kluis_bestanden(wortel: Path, ontvanger: str) -> list[Path]:
    d = Path(wortel) / KLUIS / ontvanger
    try:
        return sorted(q for q in d.iterdir() if _basis_van_kluis(q) is not None and q.is_file())
    except OSError:
        return []


def _is_eigen_kluis(doel: Path) -> bool:
    k = _KANAAL
    return k is not None and _zelfde_pad(Path(doel).parent, Path(k["wortel"]) / KLUIS / k["id"]) \
        and _basis_van_kluis(Path(doel)) is not None


@contextlib.contextmanager
def _in_kanaal(wortel: Path, id_: str, prive: str):
    global _KANAAL
    vorige = _KANAAL
    _KANAAL = {"wortel": Path(os.path.abspath(wortel)), "id": id_, "prive": prive}
    try:
        yield
    finally:
        _KANAAL = vorige
        _TUSSENSTAND.clear()


@contextlib.contextmanager
def _zonder_kanaal():
    global _KANAAL
    vorige = _KANAAL
    _KANAAL = None
    try:
        yield
    finally:
        _KANAAL = vorige


def computer_wortel(map_: Path) -> Path:
    """De Mainframe-map boven deze map: de eerste met .mainframe (ook voor een klantmap eronder)."""
    d = Path(os.path.abspath(map_))
    for kandidaat in [d, *d.parents][:12]:
        if (kandidaat / ".mainframe").is_dir():
            return kandidaat
    return d


# ---- schijfcontrole (10 dec 2026): zonder versleutelde schijf geen eigen sleutelpaar ----

SCHIJF_UITLEG = {
    "darwin": ("Je schijf is niet versleuteld. Zet FileVault aan, dan kan niemand je sleutels van de schijf "
               "halen als je laptop wegraakt.", "x-apple.systempreferences:com.apple.preference.security?FileVault"),
    "windows": ("Je schijf is niet versleuteld. Zet BitLocker of Apparaatversleuteling aan, dan kan niemand je "
                "sleutels van de schijf halen als je laptop wegraakt.", "ms-settings:deviceencryption"),
    "linux": ("We konden niet zien of je schijf versleuteld is. Gebruik je Linux, kies dan bij de installatie "
              "voor een versleutelde schijf (LUKS).", ""),
}


def schijf() -> dict:
    """Staat de schijfversleuteling aan? stand: aan, uit of onbekend. Zonder beheerrechten. Alleen bij een zekere
    "uit" blokkeert de rest; onbekend geeft een waarschuwing. MAINFRAME_SCHIJF zet de uitkomst voor tests."""
    systeem = "windows" if is_windows() else ("darwin" if sys.platform == "darwin" else "linux")
    stand = "onbekend"
    eigen = os.environ.get("MAINFRAME_SCHIJF", "").strip().lower()
    if eigen in ("aan", "uit", "onbekend"):
        stand = eigen
    else:
        try:
            if systeem == "darwin":
                r = subprocess.run(["fdesetup", "status"], capture_output=True, text=True, timeout=15, **_geen_venster())
                tekst = r.stdout.lower()
                stand = "aan" if "filevault is on" in tekst else "uit" if "filevault is off" in tekst else "onbekend"
            elif systeem == "windows":
                # De shell geeft de BitLocker-stand van C: zonder beheerrechten (1 = aan, 2 = uit, 3 = bezig).
                r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                                    "(New-Object -ComObject Shell.Application).NameSpace('C:')."
                                    "Self.ExtendedProperty('System.Volume.BitLockerProtection')"],
                                   capture_output=True, text=True, timeout=30, **_geen_venster())
                w = r.stdout.strip()
                stand = "aan" if w in ("1", "3", "5") else "uit" if w == "2" else "onbekend"
                if stand == "onbekend":
                    r = subprocess.run(["manage-bde", "-status", "C:"], capture_output=True, text=True,
                                       timeout=30, **_geen_venster())
                    t = r.stdout.lower()
                    stand = "aan" if "protection on" in t or "beveiliging ingeschakeld" in t else \
                        "uit" if "protection off" in t or "beveiliging uitgeschakeld" in t else "onbekend"
            else:
                r = subprocess.run(["lsblk", "-o", "TYPE"], capture_output=True, text=True, timeout=15, **_geen_venster())
                # Een crypt-laag gezien = aan. Niet gezien bewijst geen "uit" (thuismap apart versleuteld,
                # een virtuele machine): dan onbekend, dus waarschuwen en niet blokkeren.
                stand = "aan" if r.returncode == 0 and "crypt" in r.stdout.split() else "onbekend"
        except (OSError, subprocess.SubprocessError):
            stand = "onbekend"
    uitleg, link = SCHIJF_UITLEG[systeem]
    return {"stand": stand, "systeem": systeem, "uitleg": "" if stand == "aan" else uitleg, "link": link}


SCHIJF_UIT = ("Je schijf is niet versleuteld, dus krijgt deze computer nog geen eigen sleutel. Zet eerst de "
              "schijfversleuteling aan (FileVault op een Mac, BitLocker op Windows). Er is niets veranderd.")


def _eis_schijf() -> None:
    if schijf()["stand"] == "uit":
        raise SleutelFout(SCHIJF_UIT)


# ---- deze computer ----

def _git_exclude(wortel: Path, regel: str) -> None:
    """Een regel in .git/info/exclude: bestanden die alleen bij deze computer horen gaan nooit online."""
    info = Path(wortel) / ".git" / "info"
    if not (Path(wortel) / ".git").is_dir():
        return
    try:
        pad = info / "exclude"
        tekst = pad.read_text(encoding="utf-8") if pad.exists() else ""
        if regel not in tekst.splitlines():
            info.mkdir(parents=True, exist_ok=True)
            pad.write_text((tekst.rstrip("\n") + "\n" if tekst.strip() else "") + regel + "\n", encoding="utf-8")
    except OSError:
        pass


def deze_computer(wortel: Path, maak: bool = False) -> dict | None:
    """{id, naam} van deze computer, uit .mainframe/deze-computer.json (zelfde bestand als de app). Met maak=True
    wordt hij aangemaakt zoals de app het doet (en uit git gehouden)."""
    pad = Path(wortel) / DEZE_COMPUTER
    try:
        d = json.loads(pad.read_text(encoding="utf-8"))
        if isinstance(d, dict) and isinstance(d.get("id"), str) and _ID.match(d["id"]) and d["id"] != HERSTEL \
                and d["id"] != HOOFD:
            # Dit bestand hoort nooit in git. Kwam hij toch mee van een andere computer (een map zonder de regel
            # in .git/info/exclude), dan wint de eigen sleutel: die verhuist nooit mee.
            _git_exclude(wortel, "/.mainframe/deze-computer.json")
            eigen = _id_van_eigen_sleutel(wortel)
            if eigen and eigen[0] != d["id"]:
                d.update(id=eigen[0], naam=eigen[1] or d.get("naam"))
                try:
                    tmp = pad.with_name(pad.name + f".{os.getpid()}.tmp")
                    tmp.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8")
                    os.replace(tmp, pad)
                except OSError:
                    pass
            return {"id": d["id"], "naam": str(d.get("naam") or platform.node() or "computer")[:60]}
    except (OSError, ValueError):
        pass
    if not maak:
        return None
    d = {"versie": 1, "id": secrets.token_hex(6), "naam": (platform.node() or "computer")[:60],
         "tweeComputers": False, "sinds": time.strftime("%Y-%m-%dT%H:%M:%S")}
    _git_exclude(wortel, "/.mainframe/deze-computer.json")
    pad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pad.with_name(pad.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, pad)
    return {"id": d["id"], "naam": d["naam"]}


def _id_van_eigen_sleutel(wortel: Path) -> tuple[str, str] | None:
    """(id, naam) van de computer waarvan de openbare sleutel bij de eigen privesleutel hoort, of None. Een
    ingetrokken computer telt niet. Zonder eigen sleutel: None, zonder dotenvx aan te roepen."""
    prive = eigen_sleutel()
    map_ = Path(wortel) / COMPUTERS
    if not prive or not map_.is_dir():
        return None
    try:
        pub = _publiek(prive)
    except (SleutelFout, OSError):
        return None
    for f in sorted(map_.glob("*.pub")):
        id_ = f.name[:-4]
        if not _ID.match(id_) or id_ in (HERSTEL, HOOFD) or (map_ / f"{id_}.ingetrokken").exists():
            continue
        try:
            w = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(w, dict) and w.get("pub") == pub:
            return id_, str(w.get("naam") or "")[:60]
    return None


def eigen_sleutel() -> str | None:
    try:
        for regel in _computer_sleutel_pad().read_text(encoding="utf-8").splitlines():
            regel = regel.strip()
            if SLEUTELVORM.match(regel):
                return regel
    except OSError:
        return None
    return None


_PUBLIEK: dict[str, str] = {}


def _publiek(prive: str) -> str:
    """De openbare sleutel bij een privesleutel. Een keer per proces per sleutel: dotenvx starten kost tijd."""
    if prive in _PUBLIEK:
        return _PUBLIEK[prive]
    try:
        pub = _dotenvx(["primitives", "derive", prive], vlaggen=False).strip().strip('"')
    except DotenvxStartNiet:
        pub = publiek_zelf(prive)                      # dotenvx start niet (15 dec 2026): zelf uitrekenen
    if not _PUB.match(pub):
        raise SleutelFout("dotenvx gaf geen geldige openbare sleutel terug")
    _PUBLIEK[prive] = pub
    return pub


def code_van(pub: str) -> str:
    """De korte code die je op beide computers ziet bij het goedkeuren: zo keur je de goede computer goed."""
    h = hashlib.sha256(pub.encode()).hexdigest()[:8].upper()
    return f"{h[:4]}-{h[4:]}"


def _maak_eigen_sleutel(schijf_eis: bool = True) -> str:
    """Een nieuw sleutelpaar voor deze computer. Bestaat er al een, dan blijft die."""
    if schijf_eis:
        _eis_schijf()
    bestaand = eigen_sleutel()
    if bestaand:
        return bestaand
    prive = secrets.token_hex(32)
    _publiek(prive)
    CONFIG.mkdir(parents=True, exist_ok=True)
    _alleen_ik(CONFIG)
    _schrijf_veilig(_computer_sleutel_pad(), (prive + "\n").encode())
    return prive


def _pub_pad(wortel: Path, id_: str) -> Path:
    return Path(wortel) / COMPUTERS / f"{id_}.pub"


def _lees_pub(wortel: Path, id_: str) -> dict | None:
    try:
        d = json.loads(_pub_pad(wortel, id_).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict) or d.get("id") != id_ or not isinstance(d.get("pub"), str) or not _PUB.match(d["pub"]):
        return None
    return d


def _schrijf_json(pad: Path, d: dict) -> None:
    pad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pad.with_name(pad.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(d, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, pad)


def _bewijs_hoofd(hoofd: str, tekst: str) -> str:
    return hmac.new(hoofd.encode(), ("mainframe|" + tekst).encode(), hashlib.sha256).hexdigest()


def _publiceer_pub(wortel: Path, dc: dict, prive: str, gezien: bool = False) -> dict:
    """Zet .mainframe/computers/<id>.pub neer (of werkt hem bij). Met de hoofdsleutel op deze computer komt er
    een bewijs bij: daarmee laat de overstap deze computer zonder klik toe."""
    pub = _publiek(prive)
    vorig = _lees_pub(wortel, dc["id"]) or {}
    d = {"versie": 1, "id": dc["id"], "naam": dc["naam"], "pub": pub, "code": code_van(pub),
         "sinds": vorig.get("sinds") if vorig.get("pub") == pub else time.strftime("%Y-%m-%d"),
         "gezien": time.strftime("%Y-%m-%d") if gezien else vorig.get("gezien") or time.strftime("%Y-%m-%d")}
    soort = dc.get("soort") or vorig.get("soort")
    if soort == "server":
        d["soort"] = "server"
    hoofd = _hoofdsleutel_bestand()
    if hoofd:
        d["bewijs"] = _bewijs_hoofd(hoofd, f"lid|{dc['id']}|{pub}")
    if {k: vorig.get(k) for k in d} != d:
        _schrijf_json(_pub_pad(wortel, dc["id"]), d)
    return d


# ---- de kring en de lijst van vertrouwde computers ----

def _lees_kringen() -> dict:
    try:
        d = json.loads(_kringen_pad().read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def kring(wortel: Path) -> str | None:
    w = _lees_kringen().get(str(Path(os.path.abspath(wortel))))
    return w if isinstance(w, str) and SLEUTELVORM.match(w) else None


def _zet_kring(wortel: Path, waarde: str | None) -> None:
    d = _lees_kringen()
    sleutel = str(Path(os.path.abspath(wortel)))
    if waarde is None:
        d.pop(sleutel, None)
    else:
        d[sleutel] = waarde
    CONFIG.mkdir(parents=True, exist_ok=True)
    _schrijf_veilig(_kringen_pad(), json.dumps(d).encode())


def _mac(k: str, d: dict) -> str:
    inhoud = json.dumps({n: w for n, w in d.items() if n != "mac"}, sort_keys=True, separators=(",", ":"))
    return hmac.new(bytes.fromhex(k), inhoud.encode(), hashlib.sha256).hexdigest()


def _lees_vertrouwd_ruw(wortel: Path) -> dict | None:
    try:
        d = json.loads((Path(wortel) / VERTROUWD).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict) or not isinstance(d.get("computers"), dict):
        return None
    return d


def _schrijf_vertrouwd(wortel: Path, d: dict, k: str) -> None:
    d = dict(d, versie=1)
    d["mac"] = _mac(k, d)
    _schrijf_json(Path(wortel) / VERTROUWD, d)


def _kring_bestand(wortel: Path, ontvanger: str) -> Path:
    return Path(wortel) / KLUIS / ontvanger / "kring.kluis"


def _lees_kring_bestand(wortel: Path, ontvanger: str, prive: str) -> tuple[str, str] | None:
    """(kring, bewijs) uit het kringbestand voor deze ontvanger, of None."""
    pad = _kring_bestand(wortel, ontvanger)
    if not pad.is_file():
        return None
    try:
        with _zonder_kanaal():
            w = _ontsleutel(pad, prive)
    except SleutelFout:
        return None
    k, b = w.get("MAINFRAME_KRING"), w.get("MAINFRAME_BEWIJS")
    if isinstance(k, str) and SLEUTELVORM.match(k) and isinstance(b, str):
        return k, b
    return None


def vertrouwd(wortel: Path) -> dict | None:
    """De lijst vertrouwde computers, alleen als hij klopt met de kring van deze computer. Is de kring intussen
    vernieuwd (na intrekken), dan neemt deze computer de nieuwe over als die met de oude is bewezen."""
    d = _lees_vertrouwd_ruw(wortel)
    k = kring(wortel)
    if d is None or k is None:
        return None
    if hmac.compare_digest(str(d.get("mac", "")), _mac(k, d)):
        return d
    dc, prive = deze_computer(wortel), eigen_sleutel()
    if dc and prive:
        nieuw = _lees_kring_bestand(wortel, dc["id"], prive)
        if nieuw and nieuw[0] != k and hmac.compare_digest(nieuw[1], "oud:" + _bewijs_hoofd(k, "kring|" + nieuw[0])) \
                and hmac.compare_digest(str(d.get("mac", "")), _mac(nieuw[0], d)):
            _zet_kring(wortel, nieuw[0])
            return d
    return None


def _is_ingetrokken(d: dict, id_: str, pub: str | None = None) -> bool:
    for x in d.get("ingetrokken") or []:
        if isinstance(x, dict) and (x.get("id") == id_ or (pub and x.get("pub") == pub)):
            return True
    return False


def _ontvangers(d: dict, zelf: str | None) -> dict[str, str]:
    """id -> openbare sleutel van iedereen die sleutels krijgt (zonder deze computer), plus de herstelcode."""
    uit = {}
    for id_, w in (d.get("computers") or {}).items():
        pub = w.get("pub") if isinstance(w, dict) else None
        if id_ != zelf and isinstance(pub, str) and _PUB.match(pub) and _ID.match(id_) \
                and not _is_ingetrokken(d, id_, pub):
            uit[id_] = pub
    h = d.get("herstel")
    if isinstance(h, str) and _PUB.match(h):
        uit[HERSTEL] = h
    return uit


# ---- sleutels die bewust niet op elke computer staan (10 dec 2026, ronde 3) ----
# De Hostinger-code gaat nooit naar een server: daarmee kun je de server wissen of bijkopen. Per computer kan het
# lid er namen bij zetten (`niet-hier`). Die namen staan bij elke ontvanger in een eigen laag (b-...kluis) die
# alleen computers zonder uitsluitingen schrijven.
NOOIT_NAAR_SERVER = frozenset({"HOSTINGER_API_TOKEN", "HOSTINGER_API_KEY"})
LAAG_BEGIN = "b-"


def _laag_van(doel: Path) -> Path | None:
    """De laag naast een kluisbestand (s-x.kluis -> b-x.kluis), of None als dit geen kluisbestand is."""
    if not (doel.name.startswith("s-") and doel.name.endswith(".kluis")) or len(doel.parents) < 4 \
            or doel.parents[1].name != "kluis" or doel.parents[2].name != ".mainframe":
        return None
    return doel.with_name(LAAG_BEGIN + doel.name[2:])


def _namen(lijst) -> set[str]:
    return {n for n in (lijst if isinstance(lijst, list) else []) if isinstance(n, str) and _ENV_NAAM.match(n)}


def is_server(d: dict | None, id_: str, wortel: Path | None = None) -> bool:
    """Een server: zo goedgekeurd, of zo aangemeld door de installatie op de server zelf."""
    w = ((d or {}).get("computers") or {}).get(id_)
    if isinstance(w, dict) and w.get("soort") == "server":
        return True
    if wortel is not None and _ID.match(id_ or ""):
        return (_lees_pub(wortel, id_) or {}).get("soort") == "server"
    return False


def niet_voor(d: dict | None, id_: str, wortel: Path | None = None) -> frozenset[str]:
    """De namen die deze computer bewust niet krijgt. De herstelcode krijgt alles."""
    if not id_ or id_.startswith(HERSTEL) or id_ == HOOFD:
        return frozenset()
    w = ((d or {}).get("computers") or {}).get(id_)
    uit = _namen(w.get("niet")) if isinstance(w, dict) else set()
    if is_server(d, id_, wortel):
        uit |= NOOIT_NAAR_SERVER
    return frozenset(uit)


def beperkte_namen(d: dict | None) -> frozenset[str]:
    """Alle namen die ergens bewust niet staan: die gaan in de laag, bij elke computer."""
    uit = set(NOOIT_NAAR_SERVER)
    for w in ((d or {}).get("computers") or {}).values():
        if isinstance(w, dict):
            uit |= _namen(w.get("niet"))
    return frozenset(uit)


def _ik_beperkt(wortel: Path, d: dict | None) -> bool:
    dc = deze_computer(wortel)
    return bool(dc and niet_voor(d, dc["id"], wortel))


def _schrijf_kring_voor(wortel: Path, ontvanger: str, pub: str, k: str, bewijs: str) -> None:
    _schrijf_voor(_kring_bestand(wortel, ontvanger), {"MAINFRAME_KRING": k, "MAINFRAME_BEWIJS": bewijs}, pub)


def actief(wortel: Path) -> tuple[str, str] | None:
    """(id, privesleutel) als deze computer in het eigen kanaal werkt: hij heeft een eigen sleutel, de kring,
    en staat met precies zijn eigen openbare sleutel in de vertrouwde lijst."""
    dc, prive = deze_computer(wortel), eigen_sleutel()
    if not dc or not prive:
        return None
    d = vertrouwd(wortel)
    if d is None:
        return None
    w = (d.get("computers") or {}).get(dc["id"])
    try:
        if not isinstance(w, dict) or w.get("pub") != _publiek(prive) or _is_ingetrokken(d, dc["id"], w.get("pub")):
            return None
    except SleutelFout:
        return None
    return dc["id"], prive


def _eigen_kanaal(map_: Path, p: Path):
    """Het eigen kanaal voor dit sleutelbestand, of None. Alleen als het bestand van deze computer er al is, of
    als er geen gedeelde versie is die nog moet worden overgenomen (dan zou een nieuw bestand iets missen)."""
    wortel = computer_wortel(map_)
    if not (wortel / VERTROUWD).is_file():
        return None
    if _hoofdsleutel_bestand():
        # Tijdens de overstap blijft alles precies zoals voor 10 dec 2026 (de gedeelde versie is de bron);
        # bijwerken houdt het eigen bestand gelijk. Pas na afronden werkt deze computer alleen nog zo.
        return None
    a = actief(wortel)
    if a is None:
        return None
    try:
        eigen = kluis_pad(wortel, a[0], p)
    except SleutelFout:
        return None
    oud = p.with_name(p.name + ACHTERVOEGSEL)
    if not (eigen.exists() or p.is_file() or not oud.exists()):
        return None
    return _in_kanaal(wortel, a[0], a[1])


# ---- schrijven voor een andere ontvanger ----

_INHOUD = "# mainframe-inhoud: "


def _inhoud_regel(doel: Path, waarden: dict[str, str], pub: str) -> str | None:
    """Een regel met een vingerafdruk van de inhoud, ondertekend met de kring (alleen je eigen computers kennen
    die; zonder de kring zegt hij niets over de waarden). Zo ziet elke vertrouwde computer of dit bestand al
    precies deze namen en waarden heeft, zonder het te openen. None buiten de kluis of zonder kring."""
    try:
        wortel = doel.parent.parent.parent.parent
        if doel.parent.parent.name != "kluis" or doel.parent.parent.parent.name != ".mainframe":
            return None
        k = kring(wortel)
    except (OSError, IndexError):
        return None
    if not k:
        return None
    canon = json.dumps(sorted((n, w) for n, w in waarden.items() if n != "DOTENV_PUBLIC_KEY"))
    return _INHOUD + hmac.new(k.encode(), ("inhoud|" + pub + "|" + canon).encode(), hashlib.sha256).hexdigest()


def _al_zo(doel: Path, regel: str | None) -> bool:
    if not regel or not doel.is_file():
        return False
    try:
        return regel in doel.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return False


def _schrijf_voor(doel: Path, waarden: dict[str, str], pub: str) -> None:
    """Versleutelt voor een ontvanger. Is `doel` een kluisbestand, dan gaan de sleutels die niet op elke computer
    staan in een eigen laag ernaast, zonder de namen die deze ontvanger bewust niet krijgt. Die laag schrijft
    alleen een computer zonder uitsluitingen: een server (die de Hostinger-code niet heeft) kan hem dus nooit
    leeghalen bij een andere computer."""
    laag_pad = _laag_van(Path(doel))
    if laag_pad is None:
        _schrijf_een(doel, waarden, pub)
        return
    wortel = Path(doel).parents[3]
    d = vertrouwd(wortel) if (wortel / VERTROUWD).is_file() else None
    apart = beperkte_namen(d)
    _schrijf_een(doel, {n: w for n, w in waarden.items() if n not in apart}, pub)
    if _ik_beperkt(wortel, d):
        return
    niet = niet_voor(d, Path(doel).parent.name, wortel)
    laag = {n: w for n, w in waarden.items() if n in apart and n not in niet}
    if laag or laag_pad.exists():
        _schrijf_een(laag_pad, laag, pub)


def _schrijf_laag(doel: Path, laag: dict[str, str] | None, pub: str) -> None:
    """De laag van het eigen bestand (None: niet aanraken)."""
    pad = _laag_van(Path(doel))
    if pad is not None and laag is not None and (laag or pad.exists()):
        _schrijf_een(pad, laag, pub)


def _schrijf_een(doel: Path, waarden: dict[str, str], pub: str) -> None:
    """Versleutelt voor een ontvanger met alleen zijn openbare sleutel (gemeten met dotenvx 2.33.0: er ontstaat
    geen privesleutel). Dit bestand kan hier niet worden teruggelezen; daarom controleren we wat wel kan: de
    openbare sleutel in de kop is precies die uit de vertrouwde lijst, de namen kloppen en elke waarde is
    versleuteld. De regels zelf zijn dezelfde als in het eigen bestand, dat wel bewezen terugleest."""
    if not _PUB.match(pub):
        raise SleutelFout("geen geldige openbare sleutel voor deze ontvanger; er is niets veranderd")
    waarden = {n: w for n, w in waarden.items() if n != "DOTENV_PUBLIC_KEY"}
    sleutel = hashlib.sha256((pub + "\0" + json.dumps(sorted(
        (n, hashlib.sha256(w.encode()).hexdigest()) for n, w in waarden.items()))).encode()).hexdigest()
    memo = _lees_staat().get("verspreid")
    memo = memo if isinstance(memo, dict) else {}
    vorige = memo.get(str(doel))
    if isinstance(vorige, list) and len(vorige) == 2 and vorige[0] == sleutel and doel.is_file() \
            and _bestand_vinger(doel) == vorige[1]:
        return                                   # al precies zo geschreven: geen nieuwe versie (geen botsing in git)
    inhoud_regel = _inhoud_regel(doel, waarden, pub)
    if _al_zo(doel, inhoud_regel) and parse(doel.read_text(encoding="utf-8")).get("DOTENV_PUBLIC_KEY") == pub:
        return                                   # een andere computer schreef al precies dit
    regels = [VORM_REGEL] + ([inhoud_regel] if inhoud_regel else []) + [f'DOTENV_PUBLIC_KEY="{pub}"']
    regels += [_regel_voor_dotenvx(naam, waarde) for naam, waarde in waarden.items()]
    with tempfile.TemporaryDirectory(prefix="mainframe-sleutels-") as werk:
        _alleen_ik(Path(werk))
        tmp = Path(werk) / ".env"
        tmp.write_text("\n".join(regels) + "\n", encoding="utf-8")
        _dotenvx(["encrypt", "-f", str(tmp), "-fk", str(Path(werk) / ".env.keys")])
        if (Path(werk) / ".env.keys").exists():
            raise SleutelFout("dotenvx maakte een eigen sleutel aan; er is niets veranderd")
        inhoud = tmp.read_text(encoding="utf-8")
    gelezen = parse(inhoud)
    kop = gelezen.pop("DOTENV_PUBLIC_KEY", None)
    if kop != pub or set(gelezen) != set(waarden) or \
            any(not str(w).startswith("encrypted:") for w in gelezen.values()):
        raise SleutelFout("de versie voor een andere computer ziet er niet uit zoals verwacht; er is niets veranderd")
    _schrijf_veilig(doel, inhoud.encode("utf-8"))
    memo[str(doel)] = [sleutel, _bestand_vinger(doel)]
    _zet_staat(verspreid=memo)


def _verspreid(p: Path, waarden: dict[str, str]) -> None:
    """Na elke wijziging van het eigen bestand: dezelfde namen en waarden voor elke vertrouwde ontvanger, en
    (zolang de hoofdsleutel hier staat) de gedeelde .env.versleuteld voor computers op de oude versie."""
    k = _KANAAL
    if k is None:
        return
    d = vertrouwd(k["wortel"])
    if d is not None:
        for id_, pub in _ontvangers(d, k["id"]).items():
            _schrijf_voor(kluis_pad(k["wortel"], id_, p), waarden, pub)
    hoofd = _hoofdsleutel_bestand()
    if hoofd:
        oud = p.with_name(p.name + ACHTERVOEGSEL)
        with _zonder_kanaal():
            if oud.exists():
                # Alleen als deze computer de gedeelde versie als laatste zag: veranderde een andere computer hem
                # intussen (of botst er iets), dan voegt de gewone ronde eerst samen. Nooit eroverheen schrijven.
                basis = _gelijk_basis(oud)
                if not basis or basis.get("versleuteld") != _bestand_vinger(oud):
                    return
                try:
                    huidig = _ontsleutel(oud, hoofd)
                except SleutelFout:
                    return
            else:
                huidig = None
            if huidig != waarden or VORM_REGEL not in (oud.read_text(encoding="utf-8") if oud.exists() else ""):
                _schrijf_versleuteld(oud, waarden, hoofd)
            _onthoud(oud, waarden, hoofd)


def _alle_basissen(wortel: Path, id_: str, prive: str) -> dict[Path, dict[str, str]]:
    """Elk sleutelbestand met zijn namen en waarden, uit de bestanden van deze computer."""
    uit = {}
    with _zonder_kanaal():
        for v in kluis_bestanden(wortel, id_):
            uit[_basis(v)] = _ontsleutel(v, prive)
    return uit


def _schrijf_alles_voor(wortel: Path, id_: str, prive: str, ontvanger: str, pub: str) -> int:
    n = 0
    for p, waarden in _alle_basissen(wortel, id_, prive).items():
        _schrijf_voor(kluis_pad(wortel, ontvanger, p), waarden, pub)
        n += 1
    return n


# ---- overstap: van een gedeelde hoofdsleutel naar een eigen sleutel ----

def _drieweg(lokaal: dict[str, str], elders: dict[str, str], was: dict[str, str] | None, prive: str,
             hier_nieuwer: bool) -> tuple[dict[str, str], list[str]]:
    """Dezelfde samenvoegregel als samenvoegen(): (nieuw, botsing)."""
    nieuw = dict(lokaal)
    botsing = []
    for naam in list(lokaal) + [n for n in elders if n not in lokaal]:
        hier, daar = lokaal.get(naam), elders.get(naam)
        if hier == daar:
            continue
        if was is None:
            if hier is None:
                nieuw[naam] = daar
            elif daar is not None and not hier_nieuwer:
                nieuw[naam] = daar
            continue
        oud = was.get(naam)
        hier_anders = (None if hier is None else _vinger(prive, naam, hier)) != oud
        daar_anders = (None if daar is None else _vinger(prive, naam, daar)) != oud
        if daar_anders and not hier_anders:
            if daar is None:
                nieuw.pop(naam, None)
            else:
                nieuw[naam] = daar
        elif hier_anders and daar_anders:
            botsing.append(naam)
    return nieuw, botsing


def _kanalen_gelijk(wortel: Path, id_: str, prive: str) -> dict[str, str]:
    """Voor sleutelbestanden zonder leesbare versie (alleen versleuteld): houdt het eigen bestand en de gedeelde
    .env.versleuteld gelijk zolang de hoofdsleutel hier staat. Zo krijgt een computer op de oude versie wat hier
    veranderde, en andersom. Met een leesbare .env doet _loop dat al (die is dan de spil)."""
    hoofd = _hoofdsleutel_bestand()
    uit: dict[str, str] = {}
    if not hoofd:
        return uit
    with _zonder_kanaal():
        gedeeld = versleutelde(wortel)
    for oud in gedeeld:
        p = oud.with_name(oud.name[:-len(ACHTERVOEGSEL)])
        leesbaar = p.exists() or p.is_symlink()
        if leesbaar and kluis_pad(wortel, id_, p).exists():
            continue            # met een leesbare .env houdt _loop het eigen bestand bij
        naam = _rel(p, wortel)
        try:
            with _slot(p):
                eigen = kluis_pad(wortel, id_, p)
                with _zonder_kanaal():
                    daar = _ontsleutel(oud, hoofd)
                    basis_oud = _gelijk_basis(oud)
                oud_anders = not basis_oud or basis_oud.get("versleuteld") != _bestand_vinger(oud)
                if not eigen.exists():
                    # Het eigen bestand begint altijd met de hele gedeelde versie, ook als er een leesbare .env
                    # staat: die kan half zijn (een programma zette net een nieuwe neer).
                    with _zonder_kanaal():
                        _onthoud(oud, daar, hoofd)
                    with _in_kanaal(wortel, id_, prive):
                        _schrijf_versleuteld(eigen, daar, prive)
                        _onthoud(eigen, daar, prive)
                    uit[naam] = "overgenomen in het bestand van deze computer"
                    continue
                if leesbaar:
                    continue
                hier = _ontsleutel(eigen, prive)
                basis = _gelijk_basis(eigen)
                eigen_anders = not basis or basis.get("versleuteld") != _bestand_vinger(eigen)
                if hier == daar:
                    with _zonder_kanaal():
                        _onthoud(oud, daar, hoofd)
                    _onthoud(eigen, hier, prive)
                    continue
                if oud_anders and not eigen_anders:
                    nieuw, botsing = daar, []
                elif eigen_anders and not oud_anders:
                    nieuw, botsing = hier, []
                else:
                    nieuw, botsing = _drieweg(hier, daar, basis.get("sleutels") if basis else None, prive,
                                              eigen.stat().st_mtime >= oud.stat().st_mtime)
                if botsing:
                    uit[naam] = (f"niet gedaan: {', '.join(botsing)} is op een andere computer anders dan hier; "
                                 "er is niets veranderd")
                    continue
                with _zonder_kanaal():
                    _onthoud(oud, daar, hoofd)
                with _in_kanaal(wortel, id_, prive):
                    if nieuw != hier:
                        _schrijf_versleuteld(eigen, nieuw, prive)     # verspreidt ook, en zet de gedeelde gelijk
                    else:
                        _verspreid(p, nieuw)
                    _onthoud(eigen, nieuw, prive)
                if nieuw != hier:
                    uit[naam] = "bijgewerkt van een andere computer"
        except (SleutelFout, OSError, UnicodeDecodeError) as fout:
            uit[naam] = f"niet gedaan: {_kort(fout)}"
    return uit


def _neem_kring(wortel: Path, id_: str, prive: str, herstel_prive: str | None = None) -> str | None:
    """Zoekt een kring voor deze computer die hij kan vertrouwen, en bewaart hem. Volgorde: de kring die al hier
    staat; tijdens de overstap die van de hoofdsleutel; met de herstelcode die van de herstelcode; anders (een
    nieuwe computer die op goedkeuring wacht) het kringbestand dat de goedkeurende computer voor hem schreef."""
    k = kring(wortel)
    if k:
        return k
    hoofd = _hoofdsleutel_bestand()
    if hoofd:
        r = _lees_kring_bestand(wortel, HOOFD, hoofd)
        if r and hmac.compare_digest(r[1], "hoofd:" + _bewijs_hoofd(hoofd, "kring|" + r[0])):
            _zet_kring(wortel, r[0])
            return r[0]
    if herstel_prive:
        r = _lees_kring_bestand(wortel, HERSTEL, herstel_prive)
        if r and hmac.compare_digest(r[1], "herstel:" + _bewijs_hoofd(_herstel_mac(herstel_prive), "kring|" + r[0])):
            _zet_kring(wortel, r[0])
            return r[0]
    r = _lees_kring_bestand(wortel, id_, prive)
    if r:
        # Eerste kennismaking: dit bestand kan alleen deze computer openen, maar wie het schreef bewijst het
        # niet. Het moet wel kloppen met de vertrouwde lijst, waar deze computer met zijn eigen sleutel in staat.
        d = _lees_vertrouwd_ruw(wortel)
        if d and hmac.compare_digest(str(d.get("mac", "")), _mac(r[0], d)):
            _zet_kring(wortel, r[0])
            return r[0]
    return None


def _herstel_mac(herstel_prive: str) -> str:
    return hashlib.sha256(("mainframe-herstel|" + herstel_prive).encode()).hexdigest()


def ronde(map_: Path) -> dict:
    """Een ronde (bij bijwerken, dus bij de sessiestart en elke twee minuten via de app):

    1. Schijf niet versleuteld: niets nieuws (alleen melden).
    2. Hoofdsleutel hier en nog geen eigen sleutel: de overstap. Eigen sleutelpaar, openbare sleutel in git.
    3. De kring en de vertrouwde lijst ophalen of (eerste computer van de overstap) aanmaken; tijdens de
       overstap laat deze computer zichzelf toe met de hoofdsleutel.
    4. Het eigen bestand aanvullen uit de gedeelde versie waar nodig.
    Geeft een kort verslag zonder waarden."""
    if not EIGEN_SLEUTEL_PER_COMPUTER and (_hoofdsleutel_bestand() or not eigen_sleutel()):
        # Uit (b118): geen overstap, geen kring, en ook geen schijfcontrole bij elke ronde, precies zoals b117.
        # Alleen een computer die al zonder hoofdsleutel met zijn eigen sleutel werkt, gaat hieronder door: anders
        # kan hij zijn sleutels niet meer bijwerken.
        return {"stand": "geen", "uit": True}
    wortel = computer_wortel(map_)
    uit: dict = {"schijf": schijf()["stand"]}
    hoofd = _hoofdsleutel_bestand()
    prive = eigen_sleutel()
    if not prive:
        if not hoofd or uit["schijf"] == "uit" or not vergrendelen_aan(wortel):
            uit["stand"] = "geen"
            return uit
        prive = _maak_eigen_sleutel()
        uit["overstap"] = "eigen sleutel gemaakt"
    if ben_ingetrokken(wortel):
        uit["stand"] = "ingetrokken"
        return uit
    dc = deze_computer(wortel, maak=True)
    pubinfo = _publiceer_pub(wortel, dc, prive, gezien=True)
    pub = pubinfo["pub"]
    k = _neem_kring(wortel, dc["id"], prive)
    d = vertrouwd(wortel) if k else None
    if k is None and hoofd and _lees_vertrouwd_ruw(wortel) is None:
        # De eerste computer van dit lid op de nieuwe versie: een nieuwe kring, alleen deze computer vertrouwd.
        k = secrets.token_hex(32)
        _zet_kring(wortel, k)
        d = {"computers": {}, "herstel": None, "hoofd": True, "ingetrokken": []}
        _schrijf_kring_voor(wortel, HOOFD, _publiek(hoofd), k, "hoofd:" + _bewijs_hoofd(hoofd, "kring|" + k))
    if d is None and k is not None:
        d = vertrouwd(wortel)
    if d is None:
        uit["stand"] = "wacht"
        uit["code"] = code_van(pub)
        return uit
    zelf = (d.get("computers") or {}).get(dc["id"])
    if _is_ingetrokken(d, dc["id"], pub):
        uit["stand"] = "ingetrokken"
        return uit
    if not (isinstance(zelf, dict) and zelf.get("pub") == pub):
        if hoofd and d.get("hoofd") is True and pubinfo.get("bewijs"):
            d.setdefault("computers", {})[dc["id"]] = {"pub": pub, "naam": dc["naam"], "door": "hoofdsleutel"}
            _schrijf_vertrouwd(wortel, d, k)
            _schrijf_kring_voor(wortel, dc["id"], pub, k, "hoofd:" + _bewijs_hoofd(hoofd, "kring|" + k))
            uit["overstap"] = "deze computer staat nu in de lijst van je computers"
        else:
            uit["stand"] = "wacht"
            uit["code"] = code_van(pub)
            return uit
    uit["stand"] = "actief"
    uit["bestanden"] = _kanalen_gelijk(wortel, dc["id"], prive)
    return uit


def _wachtend(wortel: Path, d: dict | None, zelf: str | None) -> list[dict]:
    """Computers met een openbare sleutel in git die (nog) niet vertrouwd zijn."""
    uit = []
    try:
        namen = sorted(q.name for q in (Path(wortel) / COMPUTERS).iterdir() if q.name.endswith(".pub"))
    except OSError:
        return uit
    vast = (d or {}).get("computers") or {}
    for naam in namen:
        id_ = naam[:-4]
        info = _lees_pub(wortel, id_)
        if not info or id_ == zelf:
            continue
        if d is not None and _is_ingetrokken(d, id_, info["pub"]):
            continue
        if isinstance(vast.get(id_), dict) and vast[id_].get("pub") == info["pub"]:
            continue
        uit.append({"id": id_, "naam": str(info.get("naam") or id_)[:60], "code": code_van(info["pub"]),
                    "sinds": info.get("sinds"), "gezien": info.get("gezien")})
    return uit


def computers(map_: Path) -> dict:
    """Voor het scherm Sleutels: deze computer, de vertrouwde computers (naam, laatst gezien), wie wacht op een ja,
    de herstelcode en de overstap. Zonder sleutels of waarden."""
    if not EIGEN_SLEUTEL_PER_COMPUTER:
        # De app ziet een fout en laat Je computers weg, net als bij een script van voor 10 dec.
        return {"ok": False, "later": True, "fout": KOMT_LATER}
    wortel = computer_wortel(map_)
    dc = deze_computer(wortel)
    prive = eigen_sleutel()
    d = vertrouwd(wortel)
    a = actief(wortel)
    zelf = dc["id"] if dc else None
    pub = None
    if prive:
        try:
            pub = _publiek(prive)
        except SleutelFout:
            pub = None
    stand = "actief" if a else ("wacht" if prive and dc and _lees_pub(wortel, dc["id"]) else "geen")
    if not a and ben_ingetrokken(wortel):
        stand = "ingetrokken"
    lijst = []
    for id_, w in sorted(((d or {}).get("computers") or {}).items()):
        if not isinstance(w, dict) or _is_ingetrokken(d, id_, w.get("pub")):
            continue
        info = _lees_pub(wortel, id_) or {}
        lijst.append({"id": id_, "naam": str(info.get("naam") or w.get("naam") or id_)[:60],
                      "code": code_van(w["pub"]) if isinstance(w.get("pub"), str) else "",
                      "sinds": info.get("sinds"), "gezien": info.get("gezien"), "deze": id_ == zelf})
    kaartjes = []
    try:
        kaartjes = sorted(q.name[:-5] for q in (wortel / COMPUTERS).iterdir()
                          if q.name.endswith(".json") and q.name != "vertrouwd.json")
    except OSError:
        pass
    vast = {x["id"] for x in lijst}
    nog_oud = [i for i in kaartjes if i not in vast and _ID.match(i)]
    hoofd = _hoofdsleutel_bestand()
    staat = _lees_staat()
    herstel = {"bestaat": bool(d and isinstance(d.get("herstel"), str)),
               "bewaard": bool(staat.get("herstel_bewaard")) and bool(d and isinstance(d.get("herstel"), str))}
    return {"deze": {"id": zelf, "naam": dc["naam"] if dc else platform.node()[:60],
                     "code": code_van(pub) if pub else None, "stand": stand},
            "computers": lijst if a else [], "wachtend": _wachtend(wortel, d, zelf) if a else [],
            "herstel": herstel,
            # Doet deze Mainframe-map al mee (staat er een lijst van computers in git)? Dan hoort een nieuwe
            # computer een ja te vragen of de herstelcode te gebruiken, en geen nieuwe hoofdsleutel te maken.
            "lijst_bestaat": (wortel / VERTROUWD).is_file(),
            "overstap": {"hoofdsleutel": bool(hoofd), "oude_computers": nog_oud if a else [],
                         "kan_afronden": bool(a and hoofd and herstel["bewaard"] and not nog_oud)},
            "schijf": schijf()}


def _vereis_actief(map_: Path) -> tuple[Path, str, str, dict, str]:
    _eis_eigen_sleutel_aan()  # goedkeuren, niet-hier, herstelcode-nieuw en intrekken lopen hier allemaal langs
    wortel = computer_wortel(map_)
    a = actief(wortel)
    k = kring(wortel)
    d = vertrouwd(wortel)
    if a is None or k is None or d is None:
        raise SleutelFout("deze computer heeft nog geen eigen sleutel die door je andere computers vertrouwd wordt; "
                          "er is niets veranderd")
    return wortel, a[0], a[1], d, k


def goedkeuren(map_: Path, id_: str, code: str, server: bool = False) -> dict:
    """Ja op "Nieuwe computer X wil je sleutels. Is dit jouw computer?". De code moet kloppen met wat de nieuwe
    computer zelf laat zien; zo keur je niet per ongeluk een andere goed. Daarna krijgt hij elke sleutel."""
    wortel, zelf, prive, d, k = _vereis_actief(map_)
    info = _lees_pub(wortel, id_) if _ID.match(id_ or "") else None
    if not info or id_ in (HERSTEL, HOOFD):
        raise SleutelFout("die computer staat niet (meer) in je Mainframe-map; er is niets veranderd")
    if code_van(info["pub"]) != str(code).strip().upper():
        raise SleutelFout("de code klopt niet met die computer; er is niets veranderd. Kijk op de nieuwe computer "
                          "welke code daar staat")
    if _is_ingetrokken(d, id_, info["pub"]):
        raise SleutelFout("deze computer is eerder ingetrokken en krijgt geen sleutels meer; er is niets veranderd")
    if _ik_beperkt(wortel, d):
        raise SleutelFout("een computer goedkeuren doe je op je eigen computer, niet op een server; "
                          "er is niets veranderd")
    server = server or info.get("soort") == "server"
    if server:
        # Eerst de lijst (met soort server, ondertekend), daarna de bestanden: zo krijgt de server meteen alles
        # behalve wat hij bewust niet krijgt. Eerst alle lagen op orde, zodat de server nergens iets leeghaalt.
        _verspreid_alles(wortel, zelf, prive, d)
        d.setdefault("computers", {})[id_] = {"pub": info["pub"], "naam": str(info.get("naam") or id_)[:60],
                                              "door": zelf, "op": time.strftime("%Y-%m-%d"), "soort": "server"}
        _schrijf_vertrouwd(wortel, d, k)
    aantal = _schrijf_alles_voor(wortel, zelf, prive, id_, info["pub"])
    d.setdefault("computers", {})[id_] = {"pub": info["pub"], "naam": str(info.get("naam") or id_)[:60],
                                          "door": zelf, "op": time.strftime("%Y-%m-%d"),
                                          **({"soort": "server"} if server else {})}
    _schrijf_kring_voor(wortel, id_, info["pub"], k, "klik:" + zelf)
    _schrijf_vertrouwd(wortel, d, k)
    return {"ok": True, "id": id_, "bestanden": aantal}


def _verspreid_alles(wortel: Path, zelf: str, prive: str, d: dict) -> int:
    """Alles opnieuw voor elke ontvanger (wat al precies zo staat, wordt niet opnieuw geschreven)."""
    n = 0
    with _in_kanaal(wortel, zelf, prive):
        _splits_eigen(wortel, zelf, prive)
    for id_, pub in _ontvangers(d, zelf).items():
        n += _schrijf_alles_voor(wortel, zelf, prive, id_, pub)
    return n


def niet_hier(map_: Path, id_: str, namen: list[str], aan: bool = True) -> dict:
    """Deze namen bewust niet (aan=True) of weer wel (aan=False) op computer id_. Alleen op een computer zonder
    uitsluitingen. Daarna krijgt elke computer zijn bestanden opnieuw; wat die computer al had, kon hij lezen."""
    wortel, zelf, prive, d, k = _vereis_actief(map_)
    if _ik_beperkt(wortel, d):
        raise SleutelFout("dit doe je op je eigen computer, niet op een server; er is niets veranderd")
    w = (d.get("computers") or {}).get(id_)
    if not isinstance(w, dict) or id_ == zelf:
        raise SleutelFout("die computer staat niet in de lijst (of het is deze computer); er is niets veranderd")
    los = [n for n in namen if not _ENV_NAAM.match(n)]
    if los:
        raise SleutelFout("die naam kan niet: gebruik letters, cijfers en _; er is niets veranderd")
    huidig = _namen(w.get("niet"))
    nieuw = (huidig | set(namen)) if aan else (huidig - set(namen))
    if nieuw:
        w["niet"] = sorted(nieuw)
    else:
        w.pop("niet", None)
    _schrijf_vertrouwd(wortel, d, k)
    n = _verspreid_alles(wortel, zelf, prive, d)
    return {"ok": True, "id": id_, "niet": sorted(niet_voor(d, id_, wortel)), "bestanden": n}


def _nieuwe_herstel(wortel: Path, zelf: str, prive: str, d: dict, k: str) -> str:
    """Een nieuw herstelpaar; schrijft alles ervoor en zet hem in de vertrouwde lijst. Geeft de herstelcode (de
    privesleutel) terug: die wordt een keer getoond en daarna nergens bewaard."""
    herstel_prive = secrets.token_hex(32)
    herstel_pub = _publiek(herstel_prive)
    map_h = Path(wortel) / KLUIS / HERSTEL
    nieuw = Path(wortel) / KLUIS / (HERSTEL + ".nieuw")
    shutil.rmtree(nieuw, ignore_errors=True)
    nieuw.mkdir(parents=True)
    try:
        for p, waarden in _alle_basissen(wortel, zelf, prive).items():
            _schrijf_voor(nieuw / kluis_pad(wortel, HERSTEL, p).name, waarden, herstel_pub)
        _schrijf_voor(nieuw / "kring.kluis", {"MAINFRAME_KRING": k, "MAINFRAME_BEWIJS": "herstel:" + _bewijs_hoofd(
            _herstel_mac(herstel_prive), "kring|" + k)}, herstel_pub)
        # Proef: de nieuwe herstelcode opent wat er net voor hem is geschreven.
        with _zonder_kanaal():
            for v in nieuw.iterdir():
                _ontsleutel(v, herstel_prive)
    except BaseException:
        shutil.rmtree(nieuw, ignore_errors=True)
        raise
    shutil.rmtree(map_h, ignore_errors=True)
    os.replace(nieuw, map_h)
    d["herstel"] = herstel_pub
    _schrijf_vertrouwd(wortel, d, k)
    _zet_staat(herstel_bewaard=False, herstel_gemaakt=time.strftime("%Y-%m-%dT%H:%M:%S"))
    return herstel_prive


def herstelcode_nieuw(map_: Path) -> dict:
    """Nieuwe herstelcode maken, vanaf elke computer die nog werkt. De vorige werkt daarna niet meer."""
    wortel, zelf, prive, d, k = _vereis_actief(map_)
    return {"ok": True, "herstelcode": _nieuwe_herstel(wortel, zelf, prive, d, k)}


def herstelcode_bewaard() -> dict:
    _zet_staat(herstel_bewaard=True, herstel_bewaard_op=time.strftime("%Y-%m-%dT%H:%M:%S"))
    return {"ok": True}


def intrekken(map_: Path, id_: str) -> dict:
    """Een computer intrekken (kwijt, verkocht). Hij krijgt nooit meer iets: zijn bestanden en zijn openbare
    sleutel gaan uit de map, hij staat in de lijst ingetrokken, de kring wordt nieuw (zodat hij niemand meer kan
    goedkeuren) en er komt een nieuwe herstelcode. Wat hij al had, kon hij al lezen: vervang die sleutels bij de
    dienst zelf. Geeft de nieuwe herstelcode (een keer) en de namen van de sleutels (nooit waarden)."""
    wortel, zelf, prive, d, k = _vereis_actief(map_)
    if id_ == zelf:
        raise SleutelFout("deze computer kun je hier niet intrekken; gebruik Deze computer resetten")
    w = (d.get("computers") or {}).get(id_)
    info = _lees_pub(wortel, id_)
    if not isinstance(w, dict) and not info:
        raise SleutelFout("die computer staat niet in je lijst; er is niets veranderd")
    pubs = {x for x in ((w or {}).get("pub"), (info or {}).get("pub")) if x}
    nieuwe_k = secrets.token_hex(32)
    d = dict(d)
    d["computers"] = {i: x for i, x in (d.get("computers") or {}).items() if i != id_}
    erbij = [{"id": id_, "pub": p, "op": time.strftime("%Y-%m-%d")} for p in sorted(pubs)] or [{"id": id_}]
    d["ingetrokken"] = list(d.get("ingetrokken") or []) + erbij
    d["hoofd"] = False          # na intrekken laat de hoofdsleutel niemand meer toe
    for oid, pub in _ontvangers(d, zelf).items():
        if oid != HERSTEL:
            _schrijf_kring_voor(wortel, oid, pub, nieuwe_k, "oud:" + _bewijs_hoofd(k, "kring|" + nieuwe_k))
    _zet_kring(wortel, nieuwe_k)
    _schrijf_vertrouwd(wortel, d, nieuwe_k)
    herstelcode = _nieuwe_herstel(wortel, zelf, prive, d, nieuwe_k)
    # De bestanden van die computer blijven staan: hij kon ze al lezen (daarom de lijst om sleutels te vervangen),
    # er komt niets nieuws meer bij, en weghalen botst in git met de ingetrokken computer zelf.
    shutil.rmtree(Path(wortel) / KLUIS / HOOFD, ignore_errors=True)
    # De openbare sleutel blijft staan: hij staat in de lijst ingetrokken, dus hij krijgt niets en wacht ook niet
    # op een ja. Weghalen zou in git botsen met de ingetrokken computer, die hem elke dag bijwerkt (gezien), en
    # dan krijgt die het bericht hieronder nooit binnen.
    # Een bericht voor de ingetrokken computer zelf, ondertekend met de OUDE kring (de enige die hij kent): komt
    # hij nog online, dan weet hij zeker dat hij is ingetrokken en wist Mainframe OS daar de inlogs. Wie de oude
    # kring niet kent, kan dit bericht niet maken; wie hem wel kent, kan hiermee alleen deze computer stilzetten.
    _schrijf_json(_ingetrokken_pad(wortel, id_),
                  {"id": id_, "pubs": sorted(pubs), "op": time.strftime("%Y-%m-%d"),
                   "mac": _bewijs_hoofd(k, _ingetrokken_tekst(id_, sorted(pubs)))})
    namen = sorted({n for w_ in _alle_basissen(wortel, zelf, prive).values() for n in w_})
    return {"ok": True, "herstelcode": herstelcode, "namen": namen}


def _ingetrokken_pad(wortel: Path, id_: str) -> Path:
    if not _ID.match(id_ or ""):
        raise SleutelFout("onbekende computer")
    return Path(wortel) / COMPUTERS / f"{id_}.ingetrokken"


def _ingetrokken_tekst(id_: str, pubs: list) -> str:
    return "ingetrokken|" + id_ + "|" + ",".join(pubs)


def ben_ingetrokken(wortel: Path) -> bool:
    """Is deze computer ingetrokken op een andere computer? Alleen ja als het bericht klopt met de kring die deze
    computer zelf kent en over zijn eigen openbare sleutel gaat. Bij twijfel nee: dan wist er niets."""
    try:
        dc = deze_computer(wortel, maak=False)
        prive = eigen_sleutel()
        k = kring(wortel)
        if not (dc and prive and k):
            return False
        f = _ingetrokken_pad(wortel, dc["id"])
        if not f.is_file():
            return False
        b = json.loads(f.read_text(encoding="utf-8"))
        pubs = b.get("pubs")
        if b.get("id") != dc["id"] or not isinstance(pubs, list) or _publiek(prive) not in pubs:
            return False
        verwacht = _bewijs_hoofd(k, _ingetrokken_tekst(dc["id"], [str(x) for x in pubs]))
        return hmac.compare_digest(str(b.get("mac") or ""), verwacht)
    except (SleutelFout, OSError, ValueError, TypeError, AttributeError):
        return False


def reset(map_: Path) -> dict:
    """Deze computer resetten: een nieuw sleutelpaar. Werkt de oude sleutel nog, dan neemt deze computer alles
    zelf mee naar het nieuwe paar en blijft hij vertrouwd. Werkt hij niet meer, dan wordt deze computer als
    nieuw: goedkeuren op een andere computer of de herstelcode."""
    _eis_eigen_sleutel_aan()
    _eis_schijf()
    wortel = computer_wortel(map_)
    dc = deze_computer(wortel, maak=True)
    a = actief(wortel)
    k = kring(wortel)
    d = vertrouwd(wortel)
    oud = eigen_sleutel()
    if a and k and d:
        alles = _alle_basissen(wortel, a[0], a[1])
        nieuw = secrets.token_hex(32)
        pub = _publiek(nieuw)
        with _in_kanaal(wortel, a[0], nieuw):
            for p, waarden in alles.items():
                _schrijf_versleuteld(kluis_pad(wortel, a[0], p), waarden, nieuw)
                if _ontsleutel(kluis_pad(wortel, a[0], p), nieuw) != waarden:
                    raise SleutelFout("de nieuwe sleutel geeft niet precies hetzelfde terug; er is niets veranderd")
                _onthoud(kluis_pad(wortel, a[0], p), waarden, nieuw)
        d.setdefault("computers", {})[a[0]] = {"pub": pub, "naam": dc["naam"], "door": a[0],
                                               "op": time.strftime("%Y-%m-%d")}
        _schrijf_veilig(_computer_sleutel_pad(), (nieuw + "\n").encode())
        _schrijf_vertrouwd(wortel, d, k)
        _schrijf_kring_voor(wortel, a[0], pub, k, "oud:" + _bewijs_hoofd(k, "kring|" + k))
        _publiceer_pub(wortel, dc, nieuw)
        # De verspreide versies voor anderen bleven gelijk; die van deze computer is net opnieuw geschreven.
        return {"ok": True, "stand": "actief", "code": code_van(pub)}
    # Geen werkende sleutel: als nieuw beginnen.
    if k and d and dc and oud:
        with contextlib.suppress(SleutelFout):
            d2 = dict(d)
            d2["computers"] = {i: x for i, x in (d.get("computers") or {}).items() if i != dc["id"]}
            _schrijf_vertrouwd(wortel, d2, k)
    _zet_kring(wortel, None)
    dc = _nieuw_als_ingetrokken(wortel)
    if not _is_ingetrokken(_lees_vertrouwd_ruw(wortel) or {}, dc["id"]):
        # Alleen de eigen map opruimen; die van een ingetrokken id blijft staan (weghalen botst in git).
        shutil.rmtree(Path(wortel) / KLUIS / dc["id"], ignore_errors=True)
    with contextlib.suppress(OSError):
        _computer_sleutel_pad().unlink()
    prive = _maak_eigen_sleutel()
    info = _publiceer_pub(wortel, dc, prive)
    return {"ok": True, "stand": "wacht", "code": info["code"]}


def _nieuw_als_ingetrokken(wortel: Path, d: dict | None = None) -> dict:
    """Is deze computer ingetrokken (zijn id of zijn eigen sleutel staat bij ingetrokken), dan begint hij als een
    nieuwe computer: een nieuw id (de naam blijft) en zijn oude sleutelpaar weg. Een ingetrokken id of sleutel
    komt nooit meer terug; zo kan een teruggevonden computer weer meedoen met een ja of de herstelcode.
    Zonder geldige lijst wordt de ruwe lijst gebruikt: die kan hier alleen een nieuw id opleveren, nooit toegang."""
    dc = deze_computer(wortel, maak=True)
    if d is None:
        d = _lees_vertrouwd_ruw(wortel) or {}
    oud = eigen_sleutel()
    try:
        oud_pub = _publiek(oud) if oud else None
    except SleutelFout:
        oud_pub = None
    if not (_is_ingetrokken(d, dc["id"]) or (oud_pub and _is_ingetrokken(d, "-", oud_pub))):
        return dc
    with contextlib.suppress(OSError):
        _computer_sleutel_pad().unlink()
    pad = Path(wortel) / DEZE_COMPUTER
    try:
        oude = json.loads(pad.read_text(encoding="utf-8"))
        if not isinstance(oude, dict):
            oude = {}
    except (OSError, ValueError):
        oude = {}
    nieuw_id = secrets.token_hex(6)
    while _is_ingetrokken(d, nieuw_id) or nieuw_id in (HERSTEL, HOOFD):
        nieuw_id = secrets.token_hex(6)
    oude.update({"versie": 1, "id": nieuw_id, "naam": dc["naam"], "sinds": time.strftime("%Y-%m-%dT%H:%M:%S")})
    tmp = pad.with_name(pad.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(oude, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, pad)
    return {"id": nieuw_id, "naam": dc["naam"]}


def nieuwe_computer(map_: Path, server: bool = False) -> dict:
    """Een nieuwe computer zonder herstelcode: eigen sleutelpaar, openbare sleutel in git, en wachten op een ja
    op een andere computer. Geeft de code die je daar terugziet.

    server=True (de installatie op een server, 10 dec 2026): een server in een datacentrum heeft geen
    schijfversleuteling, dus geen schijfeis. Hij meldt zich als server: dan krijgt hij nooit de Hostinger-code."""
    _eis_eigen_sleutel_aan()
    if not server:
        _eis_schijf()
    wortel = computer_wortel(map_)
    dc = _nieuw_als_ingetrokken(wortel)
    if server:
        dc = dict(dc, soort="server")
    prive = _maak_eigen_sleutel(schijf_eis=not server)
    info = _publiceer_pub(wortel, dc, prive)
    return {"ok": True, "id": dc["id"], "code": info["code"], "stand": "actief" if actief(wortel) else "wacht"}


def met_herstelcode(map_: Path, herstel_prive: str) -> dict:
    """Een computer zonder andere computer aan: met de herstelcode alles terug, en deze computer vertrouwd."""
    _eis_eigen_sleutel_aan()
    _eis_schijf()
    herstel_prive = herstel_prive.strip().strip('"').lower()
    if not SLEUTELVORM.match(herstel_prive):
        raise SleutelFout("dit lijkt geen herstelcode: die bestaat uit 64 tekens, cijfers en de letters a tot f")
    wortel = computer_wortel(map_)
    # Eerst bewijzen dat dit de geldige herstelcode is; pas daarna verandert er iets op deze computer.
    r = _lees_kring_bestand(wortel, HERSTEL, herstel_prive)
    ruw = _lees_vertrouwd_ruw(wortel)
    if not r or not ruw or not hmac.compare_digest(
            r[1], "herstel:" + _bewijs_hoofd(_herstel_mac(herstel_prive), "kring|" + r[0])) \
            or not hmac.compare_digest(str(ruw.get("mac", "")), _mac(r[0], ruw)) \
            or ruw.get("herstel") != _publiek(herstel_prive):
        raise SleutelFout("deze herstelcode opent je sleutels niet (meer); er is niets veranderd. Gebruik de "
                          "nieuwste herstelcode uit je wachtwoordmanager")
    d = ruw
    k = r[0]
    oude_kring = kring(wortel)
    dc = _nieuw_als_ingetrokken(wortel, d)
    nieuw_paar = eigen_sleutel() is None
    prive = _maak_eigen_sleutel()
    pub = _publiek(prive)
    try:
        return _met_herstelcode_verder(map_, wortel, dc, d, k, prive, pub, herstel_prive)
    except BaseException:
        # Niets half laten staan: een net gemaakte sleutel weg en de kring terug. Zo gaat een computer die op
        # slot stond niet van het slot af door een mislukte poging.
        if nieuw_paar:
            with contextlib.suppress(OSError):
                _computer_sleutel_pad().unlink()
        with contextlib.suppress(Exception):
            _zet_kring(wortel, oude_kring)
        raise


def _met_herstelcode_verder(map_: Path, wortel: Path, dc: dict, d: dict, k: str, prive: str, pub: str,
                            herstel_prive: str) -> dict:
    _zet_kring(wortel, k)
    if _is_ingetrokken(d, dc["id"], pub):
        raise SleutelFout("deze computer is ingetrokken; reset hem eerst. Er is niets veranderd")
    alles = {}
    with _zonder_kanaal():
        for v in kluis_bestanden(wortel, HERSTEL):
            alles[_basis(v)] = _ontsleutel(v, herstel_prive)
    for p, waarden in alles.items():
        doel = kluis_pad(wortel, dc["id"], p)
        _schrijf_voor(doel, waarden, pub)
        with _zonder_kanaal():
            if _ontsleutel(doel, prive) != waarden:
                raise SleutelFout("het terugzetten gaf niet precies hetzelfde terug; er is niets veranderd")
    d.setdefault("computers", {})[dc["id"]] = {"pub": pub, "naam": dc["naam"], "door": HERSTEL,
                                              "op": time.strftime("%Y-%m-%d")}
    _schrijf_vertrouwd(wortel, d, k)
    _schrijf_kring_voor(wortel, dc["id"], pub, k, "oud:" + _bewijs_hoofd(k, "kring|" + k))
    _publiceer_pub(wortel, dc, prive)
    with _in_kanaal(wortel, dc["id"], prive):
        teruggezet = herstel(map_, prive)
    return {"ok": True, "bestanden": len(alles), "teruggezet": teruggezet}


def afronden(map_: Path, ja: bool) -> dict:
    """De overstap afronden: de hoofdsleutel gaat van deze computer. Alleen met een ja van het lid, als er een
    nieuwe herstelcode is bewaard, als elke bekende computer zijn eigen sleutel heeft, en als het bestand van deze
    computer voor elk sleutelbestand precies hetzelfde teruggeeft als de gedeelde versie. Bij elke fout: terug.
    .env.versleuteld blijft in git staan (die is met de oude hoofdsleutel al leesbaar, dus weghalen helpt niet)."""
    _eis_eigen_sleutel_aan()
    stand = computers(map_)
    if not ja:
        return {"ok": False, "fout": "alleen met een ja; er is niets veranderd"}
    if not stand["overstap"]["hoofdsleutel"]:
        return {"ok": True, "al_klaar": True}
    if not stand["herstel"]["bewaard"]:
        return {"ok": False, "fout": "maak eerst een nieuwe herstelcode en bewaar hem; er is niets veranderd"}
    if stand["overstap"]["oude_computers"]:
        return {"ok": False, "oude_computers": stand["overstap"]["oude_computers"],
                "fout": "niet al je computers hebben al een eigen sleutel. Zet Mainframe OS daar eerst aan; "
                        "er is niets veranderd"}
    wortel, zelf, prive, d, k = _vereis_actief(map_)
    hoofd = _hoofdsleutel_bestand()
    with _zonder_kanaal():
        gedeeld = versleutelde(wortel)
    eigen = _alle_basissen(wortel, zelf, prive)
    for oud in gedeeld:
        p = oud.with_name(oud.name[:-len(ACHTERVOEGSEL)])
        with _zonder_kanaal():
            waarden = _ontsleutel(oud, hoofd)
        if eigen.get(p) != waarden:
            return {"ok": False, "verschil": [_rel(p, wortel)],
                    "fout": f"{_rel(p, wortel)}: je eigen versie is nog niet gelijk aan de gedeelde. Wacht een "
                            "paar minuten en probeer het opnieuw; er is niets veranderd"}
    voor = lees(wortel, terugval=False)
    ruw = SLEUTELBESTAND.read_bytes()
    oude_d = dict(d)
    try:
        d["hoofd"] = False
        _schrijf_vertrouwd(wortel, d, k)
        SLEUTELBESTAND.unlink()
        _TUSSENSTAND.clear()
        if lees(wortel, terugval=False) != voor:
            raise SleutelFout("zonder hoofdsleutel kwam er iets anders terug")
    except BaseException as fout:
        _schrijf_veilig(SLEUTELBESTAND, ruw)
        _schrijf_vertrouwd(wortel, oude_d, k)
        _TUSSENSTAND.clear()
        return {"ok": False, "fout": f"afronden lukte niet ({_kort(fout)}); alles staat weer zoals het was"}
    shutil.rmtree(Path(wortel) / KLUIS / HOOFD, ignore_errors=True)
    return {"ok": True}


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


# Deze commando's werken met de hoofdsleutel zelf (of met de computer-acties); de rest volgt het eigen kanaal.
_ZONDER_KANAAL = frozenset({"maak", "toon", "bewaard", "plak", "wizard"})


def _kanaal_voor(actie: str, map_: Path) -> contextlib.ExitStack:
    """Werkt deze computer met zijn eigen sleutel (na afronden, of een nieuwe computer die nooit een hoofdsleutel
    had), dan lezen en schrijven alle gewone commando's zijn eigen bestand. Anders verandert er niets."""
    stapel = contextlib.ExitStack()
    if actie not in _ZONDER_KANAAL and actie not in COMPUTER_ACTIES:
        try:
            kanaal = _eigen_kanaal(Path(map_), Path(map_) / ".env")
        except (SleutelFout, OSError, ValueError):
            kanaal = None
        if kanaal is not None:
            stapel.enter_context(kanaal)
    return stapel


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
            map_ = mainframe_map(voor[0] if voor else None)
            with _kanaal_voor(actie, map_):
                return draai(map_, argv[streep + 1:])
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
            map_ = mainframe_map(rest[2] if len(rest) > 2 else None)
            with _kanaal_voor(actie, map_):
                uit = map_keuze(map_, rest[0], rest[1] == "ja")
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
            map_ = mainframe_map(rest[1] if len(rest) > 1 else None)
            with _kanaal_voor(actie, map_):
                uit = kies(map_, rest[0] == "ja", ook)
        except Exception as fout:  # noqa: BLE001 - altijd JSON, nooit een waarde
            uit = {"ok": False, "fout": f"dat lukte niet ({_kort(fout)})"}
        print(json.dumps(uit, indent=1))
        return 0 if uit.get("ok") else 1
    dienst = ""
    if "--dienst" in argv:
        i = argv.index("--dienst")
        dienst = argv[i + 1] if i + 1 < len(argv) else ""
        argv = argv[:i] + argv[i + 2:]
    if actie in ("verspreid", "ontvangen", "per-computer", "invoer"):
        rest = [a for a in argv[2:] if not a.startswith("--")]
        wacht = 0
        if "--wacht" in argv:
            i = argv.index("--wacht")
            with contextlib.suppress(ValueError, IndexError):
                wacht = int(argv[i + 1])
            rest = [a for a in rest if a != (argv[i + 1] if i + 1 < len(argv) else None)]
        try:
            if actie == "invoer":
                m = mainframe_map(rest[1] if len(rest) > 1 else None)
                with _kanaal_voor("invoer", m):
                    return invoer(m, rest[0] if rest else "", wacht or 30)
            if actie == "per-computer":
                naam = rest[0] if rest and NAAM_PATROON.match(rest[0]) else None
                m = mainframe_map(rest[1] if naam and len(rest) > 1 else (rest[0] if rest and not naam else None))
                uit = wacht_per_computer(m, naam, wacht) if wacht else per_computer(m, naam, "--ververs" in argv)
            elif actie == "verspreid":
                uit = verspreid(mainframe_map(rest[0] if rest else None))
            else:
                uit = ontvangen(mainframe_map(rest[0] if rest else None))
        except Exception as fout:  # noqa: BLE001 - altijd JSON, nooit een waarde
            uit = {"ok": False, "fout": f"dat lukte niet ({_kort(fout)})"}
        print(json.dumps(uit, indent=1))
        return 0 if uit.get("ok") else 1
    if actie in ("heeft", "invullen"):
        naam = argv[2] if len(argv) > 2 else ""
        map_ = mainframe_map(argv[3] if len(argv) > 3 else None)
        with _kanaal_voor(actie, map_):
            if actie == "heeft":
                print("ja" if NAAM_PATROON.match(naam) and heeft(map_, naam) else "nee")
                return 0
            return invullen(map_, naam, dienst)
    if actie in COMPUTER_ACTIES:
        return _computer_actie(actie, argv)
    if actie == "bedrijf-nakijken":
        try:
            lekt = bedrijfsmap_lekt(mainframe_map(argv[2] if len(argv) > 2 else None))
        except SleutelFout as fout:
            print(json.dumps({"fout": str(fout)}, ensure_ascii=False))
            return 1
        print(json.dumps({"persoonlijk": lekt}, ensure_ascii=False))
        return 1 if lekt else 0
    rest = [a for a in argv[2:] if not a.startswith("--")]
    map_ = mainframe_map(rest[0] if rest else None)
    # Eigen sleutel per computer: werkt deze computer al met zijn eigen bestand, dan doen deze commando's dat ook.
    with _kanaal_voor(actie, map_):
        return _hoofdactie(actie, argv, map_)


COMPUTER_ACTIES = ("computers", "ronde", "goedkeuren", "intrekken", "reset", "herstelcode-nieuw",
                   "herstelcode-bewaard", "nieuwe-computer", "herstelcode", "afronden", "schijf", "niet-hier",
                   "wel-hier")


def _computer_actie(actie: str, argv: list[str]) -> int:
    """Eigen sleutel per computer (10 dec 2026). Altijd JSON, nooit een sleutelwaarde; alleen herstelcode-nieuw
    en intrekken geven een keer de nieuwe herstelcode (de blokkade sleutels-niet-tonen weigert die in een gesprek).
    herstelcode leest de herstelcode van stdin, nooit van de opdrachtregel."""
    rest = [a for a in argv[2:] if not a.startswith("--")]
    try:
        if actie == "schijf":
            uit = schijf()
        elif actie == "herstelcode-bewaard":
            uit = herstelcode_bewaard()
        elif actie == "goedkeuren":
            if len(rest) < 2:
                raise SleutelFout("gebruik: goedkeuren <computer-id> <code> [map] [--server]")
            uit = goedkeuren(mainframe_map(rest[2] if len(rest) > 2 else None), rest[0], rest[1],
                             server="--server" in argv)
        elif actie in ("niet-hier", "wel-hier"):
            if len(rest) < 2:
                raise SleutelFout(f"gebruik: {actie} <computer-id> NAAM [NAAM ...] [--map MAP]")
            m = argv[argv.index("--map") + 1] if "--map" in argv and argv.index("--map") + 1 < len(argv) else None
            namen = [n for n in rest[1:] if n != m]
            uit = niet_hier(mainframe_map(m), rest[0], namen, aan=actie == "niet-hier")
        elif actie == "intrekken":
            if not rest:
                raise SleutelFout("gebruik: intrekken <computer-id> [map] --ja")
            if "--ja" not in argv:
                raise SleutelFout("alleen met --ja")
            uit = intrekken(mainframe_map(rest[1] if len(rest) > 1 else None), rest[0])
        else:
            map_ = mainframe_map(rest[0] if rest else None)
            if actie == "computers":
                uit = computers(map_)
            elif actie == "ronde":
                uit = ronde(map_)
            elif actie in ("reset", "herstelcode-nieuw") and "--ja" not in argv:
                raise SleutelFout("alleen met --ja")
            elif actie == "reset":
                uit = reset(map_)
            elif actie == "herstelcode-nieuw":
                uit = herstelcode_nieuw(map_)
            elif actie == "nieuwe-computer":
                uit = nieuwe_computer(map_, server="--server" in argv)
            elif actie == "herstelcode":
                uit = met_herstelcode(map_, sys.stdin.readline())
            else:
                uit = afronden(map_, "--ja" in argv)
    except SleutelFout as fout:
        uit = {"ok": False, "fout": str(fout)}
    except Exception as fout:  # noqa: BLE001 - altijd JSON, nooit een waarde of traceback
        uit = {"ok": False, "fout": f"dat lukte niet ({type(fout).__name__}); er is niets veranderd"}
    print(json.dumps(uit, indent=1))
    return 1 if uit.get("ok") is False else 0


def _hoofdactie(actie: str, argv: list[str], map_: Path) -> int:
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
            if EIGEN_SLEUTEL_PER_COMPUTER and (computer_wortel(map_) / VERTROUWD).is_file():
                # Eigen sleutel per computer: eerst als herstelcode proberen, daarna als oude hoofdsleutel.
                try:
                    uit = met_herstelcode(map_, sleutel)
                    print(json.dumps({"ok": True, "herstelcode": True, "bestanden": uit.get("teruggezet", {})}))
                    return 0
                except SleutelFout:
                    pass
            # De hoofdsleutel plakken kan ook met de schijf uit, zoals altijd (besluit 10 dec 2026, avond).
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
