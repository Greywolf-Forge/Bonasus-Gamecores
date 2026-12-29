# Building a GameCore from source

[Polski](#polski) · [English](#english) · [Commands](#commands)

## Polski

Zacznij od paczki źródłowej właściwego profilu i wydania. Po rozpakowaniu wskaż katalog z plikiem `sources.json`. Podkatalogi `linux` i `windows` odpowiadają dostępnym platformom. Paczka CoM 1.3.4 zawiera tylko wariant dla Linuksa i narzędzie `tools/stage-source-mod.py` do przygotowania danych moda. Sprawdź dołączone informacje o autorach i licencjach. [Skrypt](../tools/build.py) korzysta z przygotowanych źródeł x64. Oryginalny mod z DLL dla Windows 32-bit wymaga wcześniej [przeniesienia kodu](../SDK/Porter.md#polski) i sprawdzenia [adaptera](../ABI/).

Obie biblioteki budujemy na Linuksie x64. Do uruchomienia skryptu wystarczy Python 3.10 lub nowszy. Do kompilacji potrzebne są GCC, nagłówki pybind11 i pakiet programistyczny CPython dla docelowego systemu. Użyliśmy GCC 15.3, pybind11 3.0.4 i CPython 3.14.8. Dla Windows potrzebujesz MinGW-w64 i plików z pakietu CPython x64 NuGet. Ustaw `PY_WINDOWS` na katalog `tools` wewnątrz rozpakowanego pakietu. Szczegóły ścieżek znajdziesz [poniżej](#inputs). Jeśli Twój MinGW-w64 korzysta z MCF i linker nie znajduje `-lmcfgthread`, dodaj do polecenia dla Windows `--mingw-lib KATALOG`. Wskaż katalog zawierający `libmcfgthread.dll.a` lub `libmcfgthread.a`.

Dla BTS 3.19 i samodzielnego BUG 4.4 użyj paczki `bts319-source.zip`. Zawiera ona oba warianty Forge `fast`. Na Linuksie GCC optymalizuje kod podczas linkowania (LTO). Zainstaluj GNU Make i udostępnij `make` w `PATH`. Dla Windows skrypt wybiera ustawienia MinGW-w64 zapisane w `sources.json`.

Jeśli profil używa Boost.Thread, na Linuksie potrzebny jest również program `ar` z GNU binutils. Skrypt tworzy archiwum z dołączonych źródeł.

Polecenia tworzą osobne katalogi wynikowe. W razie błędu zajrzyj do pliku `.cpp.log` danej jednostki. Po zmianie kodu użyj nowego katalogu. Zmiana kompilatora lub bibliotek może zmienić sumę pliku wynikowego. Przed [pakowaniem](Packages.md#polski) porównaj wersję SDK i przetestuj bibliotekę z właściwym adapterem, łącznie z zapisem i ponownym wczytaniem gry. Samodzielna kompilacja nie dodaje pliku do listy wydań obsługiwanych przez grę.

## English

Start with the source bundle for your profile and release. Extract it and point the builder at the folder containing `sources.json`. Each supported target has a `linux` or `windows` subdirectory. CoM 1.3.4 includes only the Linux target and a tool to prepare the mod folder, `tools/stage-source-mod.py`. Check the author and licence notices in the bundle. [The builder](../tools/build.py) takes prepared x64 sources. Starting from a mod with a 32-bit Windows DLL requires [porting its code](../SDK/Porter.md#english) and checking the [adapter](../ABI/) first.

We build both targets on Linux x64. The script runs on Python 3.10 or later. Compiling a GameCore requires GCC, pybind11 headers and the CPython development files for the target. We used GCC 15.3, pybind11 3.0.4 and CPython 3.14.8. For Windows you need MinGW-w64 and the development files from the x64 CPython NuGet package. Set `PY_WINDOWS` to the `tools` folder inside the extracted package. See [inputs](#inputs) for the expected paths. If your MinGW-w64 uses MCF and the linker cannot find `-lmcfgthread`, add `--mingw-lib DIR` to the Windows command. Use the directory containing `libmcfgthread.dll.a` or `libmcfgthread.a`.

For BTS 3.19 and standalone BUG 4.4, use `bts319-source.zip`. It includes both builds of Forge `fast`. The Linux target uses GCC link-time optimization (LTO). Install GNU Make and put `make` on your `PATH`. The Windows target uses the MinGW-w64 settings in `sources.json`.

For profiles using Boost.Thread, Linux builds also need `ar` from GNU binutils. The script builds a static archive from the supplied sources.

Each command creates a new output directory. If compilation fails, check the corresponding `.cpp.log` file. Use a fresh directory after changing the source. Different compilers or libraries can change the resulting digest. Before [packaging](Packages.md#english), check the SDK version and test the library with its matching adapter, including saving and reloading the game. Building a local copy does not add it to the releases supported by the game.

## Inputs

| Variable | Required files |
| --- | --- |
| `SOURCE` | `sources.json`, `linux/`, `windows/` |
| `PYBIND11` | `pybind11/pybind11.h` |
| `PY_LINUX` | `include/python3.14/Python.h`, `lib/libpython3.14.so` |
| `PY_WINDOWS` | `include/Python.h`, `libs/python314.lib` |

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
