# GameCore SDK porter

[Polski](#polski) · [English](#english) · [Przykłady / Examples](#examples) · [tools/port.py](../tools/port.py)

## Polski

Porter przygotowuje z kodu C++ moda dwa zestawy źródeł x64, dla Linuksa i Windows. Jeśli chcesz tylko zagrać, skorzystaj z **Load a Mod** w Bonasusie. Jeśli chcesz przebudować wydaną bibliotekę, zacznij od [gotowych źródeł x64](../README.md#gc-7) i [instrukcji budowania](Build.md#polski).

### Co przygotować

- Linux x64, Python 3.10 lub nowszy i Git w `PATH`. Uruchom polecenia z katalogu głównego tego repozytorium.
- BTS 3.19 z oryginalnym SDK w `Beyond the Sword/CvGameCoreDLL`.
- Katalog moda z oryginalną biblioteką `Assets/CvGameCoreDLL.dll` dla Windows 32-bit oraz odpowiadający jej kod C++. Domyślnie porter szuka go w `CvGameCoreDLL` wewnątrz moda. Przy osobnym pobraniu źródeł wskaż przez `--sdk` katalog zawierający `CvGame.cpp`. Zachowaj oryginalne nazwy, wielkość liter, kodowanie i zakończenia linii.
- Z wydania `gc-1` pobierz [bts319-source.zip](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-1/bts319-source.zip) i [sumę SHA-256](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-1/bts319-source.zip.sha256). Połóż oba pliki obok siebie. Zostaw ZIP w całości. Porter odczyta z niego wspólne elementy obsługi x64.

### Od źródeł do testu

Wykonaj [przykład](#examples) z własnymi ścieżkami. Wskaż nowy katalog poza grą i źródłami. Porter działa lokalnie, czyta pliki wejściowe i nie uruchamia DLL ani Makefile moda. Czyta też listę źródeł z projektu Visual C++, jeśli wybierzesz `--vcproj`. Rozpoznaje wersję po SHA-256 oryginalnej biblioteki. Dla [znanych profili](#profiles) sprawdza też zgodność plików SDK i wyników konwersji z [zapisanymi sumami](../tools/porter/inputs.json).

Przy błędzie `mod SDK` sprawdź rewizję kodu i zakończenia linii. Przy błędzie `overlapping` sprawdź wskazany plik. Kod moda i zmiany potrzebne na x64 dotyczą tego samego fragmentu. Zachowaj działanie moda, dodaj test i zgłoś potrzebną zmianę w porterze.

Dla pochodnych K-Mod i Better BTS AI zacznij od [trybu lokalnego](Build.md#lokalne-gamecore--local-gamecores) z `--compatible-with`. Dla nowego profilu z własną DLL podaj `--candidate` i nowy identyfikator z małych liter i cyfr, zaczynający się literą. Porter przyjmuje pliki `.cpp`, `.h` i `.inl` bezpośrednio w katalogu SDK. Sprawdź listę plików w `sources.json`. Projekty z podkatalogami, dodatkowymi zależnościami lub innym układem SDK mogą wymagać dalszej pracy. Opcje dla nowych profili opisuje [tabela](#options).

Po konwersji sprawdź `linux/`, `windows/` i `sources.json`. Ustaw ścieżki kompilatora i bibliotek według [instrukcji budowania](Build.md#polski). Przekaż katalog wyniku jako `SOURCE`. Zachowaj informacje o autorach i licencjach z oryginalnego SDK oraz moda. Katalog `Notices/` obejmuje tylko wspólne składniki.

Nowy profil wymaga zgodnego [adaptera](../ABI/#polski), weryfikacji formatu zapisu i [testów w grze](README.md#polski). Porter nie instaluje biblioteki ani nie dodaje jej do indeksu. Do zgłoszenia dołącz rewizję źródeł, opcje, wersje narzędzi i wynik próby. Nie dołączaj plików gry.

## English

The porter takes a mod’s C++ SDK and prepares x64 sources for Linux and Windows. To play, use **Load a Mod** in Bonasus. To rebuild a published library, start with the [x64 source bundles](../README.md#gc-7) and the [build guide](Build.md#english).

### What you need

- Linux x64, Python 3.10 or later and Git on `PATH`. Run the commands from the root of this repository.
- BTS 3.19 with its original SDK in `Beyond the Sword/CvGameCoreDLL`.
- The mod directory with its original 32-bit Windows `Assets/CvGameCoreDLL.dll` and the C++ sources for that exact build. The default source directory is `CvGameCoreDLL` inside the mod. For a separate source checkout, point `--sdk` at the folder containing `CvGame.cpp`. Preserve filenames, case, encoding and line endings.
- Download [bts319-source.zip](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-1/bts319-source.zip) and its [SHA-256 checksum](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-1/bts319-source.zip.sha256) from `gc-1`. Keep them together. The porter reads the shared x64 support files directly from the ZIP.

### From source to testing

Follow the [example](#examples) with your own paths. Choose a new output directory outside the game and source trees. The porter works offline. It reads the inputs without running the mod’s DLL or Makefile. Use `--vcproj` to select files from a Visual C++ project. It identifies the original DLL by SHA-256. For [known profiles](#profiles) it also checks the SDK files and generated trees against [recorded digests](../tools/porter/inputs.json).

For a `mod SDK` mismatch, check the exact revision and line endings. An `overlapping` error identifies a file where the mod and the x64 port change the same section. Check the original behavior, add a test and propose a change to the porter.

For K-Mod and Better BTS AI derivatives, first try [a local build](Build.md#lokalne-gamecore--local-gamecores) with `--compatible-with`. For a new profile with its own DLL, use `--candidate` with a new ID of lowercase letters and digits, starting with a letter. The porter reads top-level `.cpp`, `.h` and `.inl` files. Review the list in `sources.json`. Nested projects, extra dependencies or a different SDK layout may need further work. See the [candidate options](#options).

Check `linux/`, `windows/` and `sources.json`. Set up compiler and library paths using the [build guide](Build.md#english). Use the output directory as `SOURCE`. Keep the credits and licence notices from the mod and original SDK. The generated `Notices/` covers shared components only.

A new profile requires a matching [adapter](../ABI/#english), save format checks and [gameplay tests](README.md#english). The porter leaves installation and the package index untouched. Include the source revision, options, tool versions and test results in your report. Leave game files out.

## Profiles

| SDK | ID |
| --- | --- |
| [BULL 1.2 build 182](../Mods/BULL/1.2-b182/) | `bull182` |
| [BUFFY 3.19.005](../Mods/BUFFY/3.19.005/) | `buffy005` |
| [Advanced Civ 1.13](../Mods/Advanced-Civ/1.13/) | `adv113` (18), `adv113wide` (48) |
| [K-Mod 1.46](../Mods/K-Mod/1.46/) | `kmod146` |
| [Better BTS AI 1.01](../Mods/Better-BTS-AI/1.01/) | `bbai101` (18), `bbai101wide` (48) |
| [RevolutionDCM 2.90 r687](../Mods/RevolutionDCM/2.90/) | `revdcm290` |
| [RevolutionDCM 3.00 preview r701](../Mods/RevolutionDCM/3.00-r701/) | `revdcm300` |
| [Dawn of Civilization 1.18.4](../Mods/Dawn-of-Civilization/1.18.4/) | `doc328824c5` |
| [Realism Invictus 3.81 r5563](../Mods/Realism-Invictus/3.81-r5563/) | `ri5563` |
| [Realism Invictus 4.0 r5681](../Mods/Realism-Invictus/4.0-r5681/) | `ri5681` |
| [Realism Invictus 4.01 r5685](../Mods/Realism-Invictus/4.01-r5685/) | `ri5685` |
| [Rhye’s and Fall of Civilization, BTS 3.19](../Mods/Rhyes-and-Fall-of-Civilization/) | `rfc319` |
| [The Road to War, BTS 3.19](../Mods/The-Road-to-War/) | `rtw319` |

**PL** · BTS 3.19 i samodzielny BUG 4.4 buduj bezpośrednio z `bts319-source.zip`. [RoM–AND r1091](../Mods/RoM-AND/r1091/) ma osobną recepturę z obsługą zapisu i Boost.Thread. Użyj `and1091-source.zip`. Dla [CoM 1.3.4](../Mods/Chronicles-of-Mankind/1.3.4/) wybierz `com134-source.zip`.

**EN** · Build BTS 3.19 and standalone BUG 4.4 directly from `bts319-source.zip`. [RoM–AND r1091](../Mods/RoM-AND/r1091/) has a separate recipe for its save format and Boost.Thread. Use `and1091-source.zip`. For [CoM 1.3.4](../Mods/Chronicles-of-Mankind/1.3.4/), use `com134-source.zip`.

**PL** · Jeśli SDK jest poza katalogiem moda, użyj `--sdk`. Dla innego limitu cywilizacji wskaż odpowiednią oryginalną DLL przez `--original`. BUFFY wymaga źródeł BULL 1.2 b182. Dla RevolutionDCM 3.00 r701 podaj też `--parent-sdk` z katalogiem `CvGameCoreDLL` K-Mod 1.40. Porter sprawdza każdą warstwę. Gotowe paczki źródłowe można budować bez ponownego łączenia warstw.

**EN** · Use `--sdk` for sources outside the mod directory. Use `--original` to supply a separate original DLL for a different civilization limit. BUFFY requires the BULL 1.2 b182 sources. For RevolutionDCM 3.00 r701, also pass the K-Mod 1.40 `CvGameCoreDLL` directory as `--parent-sdk`. The porter verifies each layer. The published source bundles already include the combined sources.

## Examples

**1.** Weryfikacja plików / Check the download

```sh
sha256sum -c bts319-source.zip.sha256
python3 tools/port.py --help
```

**2.** SDK w katalogu moda / SDK inside the mod

```sh
BTS="$HOME/Games/Civ4/Beyond the Sword"
MOD="$BTS/Mods/BUG Mod 4.4"
SOURCE="$PWD/out/bull182"
python3 tools/port.py "$BTS" "$MOD" bts319-source.zip "$SOURCE"
```

**3.** Osobne źródła / Separate checkout

```sh
SOURCE="$PWD/out/ri5681"
python3 tools/port.py "$BTS" "$BTS/Mods/Realism" bts319-source.zip "$SOURCE" \
  --sdk "$HOME/src/ri5681/CvGameCoreDLL"
```

**4.** Własny mod / Your own mod

```sh
SOURCE="$PWD/out/mymod12"
python3 tools/port.py "$BTS" "$BTS/Mods/My Mod" bts319-source.zip "$SOURCE" \
  --candidate mymod12 --sdk "$HOME/src/mymod12/CvGameCoreDLL"
```

**5.** Zbuduj wybrany wynik z katalogu repozytorium / Build the selected output from the repository root

[Ustaw zmienne / Set the variables](Build.md#inputs)

```sh
python3 tools/build.py "$SOURCE" linux out-linux --python "$PY_LINUX" --pybind11 "$PYBIND11" -j 4
python3 tools/build.py "$SOURCE" windows out-windows --python "$PY_WINDOWS" --pybind11 "$PYBIND11" -j 4
```

## Options

| `--candidate` | Polski | English |
| --- | --- | --- |
| `--feature NAME` | Dodaj symbol preprocesora używany przez mod. Opcję można powtarzać. | Add a preprocessor symbol used by the mod. Repeat for more symbols. |
| `--makefile` | Wybierz pliki na podstawie pojedynczego wiersza `Final_Release_OBJS = Final_Release/Nazwa.obj …` w `Makefile`. | Select units from one `Final_Release_OBJS = Final_Release/Name.obj …` line in `Makefile`. |
| `--vcproj` | Wybierz pliki z konfiguracji `Final Release\|Win32` w `CvGameCoreDLL.vcproj` zamiast `--makefile`. | Select sources from the `Final Release\|Win32` configuration in `CvGameCoreDLL.vcproj` instead of `--makefile`. |
| `--instantiate-xml` | Dodaj jawne konkretyzacje szablonów do wczytywania XML, jeśli wymaga tego SDK. | Add explicit template instantiations for XML loaders if required by the SDK. |
