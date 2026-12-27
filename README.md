# Bonasus GameCores

[Polski](#polski) · [English](#english) · [Releases](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases) · [Indeks / Index](index.json)

## Polski

GameCore odpowiada za zasady gry w **Civilization IV: Beyond the Sword 3.19**. Tu znajdziesz biblioteki dla Bonasusa na Linux x64 i Windows x64. Potrzebujesz własnej instalacji BTS i wybranego moda. Zachowaj oryginalny plik `CvGameCoreDLL.dll`.

W Bonasusie od alfy 1.12 otwórz **Load a Mod** i wybierz mod. Zielony znacznik oznacza, że możesz grać. Strzałka pobierze brakującą bibliotekę.

Przy ręcznej instalacji wybierz swój system w tabeli poniżej. Otwórz `Assets` wewnątrz ZIP-a. Skopiuj sam plik `libCvGameCoreDLL.so` lub `X5GameCore.dll` obok oryginalnego `CvGameCoreDLL.dll`. Dla BTS i samego BUG to `Beyond the Sword/Assets`, dla BULL to `Assets` w katalogu moda.

Sam BUG 4.4 korzysta z GameCore BTS. Dla BUG z BULL wybierz bibliotekę BULL. W [indeksie](index.json) sprawdzisz, czy dany profil ma już wydaną bibliotekę.

[Dla autorów modów](SDK/#polski) · [Budowanie ze źródeł](SDK/Build.md#polski) · [Pakiety i aktualizacje](SDK/Packages.md#polski) · [ABI](ABI/)

## English

GameCore handles the rules of **Civilization IV: Beyond the Sword 3.19**. This repository provides libraries for Bonasus on Linux x64 and Windows x64. You’ll need your own installation of BTS and the mod you want to play. Keep the original `CvGameCoreDLL.dll` in place.

In Bonasus alpha 1.12 or later, open **Load a Mod** and select a mod. A green check means you can play. Click the arrow to download a missing library.

For a manual install, pick your system in the table below. Open `Assets` inside the ZIP. Copy just `libCvGameCoreDLL.so` or `X5GameCore.dll` next to the original `CvGameCoreDLL.dll`. Use `Beyond the Sword/Assets` for BTS and standalone BUG, or the mod’s own `Assets` directory for BULL.

BUG 4.4 on its own uses the BTS GameCore. If you have BUG with BULL, choose BULL. Check the [index](index.json) to see which profiles have published libraries.

[For mod authors](SDK/#english) · [Build from source](SDK/Build.md#english) · [Packages and updates](SDK/Packages.md#english) · [ABI](ABI/)

## [gc-1](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/tag/gc-1)

| GameCore | Linux x64 | Windows x64 (experimental) |
| --- | --- | --- |
| BTS 3.19 · BUG 4.4 | [Linux](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-1/bts319-linux-amd64.zip) | [Windows](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-1/bts319-windows-amd64.zip) |
| BULL 1.2 · build 182 | [Linux](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-1/bull182-linux-amd64.zip) | [Windows](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-1/bull182-windows-amd64.zip) |

[BULL x64 · źródła / sources](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-1/bull182-source.zip) · [SHA256SUMS](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-1/SHA256SUMS)

## Profile / Profiles

- [Beyond the Sword 3.19](BTS/3.19/)
- [BUG 4.4](Mods/BUG/4.4/)
- [BULL 1.2 · build 182](Mods/BULL/1.2-b182/)
- [Rise of Mankind — A New Dawn r1091](Mods/RoM-AND/r1091/)
- [RFC Dawn of Civilization 1.18.4](Mods/Dawn-of-Civilization/1.18.4/)
- [Realism Invictus 3.81 · r5563](Mods/Realism-Invictus/3.81-r5563/)
- [Realism Invictus 4.0 · r5681](Mods/Realism-Invictus/4.0-r5681/)
