# Gratis Android-integratie: haalbaarheid en keuze

## Harde kostenregel
Geen betaalde apps, abonnementen, licenties of betaalde API's. Voorkom ook onbedoelde kosten; vraag toestemming vóór een keuze met mogelijke kosten. Automate Premium en Tasker/AutoInput zijn uitgesloten.

## Onderzochte routes

1. **Home Assistant Companion App (gratis, opensource) + Android AlarmClock-intent**
   - Companion App kan vanaf Home Assistant `command_activity` naar Android sturen.
   - De standaard `android.intent.action.SET_ALARM` intent kan Google Klok openen/een alarmverzoek indienen met tijd en label.
   - Android-intents geven geen betrouwbare terugmelding over het resulterende alarm. De intent zelf bewijst dus niet dat een wekker actief is. Meerdere gelijktijdige verzoeken kunnen bovendien een race veroorzaken.
   - HA/telefoon-koppeling kan netwerk/push vereisen om een opdracht af te leveren. Dit is niet genoeg als autonome offline planning vóór ontvangst.
   - Geschikt als gratis eerste proef, niet als enige bevestigde, idempotente synchronisatie zonder fysieke Pixel-test.

2. **Automate gratis (niet gekozen als kern)**
   - Leverancier documenteert een limiet van maximaal 30 actieve blokken. Dat is een kunstmatige gebruikslimiet en voldoet niet aan de voorkeur voor geen limieten; gratis Automate mag hoogstens een eenvoudige proef zijn.

3. **Zelfgebouwde Android-app (voorkeursrichting voor strenge eisen)**
   - Geen licentiekosten, mits gebouwd met gratis Android SDK/Gradle en lokaal geïnstalleerd als APK (sideload). Dit vereist fysieke installatie en toestemmingen door de gebruiker.
   - Gebruik lokale opslag en Android AlarmManager/exact-alarm permissie, eigen unieke planner-alarm-ID's, `BOOT_COMPLETED` herstel en een expliciete read-back/status in de app.
   - Niet wijzigen/verwijderen van handmatige alarmen; wekkerstatus alleen als bevestigd tonen. Vereist echte Pixel-validatie voor Android-versie, exact alarms, reboot, DND, batterijbeleid en lockscreen.
   - Een vrijstaande app kan reeds ontvangen planning offline uitvoeren, maar kan niet veilig de agenda/OV/weer vóór ontvangst vernieuwen zonder netwerk of server.

4. **Opensource wekker-app**
   - Alleen kiezen indien aantoonbaar API biedt voor alarmen én statusreadback/ID-beheer en op de Pixel betrouwbaar werkt. Een generieke open Android alarm intent is onvoldoende voor exacte readback.

## Voorlopige beslissing
Bouw geen betaalde afhankelijkheden in. Houd de deterministische backend onafhankelijk van Android. Evalueer een eigen gratis APK als de benodigde bevestiging en lokale offline terugval niet veilig met de HA Companion-intent haalbaar blijken. Geen APK of alarm wordt als geïnstalleerd/werkend gerapporteerd voordat de gebruiker op de Pixel installeert en fysieke tests slagen.

# Android integratiehaalbaarheid
- Geen ADB executable of aangesloten Android-apparaat op deze host gevonden in de huidige inventarisatie.
- Google Agenda iCal-bronnen gaven HTTP 404 in de laatste gecontroleerde run; agenda-invoer is daardoor niet betrouwbaar.
- Voor installatie op Pixel is fysieke bediening/gebruikersautorisatie noodzakelijk.

## Gesimuleerde kernvalidatie
`python3 -m unittest -v` in deze projectmap: 7 tests geslaagd; dit valideert alleen rekenregels, geen Android-, agenda-, OV- of weer-end-to-endgedrag.
