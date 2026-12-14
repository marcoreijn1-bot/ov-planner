# OV Planner — voortgang

## GitHub CLI en device-login — in afwachting gebruiker (14 december 2026)
- [x] GitHub CLI 2.107.0 geïnstalleerd zonder sudo/serverpakketbeheer in `~/.local/bin/gh`; officiële GitHub release-archive SHA-256 vergeleken met release checksums en geverifieerd. Geen onnodige dependencies of Java/Gradle/Android SDK geïnstalleerd.
- [x] `gh auth login --web --git-protocol https` gestart; geen credentials opgeslagen zolang device-login niet succesvol is. Device-code flow blijft actief wachten.
- [ ] Gebruiker moet in eigen browser naar `https://github.com/login/device` gaan en de eenmalige code uit de lopende terminalprompt invoeren; code niet in dit bestand vastgelegd. Na bevestiging: verifieer `gh auth status` en accountnaam zonder credentials te tonen.
- [ ] Daarna laatste privacycontrole van exact 31 staged bestanden, maak openbare `ov-planner` repository met MIT, commit/push en start/verifieer Actions.
- Geen repositorycreatie, commit, push of publicatie uitgevoerd. Geen productieautomatisering geactiveerd.

## Lokale Git-preparatie voor bedoelde publieke ov-planner repository — niet gepubliceerd (14 december 2026)
- [x] GitHub CLI gecontroleerd: `gh` ontbreekt; authenticatie via GitHub CLI is daarom niet beschikbaar. Geen remote/repository-aanmaak of netwerkpublicatie geprobeerd.
- [x] In projectmap nieuwe lokale Git-repository geïnitialiseerd op branch `main`; geen commits of remote toegevoegd.
- [x] Allowlist gemaakt in lokaal genegeerd `PUBLIC_FILES.txt`; uitsluitend 31 expliciet goedgekeurde kandidaatbestanden staged. `config.json`, `PROGRESS.md`, `PUBLIC_FILES.txt`, `data/`, `.env`, persoonlijke iCal caches en Hermes-specifieke `scripts/set_ns_api_key.py` zijn niet staged; private helper nu ook expliciet genegeerd.
- [x] Gecontroleerd wat staged zou worden op exacte private kalender-URL's, private config-locaties en aanwezige NS API-sleutel: geen overeenkomsten. Persoons-/homelab-markerpatronen ook afwezig. `git diff --cached --check` slaagt. Er was geen eerdere `.git`-geschiedenis om te auditen.
- [x] Directe Python-afhankelijkheden zijn exact gepind in requirements: icalendar 7.3.2 (BSD-2-Clause), recurring-ical-events 3.8.2 (LGPL-3.0), Flask 3.1.3 (BSD-3-Clause), requests 2.34.2 (Apache-2.0). Android: AGP 8.9.1 en Kotlin plugin 2.1.10 (Apache-2.0), JUnit 4.13.2 (EPL-1.0); notities in staged `THIRD_PARTY_NOTICES.md`. Transit/OSM data feeds houden eigen voorwaarden; Android SDK-voorwaarden gelden separaat. Transitive resolved graph nog niet volledig gelockt/geaudit vóór release.
- [x] MIT `LICENSE` staged; GitHub Actions staged met read-only contents permission, test/build/artifact only. Geen deploy/release, geen APK publicatie.
- [ ] Geen commit, remote, repositorycreatie of push uitgevoerd. Publieke `ov-planner` repository blijft pas na expliciete goedkeuring.

### Exacte staged bestanden (31)
`.github/workflows/ci.yml`, `.gitignore`, `ANDROID-GRATIS.md`, `LICENSE`, `README.md`, `THIRD_PARTY_NOTICES.md`, `android/README.md`, `android/app/build.gradle.kts`, `android/app/src/main/AndroidManifest.xml`, `android/app/src/main/java/org/ovplanner/mobile/{AlarmReceiver,LocalAlarmScheduler,MainActivity,PlanParser,PlanSyncJob,SecureStore,ServerSync,StatusReporter}.kt`, `android/app/src/test/java/org/ovplanner/mobile/PlanParserTest.kt`, `android/build.gradle.kts`, `android/settings.gradle.kts`, `config.example.json`, `integrations.py`, `planner.py`, `planner_worker.py`, `requirements.txt`, `server.py`, `test_calendar.py`, `test_integrations.py`, `test_mobile_api.py`, `test_planner.py`, `test_worker.py`.

