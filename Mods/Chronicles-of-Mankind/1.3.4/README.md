# Chronicles of Mankind 1.3.4

**Linux x64** · [GameCore](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-4/com134-linux-amd64.zip) · [Źródła i instalator / Sources and installer](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-4/com134-source.zip) · [SHA256SUMS](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-4/SHA256SUMS)

## Polski

Potrzebujesz własnej legalnej kopii *Civilization IV: Beyond the Sword* 3.19, zainstalowanego CoM 1.3.3 z grafiką i dźwiękami, programu Git oraz Pythona 3.10 lub nowszego. GameCore dla tego moda działa z Bonasusem 0.1.2-alpha na Linuksie x64.

1. Wypakuj `com134-source.zip` poza katalogiem gry. Wejdź do katalogu `com134` z plikiem `sources.json`.
2. Wykonaj polecenia z sekcji [Instalacja](#instalacja--setup). W ostatnim poleceniu podaj ścieżkę do swojego katalogu CoM 1.3.3, w którym jest folder `Assets`.
3. Przenieś `staged/Chronicles of Mankind 1.3.4` do `Beyond the Sword/Mods`. Zostaw plik `Assets/BonasusGameCore.source` i zachowaj starą DLL w katalogu 1.3.3.
4. W Bonasusie otwórz **Zaawansowane → Wczytaj mod** i pobierz GameCore. Przy instalacji ręcznej umieść `libCvGameCoreDLL.so` z paczki dla Linuksa w `Mods/Chronicles of Mankind 1.3.4/Assets`.

Instalator tworzy osobny katalog. Zachowuje ustawienia, media i wybór modułów z Twojej instalacji, a skrypty i XML bierze z przypiętej wersji 1.3.4. Poprawia ścieżki do modeli na podstawie zawartości archiwów oraz wybór gracza po rewolucji. W mediach 1.3.3 brakuje efektu suszy oraz modeli i ikon części nowych budynków, w tym straży pożarnej. Do testów używaj kopii zapisów.

## English

You need your own legitimate copy of *Civilization IV: Beyond the Sword* 3.19, an installation of CoM 1.3.3 with its graphics and sound, Git and Python 3.10 or later. This mod’s GameCore works with Bonasus 0.1.2-alpha on Linux x64.

1. Extract `com134-source.zip` outside the game directory. Open a terminal in the `com134` folder containing `sources.json`.
2. Run the [setup commands](#instalacja--setup). In the last command, substitute the path to your existing CoM 1.3.3 folder containing `Assets`.
3. Move `staged/Chronicles of Mankind 1.3.4` into `Beyond the Sword/Mods`. Keep `Assets/BonasusGameCore.source` and leave the old DLL in 1.3.3.
4. Open **Advanced → Load a Mod** in Bonasus and download the GameCore. For a manual install, copy `libCvGameCoreDLL.so` from the Linux package to `Mods/Chronicles of Mankind 1.3.4/Assets`.

The installer creates a separate directory. It keeps your settings, media and chosen modules, and reads the scripts and XML from the pinned 1.3.4 revision. It resolves unit model paths against the installed archives and fixes which player the AI takes over after a revolution. The 1.3.3 media lack the drought effect and some new models and icons, including those for the fire station. Use copies of important saves.

## Instalacja / Setup

```sh
git clone https://github.com/Sogroon/Chronicles-of-Mankind-1.3.4- rules
git -C rules checkout --detach e19307a16707d8e177c18c6a979f2907efdcd3d5
mkdir staged
python3 tools/stage-source-mod.py com134 rules "/path/to/Chronicles of Mankind" staged
```

[Chronicles of Mankind by Nexus](https://github.com/Sogroon/Chronicles-of-Mankind-1.3.4-/tree/e19307a16707d8e177c18c6a979f2907efdcd3d5) · [Autorzy i warunki / Credits and permissions](https://github.com/Sogroon/Chronicles-of-Mankind-1.3.4-/blob/e19307a16707d8e177c18c6a979f2907efdcd3d5/README.md) · [Budowanie / Building](../../../SDK/Build.md) · [Identyfikacja wersji / Rules identification](../../../SDK/Packages.md)

`com134` · ABI 1 · gc-4 · Nexus, Firaxis Games / 2K, BetterBTS, A New Dawn, RevDCM and Bonasus contributors. See `Notices/` for the full credits and licence terms.
