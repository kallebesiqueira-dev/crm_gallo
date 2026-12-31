from app.demo.texts.base import Texts

TEXTS = Texts(
    flagship="Flagship Zurigo",
    window_campaign="Campagna vetrine",
    menu_glassware="Calici per il menù",
    lobby_lights="Luci della hall",
    showroom_milan="Showroom Milano",
    retainer="Contratto annuale 2027",
    summer_terrace="Terrazza estiva",
    atelier_paris="Atelier Parigi",
    lost_deal="Rinnovo uffici",
    pendant_lamp="Lampada a sospensione",
    glass_panel="Pannello in vetro",
    installation_day="Giornata di montaggio",
    maintenance="Manutenzione luci",
    spring_window="Vetrina di primavera",
    tasks=(
        "Chiamare Elena per la consegna del flagship",
        "Inviare il preventivo rivisto a Porto & Co",
        "Preparare il sopralluogo a Zurigo",
        "Chiedere a Sofia gli orari di apertura",
        "Prenotare la spedizione dei campioni",
        "Ringraziare Jonas per il contatto",
        "Misurare il soffitto della hall",
        "Confermare la squadra di montaggio",
        "Ordinare i pannelli in vetro",
        "Risentire Lumen Studio",
        "Rivedere il contratto di manutenzione",
        "Pensare alla vetrina di primavera con Sofia",
    ),
    teams=("Vendite", "Progetti"),
    tags=("VIP", "Hotel e ristoranti", "Negozi", "Da richiamare"),
    industries=("Industria", "Design", "Hotel e ristoranti", "Negozi"),
    sources=("Sito", "Passaparola", "Fiera"),
    notes=(
        "80 lampade e 40 pannelli in vetro. Bahnhofstrasse 21, consegna dal cortile.",
        "Preferisce una chiamata prima delle 10. Decide insieme a Jonas.",
        "Conosciuta in fiera. Vuole una prima proposta entro fine mese.",
    ),
    call="Chiamata di 12 minuti: consegna confermata",
    meeting="Sopralluogo fatto, misure prese",
    email_sent="Inviati il catalogo e il listino",
    email_received="Ha chiesto altri due campioni",
    notifications=(
        ("Davide ti ha assegnato un'attività", ""),
        ("Amélie ti ha assegnato una conversazione", "Tomás Silva"),
        ("La trattativa è passata in negoziazione", ""),
        ("Davide ha vinto una trattativa", ""),
        ("Un preventivo è scaduto", ""),
    ),
    forms=("Pagina contatti", "Visita allo showroom", "Fiera"),
    automations=(
        ("Nuovo lead: chiamare entro un giorno", "Chiamare il nuovo lead"),
        ("Trattativa vinta: avvisare chi la segue", "Trattativa vinta, programma il montaggio"),
        ("Lead fermo: ricontattare", "Scrivere di nuovo al lead"),
    ),
    task_created="Attività creata",
    notification_sent="Notifica inviata",
    supply_template=(
        "Fornitura e montaggio",
        "1. Oggetto\n{{ contract.title }}.\n\n"
        "2. Prezzo\n{{ contract.value }}, IVA esclusa. Metà alla firma, metà dopo il "
        "montaggio.\n\n"
        "3. Durata\nDal {{ contract.effective_date }} al {{ contract.end_date }}.\n\n"
        "4. Garanzia\nDue anni su prodotti e montaggio.",
    ),
    care_template=(
        "Manutenzione annuale",
        "1. Oggetto\n{{ contract.title }}: due visite all'anno, ricambi inclusi.\n\n"
        "2. Prezzo\n{{ contract.value }} all'anno, IVA esclusa.\n\n"
        "3. Durata\nDal {{ contract.effective_date }} al {{ contract.end_date }}, con rinnovo "
        "annuale salvo disdetta scritta 30 giorni prima.",
    ),
    segments=("Famiglia Rossi", "Contatti Helvetia Glass"),
    import_file="clienti.csv",
    chats=(
        (
            "Ciao Mara! Gli operai finiscono giovedì.",
            "Ottima notizia. Prenoto la squadra di montaggio per venerdì.",
            "Perfetto. Possono iniziare alle 8?",
            "E mandami il contratto per favore, vorrei firmarlo questa settimana.",
        ),
        (
            "Buongiorno, ho visto le vostre lampade sul sito. Consegnate a Bologna?",
            "Buongiorno Marta! Sì, ci vogliono circa dieci giorni.",
            "Bene. Quanto costano 12 lampade?",
        ),
        (
            "La vetrina è bellissima, si fermano tutti a guardarla!",
            "Che bello, Sofia. Pensiamo a quella di primavera?",
            "Sì, chiamami la settimana prossima.",
            "Fatto, è in agenda.",
        ),
        (
            "Stiamo ancora scegliendo tra i due calici.",
            "Con calma. Tengo fermo il prezzo fino a fine mese.",
        ),
        ("Buongiorno, illuminate anche piccoli ristoranti?",),
    ),
    replies=(
        "Perfetto, grazie!",
        "Va bene. Ne parlo con i miei e ti faccio sapere.",
        "Ottimo, a presto 👋",
    ),
    whatsapp_templates=(
        (
            "promemoria_appuntamento",
            "UTILITY",
            "Ciao {{1}}, ci vediamo il {{2}}. Rispondi qui per cambiare.",
        ),
        ("preventivo_pronto", "UTILITY", "Ciao {{1}}, il preventivo è pronto. Ne parliamo?"),
    ),
    about="Luce e vetro per negozi, hotel e ristoranti.",
)