## GitHub Actions CI — voorbereid, niet gepubliceerd (14 december 2026)
- [x] Toegevoegd `.github/workflows/ci.yml`: bij push, pull request of handmatig draait Python 3.12 test-suite/syntaxcheck én Android Gradle unit-tests/debug-APK build op GitHub-hosted Ubuntu; APK wordt als 7-daags Actions artifact aangeboden, niet als release gepubliceerd.
- [x] Android JVM-regressietests toegevoegd voor alarmtimestamp-offset, wake/evening/rain reminder types, duplicate IDs, ongeldige datum/ID/kind.
- [x] CI gebruikt gratis basis-Gradle-cache (`cache-provider: basic`), JDK/Android SDK alleen op GitHub runner; server/toolchain niet geïnstalleerd of gewijzigd. Workflow heeft alleen `contents: read`; geen deploy/release secrets of publicatiestappen.
- [x] Python CI gebruikt fictieve `config.example.json`; test suite lokaal: 27/27 geslaagd, `py_compile` geslaagd. YAML en verplichte workflowstappen statisch geparseerd/gecontroleerd. Android compile/JUnit-tests nog niet werkelijk uitvoerbaar op deze host (geen Java/Gradle/SDK); moeten na goedkeuring in GitHub CI verifiëren.

## Minimale Android-component — implementatie in ontwikkeling (13 december 2026)
- [x] Native Android/Kotlin skeleton toegevoegd onder `android/`: Android Keystore AES-GCM voor bearer-token, HTTPS-only sync client, AlarmManager exact planner-alarmen, lokale prefs voor rebootherstel, `BOOT_COMPLETED`/exact-alarm permission recovery, JobScheduler achtergrond-sync elke 30 min na eerste handmatige succesvolle synchronisatie.
- [x] Iedere alarm-ID is app-eigen/stabiel; alleen door OV Planner aangemaakte PendingIntents worden bijgewerkt/verwijderd. Handmatig ingestelde alarms van andere apps worden niet onderzocht of gewijzigd. Op een gezaghebbend geldig plan worden uitsluitend oude planner-eigen alarmen gereconcilieerd; bij onbetrouwbare bron/geen plan blijven bestaande staan.
- [x] Alarmtypes: ochtendwekker-melding (exact AlarmManager), 19:00 avondplanmelding en regenkledingmelding wanneer regen in de serverplanning staat. Alarmen zijn lokaal en blijven na synchronisatie offline functioneren.
- [x] Server-API toegevoegd: HTTPS bearer-authenticated `GET /api/mobile/plan`; `POST /api/mobile/alarm-status` valideert status en slaat bevestigde ID's duurzaam op. App meldt `SYNC_CONFIRMED` pas nadat alle alarm-PendingIntents bestaan én server HTTP 200 bevestiging teruggeeft; dit bevestigt OS-scheduling, niet gegarandeerd hoorbaar afgaan.
- [x] API-contract regressietests: auth vereist, regen-/wekker-/19:00-alarmschema, receipts persistent. Volledige Python-suite 27/27 geslaagd; `py_compile` geslaagd; Manifest XML valide.
- [ ] Android APK niet gebouwd of Kotlin gecompileerd: host heeft geen Java, Gradle, Android SDK of ADB. Geen emulator/Pixel beschikbaar voor exacte-alarm, notificatie, offline, reboot, DND/batterijbesparing of bescherming van handmatige wekker-acceptatietests. Android vereist gebruiker-verleende exact-alarmtoegang en runtime notificatietoestemming op relevante versies.
- [ ] Server moet zijn voorzien van een correct HTTPS `PLANNER_BASE_URL` in app-buildconfig; huidige APK URL is `.invalid` placeholder. Server-API integratie in werkelijk gehoste omgeving niet geverifieerd. Alarm-/notificatietoestemming moet gebruiker expliciet geven.
- [ ] `BOOT_COMPLETED`/JobScheduler en AlarmManager zijn alleen broncode; geen APK geïnstalleerd, geen job/service aangemaakt of uitgevoerd, geen alarm daadwerkelijk geactiveerd. Productieautomatisering blijft uit.
- [ ] Volgende prioriteit: Android build + unit/device-testproject en veilige pairing/onboarding; daarna fysieke toestelacceptatie. Vormgeving/webdashboard laagste prioriteit.

