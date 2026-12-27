# GameCore packages

[Polski](#polski) · [English](#english) · [Index](../index.json)

## Polski

### Jak Bonasus wybiera bibliotekę?

Bonasus sprawdza sumę SHA-256 oryginalnego pliku `Assets/CvGameCoreDLL.dll`. Gdy mod nie ma własnej DLL, używa reguł BTS. Dlatego sam BUG 4.4 i BUG z BULL mogą mieć identyczną nazwę katalogu i wymagać różnych bibliotek. Dwie wersje Realism Invictus mają osobne profile.

Każdy profil w [indeksie](../index.json) opisuje wersję moda, rewizję SDK, obsługiwane oryginalne DLL i wersję [ABI](../ABI/). Pakiet określa system, architekturę, tag wydania, rozmiar ZIP-a i dwie sumy SHA-256. Jedna dotyczy całego archiwum, druga samej biblioteki. Bonasus musi mieć zgodny adapter i znać sumę danej biblioteki. Dopisanie adresu do indeksu nie daje silnikowi obsługi nowego SDK.

Dla danego profilu, systemu i architektury można umieścić jeden ZIP w każdym wydaniu. Jeśli poprawiasz tylko licencję lub listę autorów, użyj tej samej biblioteki i nowego numeru wydania. Spośród pakietów z pasującą biblioteką Bonasus przy pobieraniu wybiera najwyższy numer, np. `gc-10` przed `gc-9`.

### Przygotowanie wydania

Użyj Pythona 3.10 lub nowszego. Uruchom polecenia z katalogu repozytorium. Przykład zakłada, że masz już zatwierdzone biblioteki dla swojego SDK. Paker nie kompiluje kodu. W `input` umieść tylko profile i systemy, które wydajesz.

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

Bonasus checks the SHA-256 of the original `Assets/CvGameCoreDLL.dll`. A mod without a DLL uses the BTS rules. This is why standalone BUG 4.4 and BUG with BULL can use the same folder name and need different libraries. The two versions of Realism Invictus have separate profiles.

Each [index](../index.json) profile lists the mod version, SDK revision, known original DLLs and [ABI](../ABI/) version. Each package lists its OS, architecture, release tag, ZIP size and two SHA-256 digests. One covers the archive, the other the library itself. Bonasus needs a matching adapter and a known library digest. Adding a package to the index alone cannot enable a new SDK.

Each release can contain one ZIP per profile, operating system and architecture. To correct a license or credit, keep the library and use a new release number. When downloading, Bonasus picks the highest release number with a matching library, for example `gc-10` over `gc-9`.

### Preparing a release

Use Python 3.10 or later. Run the commands from the repository root. This example starts with qualified libraries for your SDK. The packer does not compile them. Put only the profiles and platforms you are releasing in `input`.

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
