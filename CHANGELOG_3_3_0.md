# NeoRadio 3.3.0

## Co zmieniło się podczas słuchania

- Studio, nowy domyślny ekran HD i Full HD, oddziela odtwarzanie od przeglądania. Retro i Future zachowują własne tła oraz ustawienia.
- Klawisz **2** otwiera wyszukiwarkę. Działa też wpisywanie bez polskich znaków, np. „lodz”.
- Klawisz **8** ustawia wyłącznik na 15, 30, 45, 60, 90 lub 120 minut. Działa także z wygaszaczem. W otwartej wtyczce zatrzymuje radio i pozostawia odbiornik włączony. Zamknięcie wtyczki anuluje licznik.
- **MENU** pozwala przejść do słuchanej stacji albo zatrzymać radio. Przy ponownym otwarciu NeoRadio rozpoznaje własny strumień pozostawiony w tle w tej samej sesji Enigma2.
- Przewijanie listy nie zmienia historii ani ostatnio uruchomionej stacji. Po zniknięciu stacji z listy autostart nie uruchamia pierwszej pozycji.
- Różne strumienie o tej samej nazwie można osobno dodać do ulubionych. Wtyczka nadal odczytuje starsze wpisy według nazwy.

## Poprawki

- Playlisty M3U, PLS, ASX i XSPF są pobierane w tle. Obsługiwane są adresy względne i przekierowania. HLS trafia do odtwarzacza Enigma2.
- Poprawiono odświeżanie tytułów, odrzucanie spóźnionych odpowiedzi poprzedniej stacji oraz zachowanie po błędzie odtwarzania.
- Wygaszacz przesuwa całą grupę elementów w granicach ekranu. Długie napisy są dopasowywane do szerokości pól, jeśli obraz udostępnia pomiar tekstu.
- Wskaźniki audio korzystają z elementów Enigma2. Zniknęła zależność od tysięcy dodatkowych klatek grafiki. Wartości pokazują ustawienia, a obsługa regulacji zależy od sterownika. Tryb bezpieczny zachowuje systemowy balans głośności.
- Aktualizator 3.3.0 obsługuje OPKG i DPKG, wymaga sumy SHA-256 i sprawdza nazwę oraz wersję pakietu. Usuwa tylko własny plik instalacyjny.

## Instalacja

W systemie z OPKG można użyć opcji aktualizacji GitHub w menu wersji 3.2.1. Na odbiorniku z DPKG przy przejściu ze starszej wersji wybierz ręcznie plik DEB. Po instalacji uruchom ponownie interfejs Enigma2. Nie trzeba odinstalowywać poprzedniej wersji.

Weryfikacja obejmuje testy automatyczne, symulację interfejsu Enigma2 i testowy serwer HTTP/ICY. Nie przeprowadzono odsłuchu na fizycznym odbiorniku.

## English

Studio separates the playing station from the selected row. Retro and Future have revised HD and Full HD layouts. Press **2** to search and **8** for the in-app sleep timer. The update also fixes playlist handling, station identity, favourites, autoplay, metadata refresh and screensaver positioning. Install the IPK for OPKG or the DEB for DPKG and restart the Enigma2 GUI. Receiver playback has not been tested on hardware.