## Achtergrondplanning — voorbereid, niet geactiveerd (13 december 2026)
- [x] Toegevoegd `planner_worker.py`: deterministische worker; persistente SQLite cadence-state, pollt via `build_plan()` elke 15 min, houdt de laatste succesvolle planning in bestaande `plan_history`, controleert 19:00 Europe/Amsterdam voor de dagmelding.
- [x] NS/Transitous reisadviezen (ook fouten met expliciete foutstatus) persistent gecachet per query 30 min; weerscache is 30 min. Daardoor herberekent de agenda iedere 15 min, maar herhaalt geen route-/weerrequests zonder noodzaak binnen de TTL. Agenda-wijzigingen worden bij de volgende poll opnieuw verwerkt en planning opnieuw opgeslagen.
- [x] 19:00-melding wordt als outbox-item met unieke lokale datum-sleutel opgeslagen (at-most-once voorbereiding); er is geen aflevertransport ingesteld, dus er wordt niets verstuurd. Bij fout/ontbrekende/onbetrouwbare data wordt een expliciete veilige fallback voorbereid die adviseert de bestaande wekker te behouden en handmatig te controleren.
- [x] Workerfouten laten laatste persistente planning ongemoeid, laten poll als niet-voltooid (volgende minuut retry) en escaleren de melding naar veilige fallback. Geen AI-aanroepen in runtime.
- [x] Transitous blijft voorkeursbron; automatische routeaanvragen blijven geblokkeerd totdat publicatie/gebruik voldoet aan voorwaarden en contact is ingesteld. De 30-min cache en minimale kalenderpoll houden verzoekvolume laag; verhoogd/geautomatiseerd volume moet binnen Transitous-beleid blijven.
- [x] Tests: volledige suite 25/25 geslaagd; `py_compile` geslaagd; cadence, persisted dedupe, fallback en voorbeeldconfig gecontroleerd.
- [ ] **Niet actief:** geen cron/systemd-service/timer aangemaakt of gestart; dus nog geen productie-achtergrondproces. Melding staat alleen voorbereid in lokale outbox; afleverkanaal/consent ontbreekt. Geen echte wekkerintegratie actief.
- Prioriteit: betrouwbare achtergrondautomatisering → minimale Android-wekkercomponent → UI/dashboard.

# Voortgang OV-slaapplanner (2026-12-06)

## Status huidige hervatting
- [x] Bestaande projectmap gecontroleerd; bestaand werk behouden.
- [x] `config.json` staat aanwezig met 3 agenda-bronnen en mode 0600; URL-inhoud wordt hier niet herhaald.
- [x] `data/` bevat private iCal caches en SQLite; mode 0700 voor directory, bestanden mode 0600.
- [x] Bestaande rekenkern, Flask server, Open-Meteo helper, NS helper en testgevallen teruggevonden.
- [x] Live-validatie herhaald op 6 december 2026: 3/3 feeds HTTP 200, geldige VCALENDAR; 8 UU-gebeurtenissen, 0 vrije-dag/stage events in 14 dagen.
- [x] Weekdag-classificatie en geselecteerde agenda-events live geprint; lege agenda blijft ontbrekende planning.
- [x] Project-venv tests uitgevoerd: 12/12 geslaagd; `py_compile` slaagt.
- [x] Flask lokaal gestart op `127.0.0.1:3010`; health, plan, status, history, settings en HTML-routes antwoordden HTTP 200.
- [x] SQLite plan-history toegevoegd (retentie 1000 snapshots); server refresh-thread verwerkt agenda’s elke 15 minuten.
- [ ] Werkende HTML is alleen lokaal prototype; mobiel LAN/Tailscale, authenticatie en echte instellingen-UI zijn open.
- [ ] OV-key ontbreekt; live reizen en verstoringen zijn geblokkeerd.
- [ ] Automatische sleep-/wekkerplanning nog niet verbonden met live reisplanning.
- [ ] Bouw Android APK; JDK, Gradle, SDK en ADB ontbreken.
- [ ] Echte Pixel installatie en hardware-acceptatietests open; activeer geen wekker.
- [ ] Verbeter routegebaseerde weercontrole; huidige punten liggen langs een rechte lijn.

