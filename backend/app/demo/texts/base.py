"""The shape of the sample texts. Every language fills all of it."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Texts:
    # Deals, products and contracts.
    flagship: str
    window_campaign: str
    menu_glassware: str
    lobby_lights: str
    showroom_milan: str
    retainer: str
    summer_terrace: str
    atelier_paris: str
    lost_deal: str
    pendant_lamp: str
    glass_panel: str
    installation_day: str
    maintenance: str
    spring_window: str

    # Twelve tasks: today's and this week's first, then the rest of the month.
    tasks: tuple[str, ...]
    # Sales, projects.
    teams: tuple[str, str]
    tags: tuple[str, str, str, str]
    # Manufacturing, design, hospitality, retail.
    industries: tuple[str, str, str, str]
    # Where a lead came from: website, referral, event.
    sources: tuple[str, str, str]
    # On the flagship deal, on its customer, on the best lead.
    notes: tuple[str, str, str]

    # Timeline entries.
    call: str
    meeting: str
    email_sent: str
    email_received: str

    # (title, body); an empty body is filled with the record's own name.
    notifications: tuple[tuple[str, str], ...]

    forms: tuple[str, str, str]
    # (rule name, title of what the rule creates).
    automations: tuple[tuple[str, str], ...]
    task_created: str
    notification_sent: str

    # (name, terms). The terms go between the parties and the signature.
    supply_template: tuple[str, str]
    care_template: tuple[str, str]
    segments: tuple[str, str]
    import_file: str

    # Five threads. Who speaks in each line is set in `seed._THREADS`.
    chats: tuple[tuple[str, ...], ...]
    # What a customer answers when the visitor writes to them.
    replies: tuple[str, str, str]
    # (name, category, body) of the WhatsApp templates.
    whatsapp_templates: tuple[tuple[str, str, str], ...]
    about: str
