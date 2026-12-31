"""Ready answers for the landing chat when no AI model can be reached.

A question is matched to a topic by keywords from every language, and the
answer comes in the language of the page.
"""

# First match wins, so the narrow topics come before the broad ones.
_TOPICS: list[tuple[str, tuple[str, ...]]] = [
    (
        "security",
        ("secur", "segur", "sicur", "sicher", "sécur", "segir", "gdpr", "lgpd", "privac"),
    ),
    ("security", ("dados", "dati", "datos", "daten", "données", "datas", "my data")),
    ("plans", ("price", "pricing", "plan", "cost", "preç", "prezz", "piani", "piano", "preis")),
    ("plans", ("prix", "tarif", "offre", "formule", "precio", "custa", "kostet", "abo", "pretsch")),
    ("free", ("free", "trial", "gratis", "gratuit", "grátis", "kostenlos", "essai", "prova")),
    ("start", ("start", "begin", "sign up", "signup", "register", "começ", "comec", "iniz")),
    ("start", ("anfang", "fange", "commenc", "démarr", "empez", "empie", "cumenz")),
    ("support", ("support", "help", "contact", "suport", "ajud", "hilfe", "aide", "ayuda")),
    ("support", ("aiuto", "agid", "contat", "kontakt")),
    ("features", ("feature", "function", "funcional", "funzion", "funktion", "fonction")),
]

