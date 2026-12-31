from app.demo.texts.base import Texts

TEXTS = Texts(
    flagship="Flagship Zurich",
    window_campaign="Campagne vitrine",
    menu_glassware="Verres pour la carte",
    lobby_lights="Lumières du hall",
    showroom_milan="Showroom Milan",
    retainer="Contrat annuel 2027",
    summer_terrace="Terrasse d'été",
    atelier_paris="Atelier Paris",
    lost_deal="Rénovation des bureaux",
    pendant_lamp="Lampe suspendue",
    glass_panel="Panneau de verre",
    installation_day="Journée de pose",
    maintenance="Entretien des lumières",
    spring_window="Vitrine de printemps",
    tasks=(
        "Appeler Elena pour la livraison du flagship",
        "Envoyer le devis révisé à Porto & Co",
        "Préparer la visite du site à Zurich",
        "Demander à Sofia les horaires du magasin",
        "Réserver l'envoi des échantillons",
        "Remercier Jonas pour la recommandation",
        "Mesurer le plafond du hall",
        "Confirmer l'équipe de pose",
        "Commander les panneaux de verre",
        "Relancer Lumen Studio",
        "Relire le contrat d'entretien",
        "Préparer la vitrine de printemps avec Sofia",
    ),
    teams=("Ventes", "Projets"),
    tags=("VIP", "Hôtels et restaurants", "Boutiques", "À rappeler"),
    industries=("Industrie", "Design", "Hôtels et restaurants", "Commerce"),
    sources=("Site web", "Recommandation", "Salon"),
    notes=(
        "80 lampes et 40 panneaux de verre. Bahnhofstrasse 21, livraison par la cour.",
        "Préfère un appel avant 10 h. Décide avec Jonas.",
        "Rencontrée au salon. Veut une première proposition avant la fin du mois.",
    ),
    call="Appel de 12 minutes : livraison confirmée",
    meeting="Visite sur place, mesures prises",
    email_sent="Catalogue et tarifs envoyés",
    email_received="A demandé deux échantillons de plus",
    notifications=(
        ("Davide vous a confié une tâche", ""),
        ("Amélie vous a confié une conversation", "Tomás Silva"),
        ("L'affaire est passée en négociation", ""),
        ("Davide a gagné une affaire", ""),
        ("Un devis a dépassé sa date", ""),
    ),
    forms=("Page de contact", "Visite du showroom", "Salon"),
    automations=(
        ("Nouveau prospect : appeler sous un jour", "Appeler le nouveau prospect"),
        ("Affaire gagnée : prévenir le responsable", "Affaire gagnée, planifiez la pose"),
        ("Prospect silencieux : relancer", "Écrire de nouveau au prospect"),
    ),
    task_created="Tâche créée",
    notification_sent="Notification envoyée",
    supply_template=(
        "Fourniture et pose",
        "1. Objet\n{{ contract.title }}.\n\n"
        "2. Prix\n{{ contract.value }}, hors TVA. Moitié à la signature, moitié après la "
        "pose.\n\n"
        "3. Durée\nDu {{ contract.effective_date }} au {{ contract.end_date }}.\n\n"
        "4. Garantie\nDeux ans sur les produits et la pose.",
    ),
    care_template=(
        "Entretien annuel",
        "1. Objet\n{{ contract.title }} : deux visites par an, pièces comprises.\n\n"
        "2. Prix\n{{ contract.value }} par an, hors TVA.\n\n"
        "3. Durée\nDu {{ contract.effective_date }} au {{ contract.end_date }}, renouvelé chaque "
        "année sauf avis écrit 30 jours avant.",
    ),
    segments=("Famille Rossi", "Contacts Helvetia Glass"),
    import_file="clients.csv",
    chats=(
        (
            "Bonjour Mara ! Les travaux finissent jeudi.",
            "Très bonne nouvelle. Je réserve l'équipe de pose pour vendredi.",
            "Parfait. Peuvent-ils commencer à 8 h ?",
            "Et envoyez-moi le contrat s'il vous plaît, j'aimerais le signer cette semaine.",
        ),
        (
            "Bonjour, j'ai vu vos lampes sur le site. Livrez-vous à Bologne ?",
            "Bonjour Marta ! Oui, il faut une dizaine de jours.",
            "Très bien. Combien pour 12 lampes ?",
        ),
        (
            "La vitrine est superbe, tout le monde s'arrête !",
            "Quel plaisir, Sofia. On prépare celle du printemps ?",
            "Oui, appelez-moi la semaine prochaine.",
            "C'est noté dans l'agenda.",
        ),
        (
            "Nous hésitons encore entre les deux verres.",
            "Prenez votre temps. Je garde le prix jusqu'à la fin du mois.",
        ),
        ("Bonjour, éclairez-vous aussi les petits restaurants ?",),
    ),
    replies=(
        "Parfait, merci !",
        "Ça me va. J'en parle à mon équipe et je vous dis.",
        "Super, à bientôt 👋",
    ),
    whatsapp_templates=(
        (
            "rappel_rendez_vous",
            "UTILITY",
            "Bonjour {{1}}, rendez-vous le {{2}}. Répondez ici pour changer.",
        ),
        ("devis_pret", "UTILITY", "Bonjour {{1}}, votre devis est prêt. On en parle ?"),
    ),
    about="Lumière et verre pour boutiques, hôtels et restaurants.",
)
