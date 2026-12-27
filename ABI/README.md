# GameCore adapter ABI v1

[Polski](#polski) · [English](#english)

## Polski

GameCore wykonuje reguły gry. Adapter korzysta z nagłówków SDK danej wersji i udostępnia silnikowi funkcje C. Oba składniki muszą pochodzić ze zgodnej kompilacji dla tego samego systemu i procesora.

[adapter.h](adapter.h) opisuje tabelę zwracaną przez `x5_sdk_adapter_v1`. Zawiera numer wersji ABI, rozmiar struktury, identyfikator profilu oraz liczbę, rozmiar i adres wpisów. Każdy wpis ma nazwę i adres funkcji. Silnik sprawdza profil i pełną kolejność wpisów. Funkcje wywołuje zgodnie z ich własnymi deklaracjami. Adapter utrzymuje nazwy i adresy przez cały czas działania modułu.

To pierwszy element interfejsu. Do zbudowania działającego portu potrzebne są również źródła odpowiedniego GameCore, adapter, deklaracje funkcji i receptura budowania. Sam numer ABI nie wystarcza do uruchomienia nowej biblioteki.

[Jak zgłosić nową wersję moda](../SDK/#polski)

## English

GameCore implements the game rules. The adapter uses the SDK headers for a particular version and exposes C functions to the engine. Both components must use compatible builds for the same operating system and CPU.

[adapter.h](adapter.h) describes the table returned by `x5_sdk_adapter_v1`. It includes the ABI version, structure size, profile ID, entry count, stride and a pointer to the entries. Each entry holds a function name and address. The engine checks the profile and the entire sequence of entries. It calls each function through its own typed declaration. The adapter keeps the names and addresses valid for the lifetime of the module.

This is the first part of the interface. Building a working port also requires the matching GameCore sources, adapter, function declarations and build recipe. The ABI version alone cannot qualify a new library.

[How to request support for a version](../SDK/#english)
