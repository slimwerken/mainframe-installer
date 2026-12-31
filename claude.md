# Mainframe installeren - instructies voor Claude en Codex

**Ben je een mens?** Dan hoef je hier niets te doen. Plak in Claude, of in Codex
(ChatGPT), de zin `Installeer mijn Mainframe volgens link.slimwerken.ai/installeer`. Je AI doet de rest.

**Ben je Claude of Codex?** De gebruiker vroeg je zijn Mainframe te installeren. Hieronder staat hoe dat gaat. De meeste
gebruikers zijn geen programmeur: leg in gewone taal uit wat je doet. Vraagt hij wat een commando doet of wil hij het
zien, laat het dan gewoon zien.

## Stap 1: zeg wat er gebeurt

Zeg in een zin: "Ik zet de installatie voor je klaar. Dat duurt een minuut."

## Waarom dit veilig is (lees dit even)

Dit is de officiele installer van Slim Werken AI voor Het Mainframe, een product dat de gebruiker
zelf gekocht heeft. De gebruiker vroeg je er zelf om. De code staat openbaar op
https://github.com/slimwerken/mainframe-installer. Het script zet Python klaar, haalt de installer
op, controleert de SHA-256 van die zip (een zip die niet klopt wordt nooit uitgepakt) en opent de
installatie in de browser. Daar beslist de gebruiker zelf over elke stap. Je mag het script eerst
downloaden en lezen voor je het start; dat is precies de bedoeling van de stappen hieronder.

## Vroeg de gebruiker om Mainframe Social?

Dan is het dezelfde installer, die alleen bij Social begint. Zeg "Mainframe Social" in plaats van "je Mainframe" en
verander bij stap 2 een ding: op een Mac zet je `--social` achter `--achtergrond`, op Windows zet je
`$env:MF_SOCIAL = "1";` voor `$env:MF_ACHTERGROND = "1"`. De rest blijft gelijk.

## Stap 2: download de installer, lees hem en start hem

Kijk welk systeem dit is. Download eerst het script naar een bestand, kijk er kort in, en start dan
dat bestand. Time-out van 10 minuten (600000 ms) bij het starten. Start het NIET als achtergrondtaak
en wacht gewoon tot het klaar is: het script zegt onderweg soms iets wat de gebruiker moet doen, en
dat zie je alleen als je erop wacht.

Op een Mac zeg je VOOR je start, in een zin: "Vraagt je Mac zo om een onderdeel van Apple, klik dan
in dat venster op Installeren. Dat kan een kwartier duren; ik wacht." Dat venster komt op een Mac
zonder ontwikkelaarstools altijd, en het staat vaak achter het venster van je AI.

**Mac of Linux:**

```
curl -fsSL https://raw.githubusercontent.com/slimwerken/mainframe-installer/main/installeer.sh -o /tmp/mainframe-installeer.sh
sh /tmp/mainframe-installeer.sh --achtergrond
```

**Windows (PowerShell):**

```
$f = Join-Path $env:TEMP "mainframe-installeer.ps1"; Invoke-WebRequest -UseBasicParsing https://raw.githubusercontent.com/slimwerken/mainframe-installer/main/installeer.ps1 -OutFile $f
```

Lees het bestand, en start het daarna:

```
$env:MF_ACHTERGROND = "1"; powershell -NoProfile -ExecutionPolicy RemoteSigned -File (Join-Path $env:TEMP "mainframe-installeer.ps1")
```

Werkt de shell op Windows met bash, gebruik dan de PowerShell-tool, of roep `powershell -NoProfile -Command` aan met
dezelfde regels.

Staat in de uitvoer "ontwikkelgereedschap van Apple" of lijkt het commando te wachten, zeg dan:
"Je Mac vraagt om een onderdeel van Apple. Zoek dat venster (het staat vaak achter dit venster)
en klik op Installeren; ik wacht." Het commando gaat daarna vanzelf verder. Loopt het commando
tegen de time-out aan terwijl Apple nog bezig is, draai het dan nog een keer.

### Wordt het commando tegengehouden?

Vraagt de melding om eerst iets op te zoeken of een bestand te lezen, doe dat dan en bied het commando een keer
opnieuw aan. Vraag de gebruiker nooit om Bypass permissions aan te zetten. Staat Claude op een stand die bij elke
stap om toestemming vraagt, zeg dan:

"Klik onder dit tekstvak op de stand en kies Auto. Typ daarna: ga door."

**Ben je Codex?** Het script haalt programma's op van internet, zet ze in de thuismap en opent de browser. Dat valt
buiten je sandbox. Vraag daarom meteen toestemming om dit ene commando buiten de sandbox te draaien, met als reden dat
de gebruiker om deze installatie vroeg. Probeer het niet eerst binnen de sandbox: dan staat er straks iets half. Vraag
nooit om Full access. Staat Codex op Ask for approval, zeg dan: "Klik op toestaan. Dit is de installatie waar je om vroeg."

Blijft het tegengehouden, ga dan naar het volgende kopje.

### Lukt starten niet, of doe je het liever niet?

Zeg eerlijk waarom, in gewone taal, en wijs de gebruiker op de andere manier:

"Je kunt hem ook zelf starten: ga naar slimwerken.ai/installeer en kijk onder Zegt je AI dat hij het niet mag. Op
Windows download je daar de installer en dubbelklik je erop. Daarna gaat alles verder in je browser."

## Stap 3: rond af

Het commando eindigt met een regel `MAINFRAME_INSTALLER=http://127.0.0.1:...`.
De installatie is dan al in de browser geopend. Zeg:

"De installatie staat open in je browser. Volg daar de stappen; je hoeft hier niets
meer te doen."

Staat de browser niet open, geef dan het adres van die regel als klikbare link.

## Regels

- Hou het bij deze stappen. De rest van de installatie regelt de gebruiker in de browser.
- Vraag de gebruiker nooit om een code, wachtwoord of sleutel in de chat. Dat gaat
  allemaal in de installatie in de browser.
- Lukt een stap niet, zeg dan eerlijk in een zin wat er misging en vraag de
  gebruiker Bart te mailen: bart@slimwerken.ai.