## Hervatting 13 december 2026
- [x] Bestaande projectstatus hersteld; geheime agenda-URL’s niet getoond. `config.json` bevat drie bronnen, mode 0600; `data/` en caches afgeschermd.
- [x] Live-validatie: 3/3 feeds HTTP 200 en geldige VCALENDAR. Universiteit 5 events; Stage 0; Vrij 0.
- [x] Werkdagoverzicht 14-daags venster: 14 dec universiteit 10:00 (DDW); 18 dec universiteit 09:00, 12:00 en twee parallelle 13:15-events. 15–17 en 21–25 dec: ontbrekende planning, niet vrij.
- [x] `.venv`-tests opnieuw uitgevoerd: 12/12 geslaagd. Geen actieve service/timer aangetroffen.
- [ ] `NS_API_KEY` ontbreekt; live OV-reizen/alternatieven en wekkerberekening op treintijd blijven geblokkeerd. Geen alarm geactiveerd.
- [ ] Externe dashboardtoegang/auth, echte fietsroute-weercontrole, Android APK en Pixel-acceptatietests blijven open.

## Hervatting 13 december 2026 — gecontroleerde start
- [x] `PROGRESS.md`, README, Android-notities, configuratie, integraties, planner, Flask-server en bestaande tests gelezen vóór wijziging.
- [x] NS-sleutel gecontroleerd zonder geheime waarden te tonen: `NS_API_KEY` ontbreekt in `/home/marco/.hermes/.env`, project-`.env` en het huidige procesmilieu.
- [x] Privé-back-up van de gelezen projectbestanden gemaakt en SHA-256 per bestand gecontroleerd; back-upmap 0700, bestanden 0600.
- [x] Geen actieve `ov-slaapplanner` systemd service/timer gevonden; de aangetroffen `server.py`-processen zijn niet als deze planner geïdentificeerd en blijven ongemoeid.
- [ ] NS-portal-aanvraaginstructies en gratis alternatieve OV-bronnen documenteren; er is nog geen live reisbron geactiveerd.
- [ ] OV/weerintegratie, persistente automatische planner/API en dashboard uitbreiden en testen.
- [ ] Android-app/APK bouwen en testen; geen fysieke Pixel-toegang beschikbaar vanuit deze host, echte alarmen blijven uit.

## Onderbroken hervatting — 13 december 2026, 21:07 CET
Gebruiker vroeg de implementatie te stoppen, alle bestanden te behouden, deze status vast te leggen en geen nieuwe werkzaamheden, agents of tests te starten. Er zijn geen projectservices gestart en geen bestanden verwijderd.

