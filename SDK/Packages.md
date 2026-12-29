# GameCore packages

[Polski](#polski) · [English](#english) · [Index](../index.json)

## Polski

### Jak Bonasus wybiera bibliotekę?

Bonasus sprawdza sumę SHA-256 oryginalnego pliku `Assets/CvGameCoreDLL.dll`. Gdy mod nie ma własnej DLL ani pliku wersji reguł, używa reguł BTS. Dlatego sam BUG 4.4 i BUG z BULL mogą mieć identyczną nazwę katalogu i wymagać różnych bibliotek. Dwie wersje Realism Invictus mają osobne profile.

Dla [Chronicles of Mankind 1.3.4](../Mods/Chronicles-of-Mankind/1.3.4/) instalator zapisuje wersję źródeł w `Assets/BonasusGameCore.source`. W polu `original_dll_sha256` indeksu v1 ten profil przechowuje identyfikator reguł. Jest to SHA-256 ciągu ASCII `bonasus.gamecore.source.v1`, pojedynczego bajtu zero i zawartości tego pliku, w podanej kolejności. Jeśli w tym samym katalogu znajduje się oryginalna DLL, ma ona pierwszeństwo.

Każdy profil w [indeksie](../index.json) opisuje wersję moda, rewizję SDK, obsługiwane oryginalne DLL i wersję [ABI](../ABI/). Pakiet określa system, architekturę, tag wydania, rozmiar ZIP-a i dwie sumy SHA-256. Jedna dotyczy całego archiwum, druga samej biblioteki. Bonasus musi mieć zgodny adapter i rozpoznawać bibliotekę po sumie zapisanej w hoście lub na podstawie podpisanego zatwierdzenia aktualizacji. Dopisanie adresu do indeksu nie daje silnikowi obsługi nowego SDK.

Dla danego profilu, systemu i architektury można umieścić jeden ZIP w każdym wydaniu. Jeśli poprawiasz tylko licencję lub listę autorów, użyj tej samej biblioteki i nowego numeru wydania. Spośród pakietów z pasującą biblioteką Bonasus przy pobieraniu wybiera najwyższy numer, np. `gc-10` przed `gc-9`.

### Zmiana wersji

W Bonasusie od alfy 1.12 otwórz **Load a Mod** i zaznacz mod. Zielony znacznik oznacza, że masz zgodny GameCore. Strzałka pozwala go pobrać. Czerwony krzyżyk oznacza brak zgodnego zestawu. Jeśli katalog jest chwilowo niedostępny, możesz ponowić próbę lub grać na lokalnej bibliotece.

**Aktualizuj** pojawi się przy nowszej zgodnej bibliotece. **Wybierz wersję** pozwoli wrócić do wcześniejszej. Bonasus zachowuje pobrane wersje w katalogu danych użytkownika. Nie usuwa starszej biblioteki ani nie podmienia DLL w katalogu moda. Po wybraniu wersji zatwierdź mod przyciskiem OK. Poprawienie samych not licencyjnych nie zmienia aktywnej biblioteki.

### Przygotowanie wydania

Zatwierdzenie innej biblioteki dla tego samego SDK wymaga testów z hostem. Opiekun wydania dołącza wtedy podpis do wpisu w indeksie. Paker sprawdza jego format. Bonasus weryfikuje podpis i zgodność także przy uruchomieniu offline. [Format podpisu](#signature).

Użyj Pythona 3.10 lub nowszego. Uruchom polecenia z katalogu repozytorium. Przykład zakłada, że masz już zatwierdzone biblioteki dla swojego SDK. Paker nie kompiluje kodu. Każdy wydawany profil musi mieć w `input` oba pakiety, dla Linuksa x64 i Windows x64. Paker sprawdza komplet przed utworzeniem katalogu wynikowego.

```text
input/
  linux-amd64/bull182/
    libCvGameCoreDLL.so
    Notices/License.txt
  windows-amd64/bull182/
    X5GameCore.dll
    Notices/License.txt
```

1. Sprawdź identyfikator profilu i sumy oryginalnych DLL. Dla nowego SDK przygotuj osobny profil. Do każdego folderu `Notices` włóż komplet wymaganych licencji i informacji o autorach w formacie TXT, MD lub RTF.
2. Wybierz nowy numer wydania, np. `gc-2`, i wolny katalog wynikowy. Użyj [poleceń poniżej](#commands).
3. Porównaj nowy `dist/index.json` z dotychczasowym. Sprawdź pliki w ZIP-ach. Wykonaj [próbę w grze](README.md#polski) na każdym systemie. Do zgłoszenia zmian dołącz wyniki, szczególnie zapis i ponowne wczytanie.
4. Po akceptacji opublikuj sprawdzone ZIP-y w wydaniu o wybranym tagu. Pobierz je z GitHuba i powtórz kontrolę. Dopiero wtedy zaktualizuj publiczny indeks. Dla poprawki użyj kolejnego numeru. Zachowaj starsze pliki dla dotychczasowych wersji Bonasusa.

## English

### How does Bonasus pick a library?

Bonasus checks the SHA-256 of the original `Assets/CvGameCoreDLL.dll`. A mod with neither a DLL nor a source receipt uses the BTS rules. This is why standalone BUG 4.4 and BUG with BULL can use the same folder name and need different libraries. The two versions of Realism Invictus have separate profiles.

The [Chronicles of Mankind 1.3.4](../Mods/Chronicles-of-Mankind/1.3.4/) installer writes a source receipt to `Assets/BonasusGameCore.source`. For this profile the v1 index stores a rules identifier in `original_dll_sha256`. Compute SHA-256 over the ASCII string `bonasus.gamecore.source.v1`, one zero byte and the receipt contents, in that order. An original DLL in the same folder takes precedence.

Each [index](../index.json) profile lists the mod version, SDK revision, known original DLLs and [ABI](../ABI/) version. Each package lists its OS, architecture, release tag, ZIP size and two SHA-256 digests. One covers the archive, the other the library itself. Bonasus requires a matching adapter and a library digest pinned in the host or covered by a signed update approval. Adding a package to the index alone cannot enable a new SDK.

Each release can contain one ZIP per profile, operating system and architecture. To correct a license or credit, keep the library and use a new release number. When downloading, Bonasus picks the highest release number with a matching library, for example `gc-10` over `gc-9`.

### Changing versions

In Bonasus alpha 1.12 or later, open **Load a Mod** and select a mod. A green check means you already have a compatible GameCore. Click the arrow to download a missing one. A red cross means there is no compatible combination. If the catalog is unavailable, you can retry or play using an installed library.

**Update** appears when a newer compatible library is available. Use **Choose version** to switch back. Bonasus keeps downloads in your user data directory. It leaves older libraries and the original mod DLL in place. After choosing a version, confirm the mod with OK. A release that only updates notices leaves the active library unchanged.

### Preparing a release

A different library for the same SDK must pass compatibility testing with the host. A release maintainer then attaches a signature to the index entry. The packer checks its format. Bonasus checks the signature and compatibility, including on offline launches. See the [signature format](#signature).

Use Python 3.10 or later. Run the commands from the repository root. This example starts with qualified libraries for your SDK. The packer does not compile them. Include both Linux x64 and Windows x64 packages in `input` for every profile in this release. The packer checks for both before creating the output directory.

```text
input/
  linux-amd64/bull182/
    libCvGameCoreDLL.so
    Notices/License.txt
  windows-amd64/bull182/
    X5GameCore.dll
    Notices/License.txt
```

1. Check the profile ID and the original DLL digests. Give a new SDK its own profile. Include all required licences and credits in each `Notices` directory as TXT, MD or RTF files.
2. Pick a fresh release number such as `gc-2` and a new output directory. Run the [commands below](#commands).
3. Compare `dist/index.json` with the current index. Review each ZIP. Run the [in-game test](README.md#english) on each platform. Include the results in your pull request, especially the save and reload test.
4. Once approved, publish the tested ZIPs under the chosen tag. Download them from GitHub and check them again before updating the public index. Use a new number for a fix. Keep earlier files available for older versions of Bonasus.

## Commands

```sh
python3 tools/packages.py check
python3 -m unittest discover -s tools
python3 tools/packages.py build gc-2 input dist
python3 tools/packages.py --index dist/index.json check gc-2 dist
```

```text
https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/<release>/<id>-<os>-<arch>.zip
```

## Signature

`signature` is an optional index field, outside `GameCore.json`. It contains a 64-byte Ed25519 signature encoded as 128 lowercase hex digits. The message consists of the following UTF-8 lines in order, each terminated by a single LF, including the last line.

```text
Bonasus GameCore v1
<profile id>
<original DLL SHA-256>
<host's baseline library SHA-256>
<os>
<arch>
<release>
<library_sha256>
<sha256>
<size in decimal bytes>
```

Digests use lowercase hexadecimal. The approval is specific to one original DLL, SDK baseline, platform and archive. It cannot grant support for another mod or a new adapter. Keep signing keys outside the repository and build jobs.
