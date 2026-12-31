from app.demo.texts.base import Texts

TEXTS = Texts(
    flagship="Flagship Zürich",
    window_campaign="Kampagne Schaufenster",
    menu_glassware="Gläser zur Karte",
    lobby_lights="Licht für die Lobby",
    showroom_milan="Showroom Mailand",
    retainer="Jahresvertrag 2027",
    summer_terrace="Sommerterrasse",
    atelier_paris="Atelier Paris",
    lost_deal="Büroumbau",
    pendant_lamp="Pendelleuchte",
    glass_panel="Glaspaneel",
    installation_day="Montagetag",
    maintenance="Wartung der Beleuchtung",
    spring_window="Frühlingsschaufenster",
    tasks=(
        "Elena wegen der Flagship-Lieferung anrufen",
        "Überarbeitete Offerte an Porto & Co senden",
        "Ortstermin in Zürich vorbereiten",
        "Sofia nach den Öffnungszeiten fragen",
        "Musterversand buchen",
        "Jonas für die Empfehlung danken",
        "Decke in der Lobby ausmessen",
        "Montageteam bestätigen",
        "Glaspaneele bestellen",
        "Bei Lumen Studio nachfragen",
        "Wartungsvertrag durchsehen",
        "Frühlingsschaufenster mit Sofia planen",
    ),
    teams=("Verkauf", "Projekte"),
    tags=("VIP", "Hotels und Restaurants", "Läden", "Zurückrufen"),
    industries=("Industrie", "Design", "Hotels und Restaurants", "Detailhandel"),
    sources=("Website", "Empfehlung", "Messe"),
    notes=(
        "80 Leuchten und 40 Glaspaneele. Bahnhofstrasse 21, Lieferung über den Hof.",
        "Am liebsten Anruf vor 10 Uhr. Entscheidet zusammen mit Jonas.",
        "An der Messe kennengelernt. Möchte bis Ende Monat einen ersten Vorschlag.",
    ),
    call="Anruf, 12 Minuten: Lieferung bestätigt",
    meeting="Termin vor Ort, Masse genommen",
    email_sent="Katalog und Preisliste gesendet",
    email_received="Hat zwei weitere Muster gewünscht",
    notifications=(
        ("Davide hat Ihnen eine Aufgabe zugewiesen", ""),
        ("Amélie hat Ihnen ein Gespräch zugewiesen", "Tomás Silva"),
        ("Der Deal ist jetzt in Verhandlung", ""),
        ("Davide hat einen Deal gewonnen", ""),
        ("Eine Offerte ist abgelaufen", ""),
    ),
    forms=("Kontaktseite", "Besuch im Showroom", "Messe"),
    automations=(
        ("Neuer Lead: innert einem Tag anrufen", "Neuen Lead anrufen"),
        ("Deal gewonnen: Verantwortliche informieren", "Deal gewonnen, Montage planen"),
        ("Stiller Lead: nachfassen", "Dem Lead noch einmal schreiben"),
    ),
    task_created="Aufgabe erstellt",
    notification_sent="Mitteilung gesendet",
    supply_template=(
        "Lieferung und Montage",
        "1. Gegenstand\n{{ contract.title }}.\n\n"
        "2. Preis\n{{ contract.value }}, ohne MwSt. Die Hälfte bei Unterschrift, die Hälfte nach "
        "der Montage.\n\n"
        "3. Laufzeit\nVom {{ contract.effective_date }} bis {{ contract.end_date }}.\n\n"
        "4. Garantie\nZwei Jahre auf Produkte und Montage.",
    ),
    care_template=(
        "Jährliche Wartung",
        "1. Gegenstand\n{{ contract.title }}: zwei Besuche pro Jahr, Verschleissteile "
        "inbegriffen.\n\n"
        "2. Preis\n{{ contract.value }} pro Jahr, ohne MwSt.\n\n"
        "3. Laufzeit\nVom {{ contract.effective_date }} bis {{ contract.end_date }}, jährlich "
        "verlängert, ausser bei schriftlicher Kündigung 30 Tage vorher.",
    ),
    segments=("Familie Rossi", "Kontakte Helvetia Glass"),
    import_file="kunden.csv",
    chats=(
        (
            "Hallo Mara! Die Bauarbeiten sind am Donnerstag fertig.",
            "Sehr gut. Ich buche das Montageteam für Freitag.",
            "Perfekt. Können sie um 8 Uhr anfangen?",
            "Und schick mir bitte den Vertrag, ich möchte ihn diese Woche unterschreiben.",
        ),
        (
            "Guten Tag, ich habe Ihre Leuchten auf der Website gesehen. Liefern Sie nach Bologna?",
            "Guten Tag, Marta! Ja, das dauert etwa zehn Tage.",
            "Schön. Was kosten 12 Leuchten?",
        ),
        (
            "Das Schaufenster ist wunderschön, alle bleiben stehen!",
            "Das freut mich, Sofia. Planen wir das für den Frühling?",
            "Ja, ruf mich nächste Woche an.",
            "Erledigt, steht im Kalender.",
        ),
        (
            "Wir überlegen noch zwischen den zwei Gläsern.",
            "Kein Stress. Der Preis gilt bis Ende Monat.",
        ),
        ("Guten Morgen, beleuchten Sie auch kleine Restaurants?",),
    ),
    replies=(
        "Perfekt, danke!",
        "Klingt gut. Ich bespreche es im Team und melde mich.",
        "Super, bis bald 👋",
    ),
    whatsapp_templates=(
        (
            "terminerinnerung",
            "UTILITY",
            "Guten Tag {{1}}, wir sehen uns am {{2}}. Zum Ändern hier antworten.",
        ),
        (
            "offerte_bereit",
            "UTILITY",
            "Guten Tag {{1}}, Ihre Offerte ist bereit. Wollen wir sie besprechen?",
        ),
    ),
    about="Licht und Glas für Läden, Hotels und Restaurants.",
)
