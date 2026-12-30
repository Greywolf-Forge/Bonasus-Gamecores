# GameCore for your mod

[Polski](#polski) · [English](#english) · [Porter SDK / SDK porter](Porter.md) · [Budowanie / Building](Build.md) · [Lokalne GameCore / Local GameCores](Build.md#lokalne-gamecore--local-gamecores) · [Pakowanie / Packaging](Packages.md)

## Polski

### Czy potrzebuję własnego GameCore?

Otwórz folder wydanej wersji moda. Sprawdź, czy w `Assets` jest plik `CvGameCoreDLL.dll`.

- **Jest plik `BonasusGameCore.source`, brak DLL.** Plik identyfikuje reguły. Może należeć do [CoM](../Mods/Chronicles-of-Mankind/1.3.4/) albo do [lokalnego GameCore autora](Build.md#lokalne-gamecore--local-gamecores). Zachowaj go razem z modem.
- **Nie ma żadnego z tych plików.** Mod korzysta z GameCore BTS 3.19. Tak działa [BUG 4.4](../Mods/BUG/4.4/). Nadal warto sprawdzić skrypty Pythona, XML, interfejs i zapis gry.
- **Plik jest.** Sprawdź jego SHA-256. [BULL 1.2](../Mods/BULL/1.2-b182/) i sam BUG mogą znajdować się w tak samo nazwanym folderze. To zawartość DLL pozwala dobrać właściwy GameCore.

Zostaw oryginalną DLL na miejscu. W katalogu moda uruchom jedno z poniższych poleceń.

Linux

```sh
sha256sum Assets/CvGameCoreDLL.dll
```

Windows PowerShell

```powershell
(Get-FileHash -Algorithm SHA256 -LiteralPath '.\Assets\CvGameCoreDLL.dll').Hash
```

Masz źródła C++ i oryginalną DLL swojego moda? [Przygotuj kod x64 porterem](Porter.md#polski).

### Własna dystrybucja

W Bonasusie od 0.1.4-alpha możesz korzystać z wbudowanych adapterów dla K-Mod 1.46 i Better BTS AI 1.01, w tym wariantu 48 cywilizacji dla Better BTS AI. [Zbuduj i zainstaluj lokalny GameCore](Build.md#lokalne-gamecore--local-gamecores). Działa również z nowym modem bez oryginalnej biblioteki x86. Nie musisz zgłaszać moda do katalogu. Zasady udostępniania źródeł zależą od użytych licencji. Własne, dynamicznie wczytywane adaptery pozostają poza zakresem tej wersji.

### Jak zgłosić nową wersję do katalogu?

[Otwórz zgłoszenie](https://github.com/Greywolf-Forge/Bonasus-Gamecores/issues/new). Podaj nazwę i dokładną wersję moda, system oraz wynik polecenia. Jeśli mod nie ma własnej DLL, wystarczy informacja, że używa BTS. Nie załączaj plików gry.

Jeśli utrzymujesz własną DLL, podaj też odnośnik do źródeł dla tej wersji, rewizję, ustawienia kompilacji i licencję. Zaznacz zmiany formatu zapisu, funkcji dostępnych w Pythonie i stałych SDK. To pomaga ustalić, czy wystarczy istniejący [adapter](../ABI/), czy potrzebne są również zmiany w silniku.

### Jak sprawdzić zgodność?

1. Na kopii zapisu z oryginalnego BTS z tym samym modem sprawdź gracza, rok, miasta i jednostki.
2. Uruchom też nową partię z menu. Wykonaj ruch, sprawdź funkcję charakterystyczną dla moda i rozegraj dwie tury.
3. Zapisz grę, zamknij program, uruchom go ponownie, wczytaj zapis i rozegraj następną turę.

Opisz, jak gra powinna się zachować i co się stało. Podaj wersję Bonasusa, nazwę mapy, turę i kroki odtworzenia. Napisz, jak uruchamiasz Bonasusa.

- Natywnie na Linuksie — podaj dystrybucję i jej wersję.
- Natywnie na Windowsie — podaj wersję Windows.
- Wersja Windows pod Wine — podaj dystrybucję Linuksa i wersję Wine.

Przed wklejeniem fragmentu logu usuń prywatne ścieżki.

## English

### Does my mod need its own GameCore?

Open the folder of the mod version you released. Look for `Assets/CvGameCoreDLL.dll`.

- **Source receipt only.** Keep `BonasusGameCore.source` with the mod. This file can identify [CoM](../Mods/Chronicles-of-Mankind/1.3.4/) or a [local GameCore](Build.md#lokalne-gamecore--local-gamecores) distributed by the author.
- **Neither file.** Your mod uses the BTS 3.19 GameCore, just like [BUG 4.4](../Mods/BUG/4.4/). Test your Python scripts, XML, interface and saved games as well.
- **DLL present.** Check its SHA-256. [BULL 1.2](../Mods/BULL/1.2-b182/) and standalone BUG can use the same folder name. The contents of the DLL tell Bonasus which GameCore to use.

Leave the original DLL in place. Run one of these commands from the mod folder.

Linux

```sh
sha256sum Assets/CvGameCoreDLL.dll
```

Windows PowerShell

```powershell
(Get-FileHash -Algorithm SHA256 -LiteralPath '.\Assets\CvGameCoreDLL.dll').Hash
```

Have your mod’s C++ sources and original DLL? [Prepare x64 sources with the porter](Porter.md#english).

### Independent distribution

Bonasus 0.1.4-alpha introduces local builds for SDKs compatible with K-Mod 1.46 or Better BTS AI 1.01, including the 48 civilization variant of Better BTS AI. [Build and install a local GameCore](Build.md#lokalne-gamecore--local-gamecores), even for a new mod without an original x86 DLL. Catalog registration is optional. Your source distribution obligations depend on the licences involved. This version uses the adapters built into the player.

### How do I request a catalog entry?

[Open an issue](https://github.com/Greywolf-Forge/Bonasus-Gamecores/issues/new). Include the mod name, exact version, operating system and command output. If your mod uses the BTS GameCore, say so. Please leave game files out of the report.

If you maintain a custom DLL, include a link to the matching sources, revision, build settings and licence. Mention changes to the save format, Python bindings and SDK constants. This helps us tell whether an existing [adapter](../ABI/) will work or the engine also needs changes.

### How do I test compatibility?

1. Load a copy of a save made with the original BTS and the same mod. Check the player, year, cities and units.
2. Also start a new game from the menu. Move a unit, try a feature specific to the mod and play two turns.
3. Save the game, quit the application, start it again, load the save and play another turn.

Describe what you expected and what happened. Include the Bonasus version, map, turn and steps to reproduce the problem. Let us know which setup you used.

- Native Linux — distribution and version
- Native Windows — Windows version
- Windows build under Wine — Linux distribution and Wine version

Remove private paths from any log excerpt.