_ANSWERS: dict[str, dict[str, str]] = {
    "en": {
        "plans": "Free costs €0 for up to 2 people. Standard is €19, Business €39 and Premium €59 "
        "per person a month. Paying yearly takes 20% off, and Premium starts with 14 free days.",
        "free": "Yes. Up to 2 people use it free for as long as they like, with no card. Premium "
        "also has a 14-day trial.",
        "security": "Each company's data is separated inside the database itself. You get a second "
        "sign-in factor and a log of every change, and you can export your data any time.",
        "start": "Press “Open the demo” to look around without signing up. To keep your work, "
        "create an account: it takes a minute and needs no card.",
        "support": "Write to gallo-crm@hotmail.com or send us a WhatsApp from the link at the "
        "bottom of the page.",
        "features": "Leads, customers, a pipeline you drag, tasks, quotes, contracts with "
        "e-signature, WhatsApp and an AI assistant, in 7 languages.",
        "default": "I cannot think that one through right now. Ask me about plans, security or "
        "getting started, or write to gallo-crm@hotmail.com.",
    },
    "pt": {
        "plans": "O Free custa €0 para até 2 pessoas. O Standard sai por €19, o Business por €39 e "
        "o Premium por €59 por pessoa ao mês. No anual há 20% de desconto, e o Premium começa com "
        "14 dias grátis.",
        "free": "Sim. Até 2 pessoas usam de graça pelo tempo que quiserem, sem cartão. O Premium "
        "também tem 14 dias de teste.",
        "security": "Os dados de cada empresa ficam separados dentro do próprio banco de dados. Há "
        "segundo fator no login, registro de cada mudança, e você exporta tudo quando quiser.",
        "start": "Toque em “Abrir a demo” para conhecer sem cadastro. Para guardar seu trabalho, "
        "crie uma conta: leva um minuto e não pede cartão.",
        "support": "Escreva para gallo-crm@hotmail.com ou mande um WhatsApp pelo link no fim da "
        "página.",
        "features": "Leads, clientes, funil de arrastar, tarefas, orçamentos, contratos com "
        "assinatura digital, WhatsApp e assistente de IA, em 7 idiomas.",
        "default": "Essa eu não consigo responder agora. Pergunte sobre planos, segurança ou como "
        "começar, ou escreva para gallo-crm@hotmail.com.",
    },
    "it": {
        "plans": "Free costa €0 fino a 2 persone. Standard €19, Business €39 e Premium €59 a "
        "persona al mese. Con il pagamento annuale risparmi il 20%, e Premium inizia con 14 giorni "
        "gratis.",
        "free": "Sì. Fino a 2 persone lo usano gratis per tutto il tempo che vogliono, senza "
        "carta. Premium ha anche 14 giorni di prova.",
        "security": "I dati di ogni azienda sono separati dentro il database stesso. Hai il "
        "secondo fattore di accesso, un registro di ogni modifica e puoi esportare tutto quando "
        "vuoi.",
        "start": "Tocca “Apri la demo” per guardarti intorno senza registrarti. Per conservare il "
        "tuo lavoro crea un account: basta un minuto, senza carta.",
        "support": "Scrivi a gallo-crm@hotmail.com o mandaci un WhatsApp dal link in fondo alla "
        "pagina.",
        "features": "Lead, clienti, pipeline da trascinare, attività, preventivi, contratti con "
        "firma elettronica, WhatsApp e assistente IA, in 7 lingue.",
        "default": "A questa ora non so rispondere. Chiedimi di piani, sicurezza o primi passi, "
        "oppure scrivi a gallo-crm@hotmail.com.",
    },
    "es": {
        "plans": "Free cuesta €0 para hasta 2 personas. Standard €19, Business €39 y Premium €59 "
        "por persona al mes. Con el pago anual ahorras un 20%, y Premium empieza con 14 días "
        "gratis.",
        "free": "Sí. Hasta 2 personas lo usan gratis todo el tiempo que quieran, sin tarjeta. "
        "Premium también tiene 14 días de prueba.",
        "security": "Los datos de cada empresa están separados dentro de la propia base de datos. "
        "Tienes segundo factor de acceso, un registro de cada cambio y puedes exportar todo cuando "
        "quieras.",
        "start": "Pulsa “Abrir la demo” para mirar sin registrarte. Para guardar tu trabajo, crea "
        "una cuenta: tarda un minuto y no pide tarjeta.",
        "support": "Escribe a gallo-crm@hotmail.com o mándanos un WhatsApp desde el enlace al "
        "final de la página.",
        "features": "Leads, clientes, embudo para arrastrar, tareas, presupuestos, contratos con "
        "firma electrónica, WhatsApp y asistente de IA, en 7 idiomas.",
        "default": "Esa no sé responderla ahora. Pregúntame por planes, seguridad o primeros "
        "pasos, o escribe a gallo-crm@hotmail.com.",
    },
    "fr": {
        "plans": "Free coûte 0 € jusqu'à 2 personnes. Standard 19 €, Business 39 € et Premium 59 € "
        "par personne et par mois. Le paiement annuel donne 20 % de remise, et Premium commence "
        "par 14 jours gratuits.",
        "free": "Oui. Jusqu'à 2 personnes l'utilisent gratuitement aussi longtemps qu'elles le "
        "veulent, sans carte. Premium a aussi 14 jours d'essai.",
        "security": "Les données de chaque entreprise sont séparées dans la base de données "
        "elle-même. Vous avez un second facteur de connexion, un journal de chaque modification, "
        "et vous exportez tout quand vous voulez.",
        "start": "Touchez « Ouvrir la démo » pour regarder sans inscription. Pour garder votre "
        "travail, créez un compte : une minute, sans carte.",
        "support": "Écrivez à gallo-crm@hotmail.com ou envoyez un WhatsApp depuis le lien en bas "
        "de page.",
        "features": "Leads, clients, pipeline à glisser, tâches, devis, contrats avec signature "
        "électronique, WhatsApp et assistant IA, en 7 langues.",
        "default": "Je ne sais pas répondre à cela pour l'instant. Parlez-moi de tarifs, de "
        "sécurité ou des premiers pas, ou écrivez à gallo-crm@hotmail.com.",
    },
    "de": {
        "plans": "Free kostet 0 € für bis zu 2 Personen. Standard 19 €, Business 39 € und Premium "
        "59 € pro Person und Monat. Bei jährlicher Zahlung sparen Sie 20 %, und Premium beginnt "
        "mit 14 Gratistagen.",
        "free": "Ja. Bis zu 2 Personen nutzen es kostenlos, so lange sie wollen, ohne Karte. "
        "Premium hat zusätzlich 14 Testtage.",
        "security": "Die Daten jeder Firma sind in der Datenbank selbst getrennt. Es gibt einen "
        "zweiten Anmeldefaktor und ein Protokoll jeder Änderung, und Sie exportieren alles "
        "jederzeit.",
        "start": "Tippen Sie auf „Demo öffnen“, um sich ohne Anmeldung umzusehen. Um Ihre Arbeit "
        "zu behalten, erstellen Sie ein Konto: eine Minute, ohne Karte.",
        "support": "Schreiben Sie an gallo-crm@hotmail.com oder per WhatsApp über den Link unten "
        "auf der Seite.",
        "features": "Leads, Kunden, eine Pipeline zum Ziehen, Aufgaben, Offerten, Verträge mit "
        "E-Signatur, WhatsApp und ein KI-Assistent, in 7 Sprachen.",
        "default": "Das kann ich gerade nicht beantworten. Fragen Sie mich nach Preisen, "
        "Sicherheit oder dem Einstieg, oder schreiben Sie an gallo-crm@hotmail.com.",
    },
    "rm": {
        "plans": "Free custa €0 per fin a 2 persunas. Standard €19, Business €39 e Premium €59 per "
        "persuna e mais. Cun pajar annualmain spargnas ti 20%, e Premium cumenza cun 14 dis "
        "gratuits.",
        "free": "Gea. Fin a 2 persunas l'utiliseschan gratuitamain, senza carta. Premium ha era 14 "
        "dis d'emprova.",
        "security": "Las datas da mintga interpresa èn separadas en la banca da datas sezza. I dat "
        "in segund factur d'annunzia ed in protocol da mintga midada, e ti pos exportar tut.",
        "start": "Tutga “Avrir la demo” per guardar enturn senza t'annunziar. Per tegnair tia "
        "lavur, crea in conto: ina minuta, senza carta.",
        "support": "Scriva a gallo-crm@hotmail.com u trametta in WhatsApp cun il link a la fin da "
        "la pagina.",
        "features": "Leads, clients, ina pipeline per trair, incumbensas, offertas, contracts cun "
        "signatura electronica, WhatsApp ed in assistent IA, en 7 linguas.",
        "default": "Quai na sai jau betg respunder ussa. Dumonda davart plans, segirezza u "
        "l'entschatta, u scriva a gallo-crm@hotmail.com.",
    },
}


def ready_answer(message: str, locale: str | None = None) -> str:
    answers = _ANSWERS.get((locale or "en")[:2], _ANSWERS["en"])
    text = message.lower()
    for topic, keywords in _TOPICS:
        if any(k in text for k in keywords):
            return answers[topic]
    return answers["default"]