### Afgerond en aantoonbaar
- Projectvoortgang, configuratiestructuur, README/Android-documentatie, planner-, server-, integratiebroncode en bestaande tests gelezen.
- `NS_API_KEY`-aanwezigheid gecontroleerd zonder geheime waarden te tonen: ontbreekt in Hermes `.env`, projectspecifieke `.env` en het huidige procesmilieu.
- Private controleback-up gemaakt: `/home/marco/.hermes/cache/scratch/ov-slaapplanner-backup-20261213T205120`; 10 bestanden, per bestand SHA-256 gelijk, map 0700 en bestanden 0600.
- Geen actieve `ov-slaapplanner` systemd service/timer gevonden. De twee aangetroffen `server.py`-processen draaien als `/app/server.py` binnen een bestaande container; niet gewijzigd of gestopt.
- Voor de wijzigingen van deze hervatting is een baseline van de bestaande suite uitgevoerd vóór het stopverzoek: 12 tests geslaagd. Na het stopverzoek zijn geen tests uitgevoerd.
- Live, read-only controles: Transitous `/api/v6/plan` gaf HTTP 200 en `itineraries`; FOSSGIS Valhalla demo met OSRM-uitvoer gaf HTTP 200 en GeoJSON; dit bewijst bereikbaarheid op dat moment, niet productiebetrouwbaarheid/voorwaarden.

### Aangepast maar NIET geverifieerd; niet als voltooid beschouwen
- `integrations.py`: route-/weeraanpassingen, NS-, Transitous- en simulatieadapters.
- `server.py`: dashboard, synchronisatiesleutel, settings- en API-aanpassingen en plannerlogica.
- Nieuw `scripts/set_ns_api_key.py` (verborgen invoer en private reservekopie), en `test_integrations.py` (nieuw; niet uitgevoerd).
- Deze code kan fouten bevatten: compilatie-, integratie-, beveiligings- en regressietests zijn niet uitgevoerd. Mogelijke resterende gaten omvatten een werkende Android-app/APK, echte offline synchronisatie, bevestigde notificaties/lokale alarms, duurzame timer/service, volledige reisplannings- en testdekking.

### Nog niet afgerond / blokkades
- NS API-sleutel ontbreekt; live NS-advies blijft geblokkeerd. Aanvraaginstructies zijn nog niet in documentatie verwerkt.
- Transitous-check leverde een bruikbare live API-respons op, maar gebruiksvoorwaarden/open-source-publicatie-eis zijn niet formeel vastgesteld; adapter blokkeert gebruik tenzij `TRANSITOUS_PROJECT_PUBLISHED` is gezet. Niet vrijgeven zonder voorwaardencheck.
- Android buildtoolchain is volgens eerder projectonderzoek afwezig; geen APK gegenereerd. Geen echte alarmen geactiveerd.
- Geen authenticatie-/externe toegangssysteem, service deployment of Pixel-acceptatie uitgevoerd.
- Geen verdere taken uitvoeren tot expliciete nieuwe opdracht.

### Processen bij stopmoment
- Geen OV-slaapplanner-specifieke service/timer aangetroffen.
- Er zijn andere reeds bestaande processen, waaronder container `/app/server.py` (PID 2308/3110), Hermes gateway, Ekko Studio MCP-processen, agent bridge en browser-harness daemon. Deze zijn niet door deze planner-hervatting gestart en zijn ongemoeid gelaten.
- 12 unit tests slaagden met `.venv/bin/python`; systeempython 3.11 geeft importfout doordat dependencies alleen in `.venv` staan.
- Live feeds waren eerder alle HTTP 200: UU 8 afspraken; stage en vrij lege geldige iCal.
- Komende werkdag-classificatie toen: universiteit 8 en 14 dec; overige werkdagen ontbrekende planning; geen expliciete vrije dag/stage.
- Geocoding had resultaten voor woonadres, station, UU gebouw en Rijnstate.
- Open-Meteo adapter live aangesproken, uurlijkse resolutie, maar routepunten volgen nog rechte lijn, niet gerouteerde fietsroute.
- NS API-helper faalt veilig zonder sleutel. Geen live NS-trajecten of verstoringen.
- Geen Android APK, echte wekker, ingestelde timer/service of veilige externe dashboardtoegang.

