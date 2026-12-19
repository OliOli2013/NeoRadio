# NeoRadio 3.3.1 dla Enigma2

[Wydanie 3.3.1 · 19.12.2026](https://aio-iptv-projekt.pages.dev/plugin-neoradio) · [Archiwum dokumentacji](docs/archive/README.md)

VOL+ i VOL− zmieniają głośność o 1. Pasek głośności i stan wyciszenia w Studio, Retro i Future. Wyszukiwanie po kilku słowach w dowolnej kolejności.

Radio internetowe z polskim i angielskim interfejsem, katalogiem Radio Browser, historią, ulubionymi i obsługą własnych stacji. Autor **Paweł Pawełek** · [AIO TunerHub](https://aio-iptv-projekt.pages.dev/)

[**Pobierz IPK**](https://raw.githubusercontent.com/OliOli2013/NeoRadio/main/releases/enigma2-plugin-extensions-neoradio_3.3.1_all.ipk) · [**Pobierz DEB**](https://raw.githubusercontent.com/OliOli2013/NeoRadio/main/releases/enigma2-plugin-extensions-neoradio_3.3.1_all.deb) · [SHA-256](releases/SHA256_3.3.1.txt) · [Co nowego w 3.3.1](CHANGELOG_3_3_1.md)

![NeoRadio Studio — podgląd z przykładowymi danymi](docs/previews/studio-fhd.jpg)

Na podglądzie gra Radio 357. Zaznaczenie Radia Eska pokazuje jego opis. Dopiero naciśnięcie **OK** zmienia stację.

## Instalacja i aktualizacja

1. W NeoRadio 3.3.0 lub na tunerze z OPKG i NeoRadio 3.2.1 wybierz **MENU → Sprawdź / zainstaluj aktualizacje z GitHub**. Zaakceptuj pobranie 3.3.1.
2. Przy ręcznej instalacji wybierz **IPK dla OPKG** lub **DEB dla DPKG**. Skopiuj odpowiedni plik do katalogu /tmp i użyj lokalnego instalatora pakietów w odbiorniku. Przy przejściu ze starszej wersji na DPKG użyj instalacji ręcznej.
3. Uruchom ponownie interfejs Enigma2. Zachowaj dotychczasowe ustawienia i pliki stacji.

Można też wykonać jedno polecenie zgodne z menedżerem pakietów odbiornika.

~~~sh
opkg install /tmp/enigma2-plugin-extensions-neoradio_3.3.1_all.ipk
~~~

~~~sh
dpkg -i /tmp/enigma2-plugin-extensions-neoradio_3.3.1_all.deb
~~~

[Manifest aktualizatora](manifest.json) wskazuje pliki w katalogu releases. Paczki IPK i DEB używają tego samego archiwum ar i dlatego mają identyczne sumy SHA-256. Wersja 3.3.1 sprawdza przed instalacją sumę, nazwę i wersję paczki. Automatyczny restart GUI wymaga potwierdzenia.

## Pilot

| Przycisk | Działanie |
| --- | --- |
| VOL+ / VOL− | Zmień głośność o 1, także przy wygaszaczu |
| MUTE | Wycisz lub przywróć dźwięk |
| OK lub zielony | Uruchom zaznaczoną stację |
| Góra i dół | Zmień podświetlenie wiersza |
| Lewo i prawo | Przejdź do poprzedniej lub następnej strony |
| Żółty | Dodaj lub usuń zaznaczony strumień z ulubionych |
| Niebieski | Filtry, kraje, gatunki, języki, ostatnie stacje i ulubione |
| 2 | Wyszukaj w bieżącym filtrze, również bez polskich znaków |
| 8 | Ustaw lub anuluj wyłącznik czasowy |
| MENU | Pokaż słuchaną stację, zatrzymaj radio, zmień ustawienia lub sprawdź aktualizację |
| INFO | Szczegóły zaznaczonej stacji |
| 1 i 3 · 4 i 6 · 7 i 9 | Ustawienia balansu, wysokich i niskich tonów |
| 5 · 0 | Reset ustawień audio · zmiana koloru wskaźników |
| EXIT lub czerwony | Wybudź wygaszacz lub zamknij wtyczkę |

Znak **>** wskazuje słuchaną stację, a gwiazdka oznacza ulubione. Wyłącznik działa przez 15–120 minut w otwartym NeoRadio, także podczas pracy wygaszacza. Po upływie czasu radio milknie. Tuner pozostaje włączony. Zamknięcie wtyczki anuluje wyłącznik, również przy włączonym odtwarzaniu w tle.

Paski audio pokazują ustawienia. W trybie bezpiecznym zmiana balansu nie przestawia systemowej głośności kanałów. Regulacja tonów wymaga odpowiednich sterowników odbiornika. Kodowanie stacji, HTTPS, HLS i metadane zależą również od serwera oraz odtwarzacza w danym obrazie Enigma2.

## Wygląd

Wybierz **MENU → Skin interfejsu**, zamknij NeoRadio i otwórz ponownie. Podglądy powstały z układów XML wtyczki, na danych przykładowych. Krój pisma i logo mogą się różnić na odbiorniku.

| Motyw | HD | Full HD |
| --- | --- | --- |
| Studio | [HD](docs/previews/studio-hd.jpg) | [Full HD](docs/previews/studio-fhd.jpg) |
| Retro | [HD](docs/previews/retro-hd.jpg) | [Full HD](docs/previews/retro-fhd.jpg) |
| Future | [HD](docs/previews/future-hd.jpg) | [Full HD](docs/previews/future-fhd.jpg) |

![NeoRadio Retro — podgląd](docs/previews/retro-hd.jpg)

![NeoRadio Future — podgląd](docs/previews/future-hd.jpg)

## Własne stacje

Zapisz listę JSON w pliku /etc/enigma2/neoradio_user_stations.json. [Przykład](pkgroot/etc/enigma2/neoradio_user_stations.json.example) zawiera też pola dla logo i metadanych. Wybierz ponowne wczytanie stacji w MENU. Przy identycznym adresie pierwszeństwo ma wpis użytkownika, potem aktualna lista Radio Browser i baza z paczki. Historia obejmuje do 30 pozycji.

## Testy i budowanie

~~~sh
sh tools/check_release.sh
python3 tools/verify_packages.py releases
~~~

Skrypt sprawdza układy, symuluje obsługę pilota i odtwarzacza, uruchamia lokalny serwer testowy, a potem buduje i sprawdza obie paczki w build/current. Wymaga Pythona 3, ar, dpkg-deb i sha256sum. Podglądy odtwarza polecenie **python3 tools/preview_skins.py** z Pillow i DejaVu Sans. Przy przygotowywaniu nowej wersji **python3 tools/build_release.py --publish** aktualizuje lokalne pliki wydania i manifesty.

Kod wtyczki zachowuje składnię zgodną ze starszymi wydaniami Pythona. Testy automatyczne wykonano na Pythonie 3.12 i 3.13, bez fizycznego tunera i bez uruchamiania na Pythonie 2.7.

## English

Use **IPK** for OPKG and **DEB** for DPKG. Install the matching package, restart the Enigma2 GUI and open NeoRadio. **OK** plays a station, **yellow** toggles a favourite, **blue** opens filters, **2** searches and **8** sets a sleep timer that stops radio while the plugin is open. **MENU** offers playback, themes, screensaver and updates. Reopen the plugin after changing the theme. The screenshots above are illustrative renders of the real layouts.

[License](LICENSE)
