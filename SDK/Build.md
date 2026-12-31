# Building a GameCore from source

[Polski](#polski) · [English](#english) · [Commands](#commands)

## Polski

Zacznij od paczki źródłowej właściwego profilu i wydania. Po rozpakowaniu wskaż katalog z plikiem `sources.json`. Podkatalogi `linux` i `windows` odpowiadają dostępnym platformom. Paczka CoM 1.3.4 zawiera tylko wariant dla Linuksa i narzędzie `tools/stage-source-mod.py` do przygotowania danych moda. Sprawdź dołączone informacje o autorach i licencjach. [Skrypt](../tools/build.py) korzysta z przygotowanych źródeł x64. Oryginalny mod z DLL dla Windows 32-bit wymaga wcześniej [przeniesienia kodu](../SDK/Porter.md#polski) i sprawdzenia [adaptera](../ABI/).

Obie biblioteki budujemy na Linuksie x64. Do uruchomienia skryptu wystarczy Python 3.10 lub nowszy. Do kompilacji potrzebne są GCC, nagłówki pybind11 i pakiet programistyczny CPython dla docelowego systemu. Użyliśmy GCC 15.3, pybind11 3.0.4 i CPython 3.14.8. Dla Windows potrzebujesz MinGW-w64 i plików z pakietu CPython x64 NuGet. Ustaw `PY_WINDOWS` na katalog `tools` wewnątrz rozpakowanego pakietu. Szczegóły ścieżek znajdziesz [poniżej](#inputs). Jeśli Twój MinGW-w64 korzysta z MCF i linker nie znajduje `-lmcfgthread`, dodaj do polecenia dla Windows `--mingw-lib KATALOG`. Wskaż katalog zawierający `libmcfgthread.dll.a` lub `libmcfgthread.a`.

Dla BTS 3.19 i samodzielnego BUG 4.4 użyj paczki `bts319-source.zip`. Zawiera ona oba warianty Forge `fast`. Na Linuksie GCC optymalizuje kod podczas linkowania (LTO). Zainstaluj GNU Make i udostępnij `make` w `PATH`. Dla Windows skrypt wybiera ustawienia MinGW-w64 zapisane w `sources.json`.

Jeśli profil używa Boost.Thread, na Linuksie potrzebny jest również program `ar` z GNU binutils. Skrypt tworzy archiwum z dołączonych źródeł.

Profil FASTBuild (`c2c11687`) wymaga też nagłówków Boost 1.89.0 i sparsehash 2.0.4 oraz statycznego Xerces-C 3.3.0 dla docelowego systemu. Dodaj do polecenia `--boost "$BOOST_INCLUDE" --sparsehash "$SPARSEHASH_INCLUDE" --xerces "$XERCES_PREFIX"`. Katalog Xerces powinien zawierać `include/xercesc` i `lib64/libxerces-c.a` albo `lib/libxerces-c.a`. Parametry CMake są podane [poniżej](#xerces-c).

Polecenia tworzą osobne katalogi wynikowe. W razie błędu zajrzyj do pliku `.cpp.log` danej jednostki. Po zmianie kodu użyj nowego katalogu. Zmiana kompilatora lub bibliotek może zmienić sumę pliku wynikowego. Przed [pakowaniem](Packages.md#polski) porównaj wersję SDK i przetestuj bibliotekę z właściwym adapterem, łącznie z zapisem i ponownym wczytaniem gry. Samodzielna kompilacja nie dodaje pliku do listy wydań obsługiwanych przez grę.

## English

Start with the source bundle for your profile and release. Extract it and point the builder at the folder containing `sources.json`. Each supported target has a `linux` or `windows` subdirectory. CoM 1.3.4 includes only the Linux target and a tool to prepare the mod folder, `tools/stage-source-mod.py`. Check the author and licence notices in the bundle. [The builder](../tools/build.py) takes prepared x64 sources. Starting from a mod with a 32-bit Windows DLL requires [porting its code](../SDK/Porter.md#english) and checking the [adapter](../ABI/) first.

We build both targets on Linux x64. The script runs on Python 3.10 or later. Compiling a GameCore requires GCC, pybind11 headers and the CPython development files for the target. We used GCC 15.3, pybind11 3.0.4 and CPython 3.14.8. For Windows you need MinGW-w64 and the development files from the x64 CPython NuGet package. Set `PY_WINDOWS` to the `tools` folder inside the extracted package. See [inputs](#inputs) for the expected paths. If your MinGW-w64 uses MCF and the linker cannot find `-lmcfgthread`, add `--mingw-lib DIR` to the Windows command. Use the directory containing `libmcfgthread.dll.a` or `libmcfgthread.a`.

For BTS 3.19 and standalone BUG 4.4, use `bts319-source.zip`. It includes both builds of Forge `fast`. The Linux target uses GCC link-time optimization (LTO). Install GNU Make and put `make` on your `PATH`. The Windows target uses the MinGW-w64 settings in `sources.json`.

For profiles using Boost.Thread, Linux builds also need `ar` from GNU binutils. The script builds a static archive from the supplied sources.

The FASTBuild profile (`c2c11687`) also needs Boost 1.89.0 and sparsehash 2.0.4 headers and static Xerces-C 3.3.0 for the target system. Add `--boost "$BOOST_INCLUDE" --sparsehash "$SPARSEHASH_INCLUDE" --xerces "$XERCES_PREFIX"` to the build command. The Xerces prefix should contain `include/xercesc` and either `lib64/libxerces-c.a` or `lib/libxerces-c.a`. See [CMake options](#xerces-c).

Each command creates a new output directory. If compilation fails, check the corresponding `.cpp.log` file. Use a fresh directory after changing the source. Different compilers or libraries can change the resulting digest. Before [packaging](Packages.md#english), check the SDK version and test the library with its matching adapter, including saving and reloading the game. Building a local copy does not add it to the releases supported by the game.

## Inputs

| Variable | Required files |
| --- | --- |
| `SOURCE` | `sources.json`, `linux/`, `windows/` |
| `PYBIND11` | `pybind11/pybind11.h` |
| `PY_LINUX` | `include/python3.14/Python.h`, `lib/libpython3.14.so` |
| `PY_WINDOWS` | `include/Python.h`, `libs/python314.lib` |

### Xerces-C

| Target | CMake |
| --- | --- |
| Linux x64 and Windows x64 | `-DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_STANDARD=17 -DBUILD_SHARED_LIBS=OFF -Dnetwork=OFF -Dxmlch-type=char16_t -DCMAKE_INSTALL_LIBDIR=lib64` |
| Linux x64 | `-DCMAKE_POSITION_INDEPENDENT_CODE=ON -Dtranscoder=gnuiconv` |
| Windows x64 | `-DCMAKE_SYSTEM_NAME=Windows -DCMAKE_SYSTEM_PROCESSOR=x86_64 -DCMAKE_C_COMPILER=x86_64-w64-mingw32-gcc -DCMAKE_CXX_COMPILER=x86_64-w64-mingw32-g++ -Dtranscoder=windows` |

## Commands

From the extracted profile directory · W rozpakowanym katalogu profilu

```sh
SOURCE="$PWD"
python3 tools/build.py "$SOURCE" linux out-linux --python "$PY_LINUX" --pybind11 "$PYBIND11" -j 4
python3 tools/build.py "$SOURCE" windows out-windows --python "$PY_WINDOWS" --pybind11 "$PYBIND11" -j 4
```

| Target | Compiler | Library |
| --- | --- | --- |
| Linux x64 | `g++` | `out-linux/libCvGameCoreDLL.so` |
| Windows x64 | `x86_64-w64-mingw32-g++` | `out-windows/X5GameCore.dll` |

## Lokalne GameCore · Local GameCores

### Dla autora

Ta ścieżka jest dostępna od Bonasusa 0.1.4-alpha. Wymaga jednego z wbudowanych adapterów wymienionych poniżej. Wystarczy skopiować gotowe narzędzia razem z katalogiem `tools/porter` lub rozpakować odpowiednią paczkę źródłową z plikiem `tools/author.py`. Do budowy nie jest potrzebna prywatna kopia silnika, dostęp do sieci ani zgłoszenie moda do katalogu.

| Adapter | Baza | Limit cywilizacji |
| --- | --- | --- |
| `kmod146` | K-Mod 1.46 | 18 |
| `bbai101` | Better BTS AI 1.01 | 18 |
| `bbai101wide` | Better BTS AI 1.01 | 48 |

Najłatwiejszy pierwszy test to zmiana reguły gry w istniejącym pliku `CvPlayer.cpp`. Dla źródeł z osobnej kopii SDK zacznij od polecenia z `--compatible-with`. W przypadku rozpakowanej paczki źródłowej zacznij od `build.py`. Wybierz właściwy wariant przed kompilacją. Nazwa wariantu wpisana przy pakowaniu służy wyłącznie do identyfikacji.

Adapter zakłada tę samą deklarację klas, układ danych, punkty wejścia, wiązania, parametry kompilacji i zasady życia obiektów. Narzędzia kontrolują nagłówki, pliki pomocnicze, integrację DLL i XML oraz przepis budowy na każdą platformę. Zmiany w wybranych implementacjach `Cv*.cpp` pozostają po stronie autora. Zmiana nagłówka, nawet kosmetyczna, może wymagać nowej kwalifikacji. Jeśli zmiana wymaga innego adaptera lub funkcji silnika, ten tryb jej nie obsługuje.

Użyj stałego `--id` i zmieniaj `--version` przy aktualizacjach. Zmieniaj `--saves` przy każdej niezgodnej zmianie formatu zapisu. Stara wartość to deklaracja autora o zgodności zapisu, którą trzeba sprawdzić w grze na obu systemach. Przechowuj kopie starych zapisów poza katalogiem roboczym. Nowa gra, kilka tur, zapis, wyjście z procesu, wczytanie i dalsza gra to minimalna próba po zmianie biblioteki.

### For authors

Use Bonasus 0.1.4-alpha or later and one of the built-in adapters in the table above. Keep the complete tools directory, including `tools/porter`, or extract a supported source bundle containing `tools/author.py`. The process works offline without a private engine checkout or entry in the public catalog.

A first experiment can change a game rule in an existing `CvPlayer.cpp`. Use `--compatible-with` when starting from a separate SDK tree. For a prepared source bundle, begin with `build.py`. Choose the player limit through the build profile. The variant string supplied during packaging is a label.

Keep class layouts, interface bindings, entry points, build settings and object lifetimes compatible. The tools check headers, support files, DLL and XML integration and the build recipe for each target. Authors can change selected `Cv*.cpp` implementations. Even a cosmetic header edit can require new qualification. This workflow does not support a custom adapter or missing engine services.

Keep `--id` stable. Change `--version` for updates and change `--saves` for every incompatible save change. Reusing the save ID declares that an update can load those saves. Verify this on both systems. Back up previous saves separately. Start a game, play several turns, save, exit the process, reload and play further turns.

### Przykład · Example

W repozytorium z pełnym porterem, dla własnego drzewa SDK · In the full porter checkout, with a custom SDK tree

```sh
python3 tools/port.py "$BTS" "$MOD" "$STOCK_ZIP" "$SOURCE" --sdk "$MOD/CvGameCoreDLL" --compatible-with kmod146
```

Dla gotowego archiwum źródeł ustaw `SOURCE="$PWD"` w jego rozpakowanym katalogu · For the prepared source archive set `SOURCE="$PWD"` in the extracted profile directory

```sh
python3 tools/build.py "$SOURCE" linux local-linux --local --python "$PY_LINUX" --pybind11 "$PYBIND11" -j 4
python3 tools/build.py "$SOURCE" windows local-windows --local --python "$PY_WINDOWS" --pybind11 "$PYBIND11" -j 4
python3 tools/author.py package-v1 local-linux local-windows --id MyMod --version 1 --variant standard --saves rules1
```

**Instalacja.** Dla moda z oryginalną DLL dodaj w ostatnim poleceniu `--original "$MOD/Assets/CvGameCoreDLL.dll"` i zostaw tę DLL w modzie. Jeśli już korzystasz z pliku identyfikacji źródła, wskaż go przez `--original "$MOD/Assets/BonasusGameCore.source"`. Dla nowego moda bez DLL polecenie utworzy ten plik w `Assets`. Włącz zawartość katalogu `package-v1` do katalogu moda obok jego zasobów. Możesz dołączyć jedną lub obie wersje systemowe. Zachowaj starsze katalogi wersji do czasu sprawdzenia aktualizacji. W grze wybierz **Load a Mod**, nazwę moda i lokalną wersję. Przed potwierdzeniem porównaj SHA-256 z danymi autora. Zmiana biblioteki lub adaptera wymaga sprawdzenia nowej pary. Plik identyfikacyjny i sumy kontrolne nie dowodzą wiarygodności autora. Biblioteka działa jako kod natywny w procesie gry. Przed dystrybucją sprawdź licencje wykorzystanych źródeł i dołącz wymagane informacje.

**Installation.** For a mod with an existing DLL append `--original "$MOD/Assets/CvGameCoreDLL.dll"` to the final command and keep that DLL installed. Reuse an existing source marker with `--original "$MOD/Assets/BonasusGameCore.source"`. For a new mod without an x86 DLL the command creates that marker in `Assets`. Merge the contents of `package-v1` into the mod folder alongside its assets. You may include either or both platform builds. Keep older version folders until you have tested your update. In the player choose **Load a Mod**, the mod and its local version. Compare SHA-256 with the author's information before confirming. Recheck the pair when either the adapter or the library changes. The marker and checksums do not establish trust in the author. A GameCore runs native code in the game process. Check upstream licenses and provide the required notices and sources before distributing a mod.
