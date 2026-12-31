from app.demo.texts.base import Texts

TEXTS = Texts(
    flagship="Flagship Zurich",
    window_campaign="Window campaign",
    menu_glassware="Menu glassware",
    lobby_lights="Lobby lights",
    showroom_milan="Showroom Milano",
    retainer="Retainer 2027",
    summer_terrace="Summer terrace",
    atelier_paris="Atelier Paris",
    lost_deal="Office refit",
    pendant_lamp="Pendant lamp",
    glass_panel="Glass panel",
    installation_day="Installation day",
    maintenance="Lighting maintenance",
    spring_window="Spring window display",
    tasks=(
        "Call Elena about the flagship delivery",
        "Send the revised quote to Porto & Co",
        "Prepare the Zurich site visit",
        "Ask Sofia for the store opening hours",
        "Book the sample shipment",
        "Thank Jonas for the referral",
        "Measure the lobby ceiling",
        "Confirm the installation team",
        "Order the glass panels",
        "Follow up with Lumen Studio",
        "Review the maintenance contract",
        "Plan the spring window with Sofia",
    ),
    teams=("Sales", "Projects"),
    tags=("VIP", "Hospitality", "Retail", "To call back"),
    industries=("Manufacturing", "Design", "Hospitality", "Retail"),
    sources=("Website", "Referral", "Trade fair"),
    notes=(
        "80 pendant lamps and 40 glass panels. Bahnhofstrasse 21, delivery from the back yard.",
        "Prefers a call before 10. Decides together with Jonas.",
        "Met at the trade fair. Wants a first proposal before the end of the month.",
    ),
    call="12 minute call: delivery confirmed",
    meeting="Visit on site, measurements taken",
    email_sent="Sent the catalogue and the price list",
    email_received="Asked for two more samples",
    notifications=(
        ("Davide assigned you a task", ""),
        ("Amélie assigned you a conversation", "Tomás Silva"),
        ("The deal moved to negotiation", ""),
        ("Davide won a deal", ""),
        ("A quote has passed its date", ""),
    ),
    forms=("Contact page", "Showroom visit", "Trade fair"),
    automations=(
        ("New lead: call within a day", "Call the new lead"),
        ("Deal won: tell the owner", "Deal won, plan the installation"),
        ("Quiet lead: follow up", "Write to the lead again"),
    ),
    task_created="Task created",
    notification_sent="Notification sent",
    supply_template=(
        "Supply and installation",
        "1. Subject\n{{ contract.title }}.\n\n"
        "2. Price\n{{ contract.value }}, VAT excluded. Half on signature, half after "
        "installation.\n\n"
        "3. Term\nFrom {{ contract.effective_date }} to {{ contract.end_date }}.\n\n"
        "4. Warranty\nTwo years on products and installation.",
    ),
    care_template=(
        "Yearly maintenance",
        "1. Subject\n{{ contract.title }}: two visits a year, worn parts included.\n\n"
        "2. Price\n{{ contract.value }} a year, VAT excluded.\n\n"
        "3. Term\nFrom {{ contract.effective_date }} to {{ contract.end_date }}, renewed every "
        "year unless one party writes 30 days before.",
    ),
    segments=("Rossi family", "Helvetia Glass contacts"),
    import_file="customers.csv",
    chats=(
        (
            "Hi Mara! The builders finish on Thursday.",
            "Great news. I'll book the installation team for Friday.",
            "Perfect. Can they start at 8?",
            "And send me the contract please, I'd like to sign it this week.",
        ),
        (
            "Hello, I saw your pendant lamps on the website. Do you deliver to Bologna?",
            "Hello Marta! Yes, it takes about ten days.",
            "Lovely. How much for 12 lamps?",
        ),
        (
            "The window looks amazing, everybody stops to look!",
            "So happy to hear that, Sofia. Shall we plan the spring one?",
            "Yes, call me next week.",
            "Done, it's in my calendar.",
        ),
        (
            "We are still choosing between the two glasses.",
            "No rush. I'll hold the price until the end of the month.",
        ),
        ("Good morning, do you also light small restaurants?",),
    ),
    replies=(
        "Perfect, thank you!",
        "Sounds good. I'll talk to my team and let you know.",
        "Great, speak soon 👋",
    ),
    whatsapp_templates=(
        ("appointment_reminder", "UTILITY", "Hello {{1}}, see you on {{2}}. Reply here to change."),
        ("quote_ready", "UTILITY", "Hello {{1}}, your quote is ready. Shall we talk about it?"),
    ),
    about="Lighting and glass for shops, hotels and restaurants.",
)
