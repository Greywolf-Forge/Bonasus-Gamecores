# Bonasus GameCores

[Polski](#polski) · [English](#english) · [Releases](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases) · [Indeks / Index](index.json)

## Polski

GameCore odpowiada za zasady gry w **Civilization IV: Beyond the Sword 3.19**. Tu znajdziesz biblioteki dla Bonasusa na Linux x64 i Windows x64. Potrzebujesz własnej instalacji BTS i wybranego moda. Zachowaj oryginalny plik `CvGameCoreDLL.dll`.

W Bonasusie od alfy 1.12 otwórz **Load a Mod** i wybierz mod. Zielony znacznik oznacza, że możesz grać. Strzałka pobierze brakującą bibliotekę.

Przy ręcznej instalacji wybierz swój system w wierszu z wersją gry lub moda. Otwórz `Assets` wewnątrz ZIP-a. Skopiuj sam plik `libCvGameCoreDLL.so` lub `X5GameCore.dll` obok oryginalnego `CvGameCoreDLL.dll`. Dla BTS i samego BUG to `Beyond the Sword/Assets`, a dla pozostałych profili `Assets` w katalogu danego moda.

Sam BUG 4.4 korzysta z GameCore BTS. Dla BUG z BULL wybierz bibliotekę BULL. Do Realism Invictus wybierz bibliotekę dla swojej wersji (3.81, 4.0 lub 4.01).

Dla [Chronicles of Mankind 1.3.4](Mods/Chronicles-of-Mankind/1.3.4/) przygotuj osobny katalog z plików 1.3.3 i źródeł Nexusa. Wersję reguł wskazuje plik `BonasusGameCore.source`.

[Dla autorów modów](SDK/#polski) · [Porter SDK](SDK/Porter.md#polski) · [Budowanie ze źródeł](SDK/Build.md#polski) · [Pakiety i aktualizacje](SDK/Packages.md#polski) · [ABI](ABI/)

## English

GameCore handles the rules of **Civilization IV: Beyond the Sword 3.19**. This repository provides libraries for Bonasus on Linux x64 and Windows x64. You’ll need your own installation of BTS and the mod you want to play. Keep the original `CvGameCoreDLL.dll` in place.

In Bonasus alpha 1.12 or later, open **Load a Mod** and select a mod. A green check means you can play. Click the arrow to download a missing library.

For a manual install, pick your system in the row for your game or mod version. Open `Assets` inside the ZIP. Copy just `libCvGameCoreDLL.so` or `X5GameCore.dll` next to the original `CvGameCoreDLL.dll`. Use `Beyond the Sword/Assets` for BTS and standalone BUG, or the mod’s own `Assets` directory for every other profile.

BUG 4.4 on its own uses the BTS GameCore. If you have BUG with BULL, choose BULL. For Realism Invictus, match your version (3.81, 4.0 or 4.01).

For [Chronicles of Mankind 1.3.4](Mods/Chronicles-of-Mankind/1.3.4/), prepare a separate folder from your 1.3.3 media and Nexus’s sources. The `BonasusGameCore.source` file identifies the rules.

[For mod authors](SDK/#english) · [SDK porter](SDK/Porter.md#english) · [Build from source](SDK/Build.md#english) · [Packages and updates](SDK/Packages.md#english) · [ABI](ABI/)

## [gc-6](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/tag/gc-6)

**PL** · Realism Invictus 4.01 wymaga Bonasusa 0.1.3-alpha lub nowszej zgodnej wersji. Jeśli grasz w 4.0, zachowaj bibliotekę dla [4.0](Mods/Realism-Invictus/4.0-r5681/).

**EN** · Realism Invictus 4.01 requires Bonasus 0.1.3-alpha or a later compatible version. Keep the [4.0 library](Mods/Realism-Invictus/4.0-r5681/) if you play RI 4.0.

| GameCore | Linux x64 | Windows x64 (experimental) | Źródła x64 / x64 sources |
| --- | --- | --- | --- |
| Realism Invictus 4.01 · r5685 | [Linux](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-6/ri5685-linux-amd64.zip) | [Windows](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-6/ri5685-windows-amd64.zip) | [ZIP](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-6/ri5685-source.zip) |

[SHA256SUMS · gc-6](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-6/SHA256SUMS)

## [gc-5](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/tag/gc-5)

**PL** · Oba scenariusze BTS i CoM na Windows wymagają Bonasusa 0.1.3-alpha lub nowszej zgodnej wersji. Przy starcie 0.1.3-alpha program proponuje pobranie każdej brakującej biblioteki BTS. Final Frontier i FfH Age of Ice korzystają z podstawowej biblioteki BTS. CoM na Linuksie działa już z 0.1.2-alpha.

**EN** · Both BTS scenarios and CoM on Windows require Bonasus 0.1.3-alpha or a later compatible build. At startup, 0.1.3-alpha offers to download any missing BTS libraries. Final Frontier and FfH Age of Ice use the base BTS library. CoM on Linux also works with 0.1.2-alpha.

| GameCore | Linux x64 | Windows x64 (experimental) | Źródła x64 / x64 sources |
| --- | --- | --- | --- |
| [Rhye's and Fall of Civilization](Mods/Rhyes-and-Fall-of-Civilization/) | [Linux](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-5/rfc319-linux-amd64.zip) | [Windows](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-5/rfc319-windows-amd64.zip) | [rfc319](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-5/rfc319-source.zip) |
| [The Road to War](Mods/The-Road-to-War/) | [Linux](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-5/rtw319-linux-amd64.zip) | [Windows](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-5/rtw319-windows-amd64.zip) | [rtw319](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-5/rtw319-source.zip) |
| [Chronicles of Mankind 1.3.4](Mods/Chronicles-of-Mankind/1.3.4/) | [Linux](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-5/com134-linux-amd64.zip) | [Windows](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-5/com134-windows-amd64.zip) | [com134](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-5/com134-source.zip) |

[SHA256SUMS · gc-5](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-5/SHA256SUMS)

## [gc-4](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/tag/gc-4)

| GameCore | Linux x64 | Windows x64 (experimental) | Źródła x64 / x64 sources |
| --- | --- | --- | --- |
| Rise of Mankind — A New Dawn r1091 / r1093 | [Linux](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-4/and1091-linux-amd64.zip) | [Windows](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-4/and1091-windows-amd64.zip) | [ZIP](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-4/and1091-source.zip) |
| [Chronicles of Mankind 1.3.4](Mods/Chronicles-of-Mankind/1.3.4/) | [Linux](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-4/com134-linux-amd64.zip) | — | [Źródła / Sources](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-4/com134-source.zip) |

[SHA256SUMS · gc-4](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-4/SHA256SUMS) · [gc-2 dla starszych wersji Bonasusa / for older Bonasus versions](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/tag/gc-2)

## [gc-3](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/tag/gc-3)

| GameCore | Linux x64 | Windows x64 (experimental) | Źródła x64 / x64 sources |
| --- | --- | --- | --- |
| Rise of Mankind — A New Dawn r1091 | [Linux](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-3/and1091-linux-amd64.zip) | [Windows](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-3/and1091-windows-amd64.zip) | [ZIP](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-3/and1091-source.zip) |

[SHA256SUMS · gc-3](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-3/SHA256SUMS) · [gc-2 dla starszych wersji Bonasusa / for older Bonasus versions](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/tag/gc-2)

## [gc-2](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/tag/gc-2)

| GameCore | Linux x64 | Windows x64 (experimental) | Źródła x64 / x64 sources |
| --- | --- | --- | --- |
| RFC Dawn of Civilization 1.18.4 | [Linux](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-2/doc328824c5-linux-amd64.zip) | [Windows](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-2/doc328824c5-windows-amd64.zip) | [ZIP](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-2/doc328824c5-source.zip) |
| Realism Invictus 3.81 · r5563 | [Linux](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-2/ri5563-linux-amd64.zip) | [Windows](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-2/ri5563-windows-amd64.zip) | [ZIP](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-2/ri5563-source.zip) |
| Realism Invictus 4.0 · r5681 | [Linux](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-2/ri5681-linux-amd64.zip) | [Windows](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-2/ri5681-windows-amd64.zip) | [ZIP](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-2/ri5681-source.zip) |

[SHA256SUMS · gc-2](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-2/SHA256SUMS)

## [gc-1](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/tag/gc-1)

| GameCore | Linux x64 | Windows x64 (experimental) | Źródła x64 / x64 sources |
| --- | --- | --- | --- |
| BTS 3.19 · BUG 4.4 | [Linux](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-1/bts319-linux-amd64.zip) | [Windows](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-1/bts319-windows-amd64.zip) | [ZIP](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-1/bts319-source.zip) |
| BULL 1.2 · build 182 | [Linux](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-1/bull182-linux-amd64.zip) | [Windows](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-1/bull182-windows-amd64.zip) | [ZIP](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-1/bull182-source.zip) |

[SHA256SUMS · gc-1](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-1/SHA256SUMS) · [SHA-256 · bts319-source.zip](https://github.com/Greywolf-Forge/Bonasus-Gamecores/releases/download/gc-1/bts319-source.zip.sha256)

## Profile / Profiles

- [Beyond the Sword 3.19](BTS/3.19/)
- [BUG 4.4](Mods/BUG/4.4/)
- [BULL 1.2 · build 182](Mods/BULL/1.2-b182/)
- [Rise of Mankind — A New Dawn r1091](Mods/RoM-AND/r1091/)
- [Chronicles of Mankind 1.3.4 · Linux](Mods/Chronicles-of-Mankind/1.3.4/)
- [RFC Dawn of Civilization 1.18.4](Mods/Dawn-of-Civilization/1.18.4/)
- [Realism Invictus 3.81 · r5563](Mods/Realism-Invictus/3.81-r5563/)
- [Realism Invictus 4.0 · r5681](Mods/Realism-Invictus/4.0-r5681/)
- [Realism Invictus 4.01 · r5685](Mods/Realism-Invictus/4.01-r5685/)