## NS API-sleutel: aanvraaginformatie — 13 december 2026
- [x] Officiële NS Developer Portal geraadpleegd: registratie via `https://apiportal.ns.nl/signin`; account maken/inloggen en daarna productabonnement aanvragen.
- [x] NS vermeldt gratis toegang, maar call-limieten verschillen per product en kunnen veranderen.
- [x] Voor de bestaande adapter (`reisinformatie-api/api/v3/trips`) selecteer **Reisinformatie API**; vraag het subscription-product aan dat deze API bevat (portaal kan dit tonen als **NS App / PublicNsApi**). Controleer op de productpagina expliciet dat Reisinformatie API is inbegrepen.
- [x] Veilige lokale invoer: `cd /home/marco/workspace/ov-slaapplanner && .venv/bin/python scripts/set_ns_api_key.py`. Voer de subscription key alleen in bij de verborgen serverprompt. Het script maakt vooraf een private geverifieerde backup en toont de key niet; plak deze niet in chat of een commando.
- [x] Laatste testverwachting komt overeen met fixture en eis: simulatie-waarschuwing zegt “niet gebruiken als werkelijk reisadvies”; assertie controleert op “werkelijk reisadvies”.
- [x] Geen code, service, agent of test gestart/gewijzigd tijdens deze beperkte aanvraag.
- [x] Op verzoek alleen de voortgang en vier laatst gewijzigde bestanden gecontroleerd: `PROGRESS.md`, `integrations.py`, `test_integrations.py`, `server.py` (lijst gesorteerd op mtime).
- [x] Syntaxcontrole (`.venv/bin/python -m py_compile server.py integrations.py test_integrations.py scripts/set_ns_api_key.py`) slaagde.
- [x] Eerste bestaande suite vond één foutieve verwachting in nieuwe simulatie-test; testexpectatie gecorrigeerd zodat die de feitelijke waarschuwing valideert.
- [x] Herhaalde syntaxcontrole slaagde; complete testsuite: 17/17 geslaagd.
- [x] Geen services, agents of externe onderzoeken gestart.
- Geen betaalde componenten/API's.
- Geen agenda-URL's, tokens of privé-eventtitels in stdout/logs/rapporten/dashboard.
- API-fout is nooit vrije dag.
- Geen echte alarmwijzigingen vóór Pixel-test.
- Beperkt RAM; geen onnodige containers/toolchains.
- Na iedere voltooide stap werk dit bestand bij.


## Openbare publicatie en eerste CI-run (14 december 2026)
- [x] GitHub CLI-authenticatie bevestigd via device flow; account `marcoreijn1-bot`; geen tokenwaarden gelogd of in voortgang opgeslagen.
- [x] Laatste privacy-audit vóór publicatie: exact 31 allowlist-bestanden staged; geen overeenkomsten met geheime kalender-URL's, private locatieconfig of NS API-key; markercontrole ook schoon. `PROGRESS.md`, private config/data, sleutelhelper uitgesloten.
- [x] Openbare MIT-repository aangemaakt en geverifieerd: https://github.com/marcoreijn1-bot/ov-planner (default branch `main`; GitHub rapporteert MIT). Twee CI-gefundeerde Android compilefouten gecorrigeerd en commits gepusht.
- [x] GitHub Actions run `49233979362`, commit `c23e24eb1e7d7cd95e2a0c25df48598c2aeea2e1`: success. Python-tests stap geslaagd; Android JVM-tests/debug APK gebouwd; APK-bestaan geverifieerd en artifact geüpload.
- [x] Debug APK artifact lokaal gedownload en aanwezig: `ov-planner-debug-apk/app-debug.apk` (829575 bytes). Artifact wordt niet als release aangeboden.
- [ ] Productieautomatisering blijft uit; geen service/timer/wekker op productie geactiveerd.
- [x] Laatste voortgangsupdate veilig teruggesynchroniseerd naar openbare repo in commit `7ad345c`; herhaalde CI run `49234339608` voor die commit voltooid met `success`.
- [x] Laatste sync voor commit `1745d7e` (`PROGRESS.md` update) heeft ook groene Actions-run `49234569504` op `main`; debug APK-artifact opnieuw geüpload.
- [x] Laatste sync voor commit `63ecab6` (`PROGRESS.md` bijgewerkt) heeft groene Actions-run `49234747798` en geldige APK-artifact; repository `main` blijft gesynchroniseerd.
