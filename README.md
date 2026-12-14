# IMGW-PIB Pogoda i Radar (Lokalizacja Domu)

Niestandardowa integracja dla **Home Assistant** wykorzystująca oficjalne publiczne API **IMGW-PIB** (`danepubliczne.imgw.pl`), automatycznie dopasowana do współrzędnych lokalizacji Twojego domu w Home Assistant (`lat`/`lon`), wraz z mapą radaru opadów, mapą synoptyczną oraz główną encją pogodową (`Main entity of the device`).

## Główne funkcje

- **Automatyczna lokalizacja z Home Assistant** – podczas konfiguracji domyślnie pobierane są współrzędne i nazwa domu (`Home` / `Dom`) z konfiguracji Home Assistant.
- **Główna encja urządzenia (`Main entity of the device`)** – encja `weather.<nazwa_domu>` ma ustawione `has_entity_name = True` oraz `name = None`, dzięki czemu w Home Assistant jest główną encją urządzenia (np. `weather.home`).
- **Wszystkie publiczne źródła IMGW-PIB (`danepubliczne.imgw.pl/pl/apiinfo`)**:
  - **Stacje automatyczne meteo (788 stacji, pomiary co 10 min)**: temperatura powietrza, temperatura gruntu, wilgotność, prędkość wiatru, wiatr maksymalny, porywy 10-min, kierunek wiatru, opad 10-min (automatycznie wybiera najbliższą pełną stację meteo + najbliższy deszczomierz!).
  - **Stacje synoptyczne (62 stacje, pomiary co godzinę)**: ciśnienie atmosferyczne, dobowa suma opadów, temperatura/wilgotność/wiatr synoptyczny.
  - **Stacje hydrologiczne (913 wodowskazów)**: stan wody (cm), status stanu wody (normalny / ostrzegawczy / alarmowy), przepływ (m³/s), temperatura wody, zjawisko lodowe i zarastania.
  - **Ostrzeżenia meteorologiczne i hydrologiczne**: encje tekstowe z pełnymi atrybutami, stopień ostrzeżenia (0–3) oraz `binary_sensor` (`device_class: safety`) gotowe do automatyzacji i powiadomień.
- **Prognoza godzinowa i dzienna** dla dokładnych współrzędnych `(lat, lon)` (opcjonalnie, domyślnie włączona przez Open-Meteo).
- **Mapy pogodowe jako encje `camera`**:
  - **Radar opadów** wyśrodkowany na Twoim domu (z pinezką lokalizacji, regulowanym przybliżeniem w Opcjach i znacznikiem czasu).
  - **Oficjalna mapa synoptyczna IMGW-PIB** (`meteo.imgw.pl`).

## Instalacja ręczna

1. Skopiuj folder `custom_components/imgw_pib_home` do katalogu `config/custom_components/imgw_pib_home` w Home Assistant.
2. Zrestartuj Home Assistant.
3. Przejdź do **Ustawienia → Urządzenia oraz usługi → Dodaj integrację → IMGW-PIB Pogoda i Radar**.
4. Zatwierdź domyślną lokalizację domu (lub wskaż punkt na mapie).

## Użycie na dashboardzie (karta radaru i pogody)

```yaml
type: vertical-stack
cards:
  - type: weather-forecast
    entity: weather.home
    forecast_type: daily
  - type: picture-entity
    entity: camera.home_radar_opadow
    name: Radar opadów
    show_state: false
```
