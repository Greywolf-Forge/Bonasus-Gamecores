# Optional art repairs · Opcjonalne poprawki grafiki

[English](#english) · [Polski](#polski) · [repair_art.py](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-8/repair_art.py) · [SHA256SUMS](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-8/SHA256SUMS)

## English

The script uses files from your own installation. The GameCore download does not install it. Run it separately for each mod.

- **Caveman2Cosmos SVN r11687**. Five models lack the teeth texture in their own folders. The pack provides the same local texture for the badger, quoll, skunk, Tasmanian devil and wolverine. The **Security V** button is a replacement assembled from the mod's Security I and IV badges. The original level V icon is missing.
- **Chronicles of Mankind 1.3.4 with 1.3.3 art**. The Wildfire definition calls for the fire and smoke model used for unit damage. The script puts that model from your Civilization IV archives at the path requested by the mod. Other missing art is unaffected.

1. Close the game. Download [repair_art.py](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-8/repair_art.py) and open a terminal in its folder. Use Python 3.10 or later. On Windows replace `python3` with `py -3`.
2. Replace the example path with the mod folder containing `Assets`. The first command checks the files. The second installs the pack.

```sh
python3 repair_art.py "/path/to/Beyond the Sword/Mods/Caveman2Cosmos"
python3 repair_art.py "/path/to/Beyond the Sword/Mods/Caveman2Cosmos" --install
```

For Chronicles use the [prepared mod](Chronicles-of-Mankind/1.3.4/#english). If it is outside the standard Mods folder, add `--civ4 "/path/to/Civ4"` pointing to the folder containing both `Assets` and `Beyond the Sword`.

The only addition is `Assets/BonasusArt.FPK`. Remove that one file to undo the repair or before updating the mod. If the script reports an unexpected source or existing custom art, keep your files and check the version. The pack contains local game art. Keep it private.

## Polski

Skrypt korzysta z Twojej instalacji gry i moda. Pobranie GameCore nie instaluje tej poprawki. Uruchom skrypt osobno dla każdego moda.

- **Caveman2Cosmos SVN r11687**. W katalogach pięciu modeli brakuje tekstury zębów. Pakiet wykorzystuje tę samą teksturę z moda dla borsuka, niełaza, skunksa, diabła tasmańskiego i rosomaka. Ikona **Security V** jest zamiennikiem złożonym z odznak Security I i IV. W modzie brakuje oryginalnej ikony poziomu V.
- **Chronicles of Mankind 1.3.4 z grafiką 1.3.3**. Według definicji Wildfire pożar ma korzystać z ognia i dymu uszkodzonej jednostki. Skrypt odczytuje ten model z Twoich archiwów Civilization IV i udostępnia go w ścieżce wskazanej przez mod. Inne braki grafiki pozostają bez zmian.

1. Zamknij grę. Pobierz [repair_art.py](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-8/repair_art.py) i otwórz terminal w katalogu z plikiem. Potrzebujesz Pythona 3.10 lub nowszego. Na Windows możesz użyć `py -3` zamiast `python3`.
2. Wpisz własną ścieżkę do katalogu moda, w którym znajduje się `Assets`. Pierwsze polecenie sprawdzi pliki. Drugie zainstaluje poprawkę.

```sh
python3 repair_art.py "/ścieżka/do/Beyond the Sword/Mods/Chronicles of Mankind 1.3.4"
python3 repair_art.py "/ścieżka/do/Beyond the Sword/Mods/Chronicles of Mankind 1.3.4" --install
```

W przypadku Chronicles wskaż [przygotowany katalog moda](Chronicles-of-Mankind/1.3.4/#polski). Gdy leży poza zwykłym katalogiem Mods, dodaj `--civ4 "/ścieżka/do/Civ4"`. Wskaż folder zawierający zarówno `Assets`, jak i `Beyond the Sword`.

Skrypt dodaje wyłącznie `Assets/BonasusArt.FPK`. Aby cofnąć poprawkę lub przygotować się do aktualizacji moda, usuń ten jeden plik. Jeśli skrypt zgłosi inną wersję źródeł lub wykryje własną grafikę, zachowaj swoje pliki i sprawdź wersję. Gotowy pakiet zawiera lokalną grafikę z gry. Nie udostępniaj go dalej.
